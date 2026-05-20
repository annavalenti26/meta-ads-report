import csv
import io
from datetime import datetime

REQUIRED_COLUMNS = [
    "Company Name", "Country", "URL", "Pages",
    "First visit", "Last visit", "Sessions",
]


class CSVError(ValueError):
    pass


def _parse_int(v: str | None) -> int | None:
    if v is None or v == "":
        return None
    try:
        return int(v)
    except ValueError:
        try:
            return int(float(v))
        except ValueError:
            return None


def _parse_dt(v: str | None) -> datetime | None:
    if not v:
        return None
    try:
        return datetime.strptime(v.strip(), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def parse(file_bytes: bytes) -> list[dict]:
    text = file_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.reader(io.StringIO(text))
    try:
        header = next(reader)
    except StopIteration:
        raise CSVError("The CSV file is empty.")

    header_stripped = [h.strip() for h in header]
    missing = [c for c in REQUIRED_COLUMNS if c not in header_stripped]
    if missing:
        raise CSVError(
            "CSV is missing required column(s): "
            + ", ".join(missing)
            + ". Expected columns: "
            + ", ".join(REQUIRED_COLUMNS)
            + "."
        )

    idx = {name: header_stripped.index(name) for name in REQUIRED_COLUMNS}

    rows: list[dict] = []
    for raw in reader:
        if not raw or all(c.strip() == "" for c in raw):
            continue

        def cell(name: str) -> str:
            try:
                return raw[idx[name]].strip()
            except IndexError:
                return ""

        rows.append({
            "company_name": cell("Company Name") or None,
            "country": cell("Country") or None,
            "url": cell("URL") or None,
            "pages": _parse_int(cell("Pages")),
            "first_visit": _parse_dt(cell("First visit")),
            "last_visit": _parse_dt(cell("Last visit")),
            "sessions": _parse_int(cell("Sessions")) or 0,
        })

    if not rows:
        raise CSVError("The CSV file has a valid header but no data rows.")
    return rows
