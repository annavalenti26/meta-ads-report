import re

from sqlalchemy import func as sfunc
from sqlalchemy.orm import Session

from . import claude_client
from .models import ClassificationCache, HospitalityKeyword, UploadCompany

BATCH_SIZE = 25
VALID_CATEGORIES = {"hospitality", "not_hospitality", "uncertain"}


def _compile_keyword_regex(patterns: list[str]) -> re.Pattern | None:
    if not patterns:
        return None
    escaped = [re.escape(p) for p in patterns]
    # Custom boundary: keyword must not be preceded or followed by an alphanumeric.
    # This lets multi-word and punctuation-containing keywords (e.g. "b&b") work as units.
    pattern = r"(?<![a-zA-Z0-9])(" + "|".join(escaped) + r")(?![a-zA-Z0-9])"
    return re.compile(pattern, re.IGNORECASE)


def load_keyword_regex(session: Session) -> re.Pattern | None:
    rows = session.query(HospitalityKeyword).filter_by(active=True).all()
    return _compile_keyword_regex([r.pattern for r in rows])


def classify_rows(session: Session, rows: list[dict]) -> list[dict]:
    """Mutates each row dict in-place to add: industry, category, method.

    Order of resolution per row:
      1. Cache hit on cache_key                     -> method='cached'
      2. Whole-word keyword match (active list)     -> method='keyword'
      3. Batched Claude call                        -> method='claude'

    Rows with no usable cache_key (blank URL and blank name) are tagged uncertain.
    """
    regex = load_keyword_regex(session)

    # Pull cache for every key we'll need in one query.
    keys = [r["cache_key"] for r in rows if r.get("cache_key")]
    cache_rows: dict[str, ClassificationCache] = {}
    if keys:
        unique_keys = list(set(keys))
        for c in session.query(ClassificationCache).filter(
            ClassificationCache.cache_key.in_(unique_keys)
        ).all():
            cache_rows[c.cache_key] = c

    pending: list[dict] = []
    for i, row in enumerate(rows):
        ck = row.get("cache_key")
        if not ck:
            row["industry"] = None
            row["category"] = "uncertain"
            row["method"] = "keyword"
            continue

        cached = cache_rows.get(ck)
        if cached:
            row["industry"] = cached.industry
            row["category"] = cached.category
            row["method"] = "cached"
            continue

        haystack = " ".join(filter(None, [row.get("company_name"), row.get("domain")]))
        if regex and haystack and regex.search(haystack):
            row["industry"] = "Hospitality"
            row["category"] = "hospitality"
            row["method"] = "keyword"
            _upsert_cache(session, ck, row, overridden=False)
            continue

        pending.append({"row_idx": i})

    # Run Claude in fixed-size batches.
    for start in range(0, len(pending), BATCH_SIZE):
        chunk = pending[start:start + BATCH_SIZE]
        for k, it in enumerate(chunk, start=1):
            it["idx"] = k

        items = [
            {
                "idx": it["idx"],
                "name": rows[it["row_idx"]].get("company_name"),
                "url": rows[it["row_idx"]].get("url"),
            }
            for it in chunk
        ]
        try:
            results = claude_client.classify_batch(items)
        except Exception:
            results = []

        result_by_idx = {
            r["idx"]: r for r in results
            if isinstance(r, dict) and isinstance(r.get("idx"), int)
        }

        for it in chunk:
            row = rows[it["row_idx"]]
            r = result_by_idx.get(it["idx"])
            if r and r.get("category") in VALID_CATEGORIES:
                row["industry"] = (r.get("industry") or "").strip() or None
                row["category"] = r["category"]
                row["method"] = "claude"
            else:
                row["industry"] = None
                row["category"] = "uncertain"
                row["method"] = "claude"
            _upsert_cache(session, row["cache_key"], row, overridden=False)

    session.commit()
    return rows


def _upsert_cache(session: Session, cache_key: str, row: dict, *, overridden: bool) -> None:
    existing = session.get(ClassificationCache, cache_key)
    if existing:
        # A manual override must not be trampled by a fresh keyword/claude pass.
        if existing.overridden and not overridden:
            return
        existing.industry = row.get("industry")
        existing.category = row["category"]
        existing.method = row["method"]
        existing.last_company_name = row.get("company_name") or existing.last_company_name
        if overridden:
            existing.overridden = True
        existing.updated_at = sfunc.now()
    else:
        session.add(ClassificationCache(
            cache_key=cache_key,
            industry=row.get("industry"),
            category=row["category"],
            method=row["method"],
            last_company_name=row.get("company_name"),
            overridden=overridden,
        ))


def apply_manual_correction(
    session: Session,
    company_id: int,
    category: str,
    industry: str | None,
) -> bool:
    """Update the row in the current upload and the cache (overridden=True).

    Past uploads keep their historical classification. Future uploads will see
    the corrected verdict via the cache.
    """
    if category not in VALID_CATEGORIES:
        return False

    company = session.get(UploadCompany, company_id)
    if company is None:
        return False

    company.industry = industry
    company.category = category
    company.method = "manual"

    if company.cache_key:
        _upsert_cache(
            session,
            company.cache_key,
            {
                "industry": industry,
                "category": category,
                "method": "manual",
                "company_name": company.company_name,
            },
            overridden=True,
        )

    session.commit()
    return True
