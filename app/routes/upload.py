from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..classifier import classify_rows
from ..csv_loader import CSVError, parse
from ..domain import build_cache_key, normalize_domain
from ..models import Upload, UploadCompany
from ..templating import templates
from ._deps import get_db

router = APIRouter()


@router.get("/upload")
def upload_form(request: Request):
    return templates.TemplateResponse(
        request, "upload.html", {"error": None},
    )


@router.post("/upload")
async def upload_submit(
    request: Request,
    file: UploadFile = File(...),
    uploaded_by: str | None = Form(None),
    db: Session = Depends(get_db),
):
    content = await file.read()
    if not content:
        return templates.TemplateResponse(
            request, "upload.html",
            {"error": "The uploaded file was empty."},
            status_code=400,
        )

    try:
        rows = parse(content)
    except CSVError as e:
        return templates.TemplateResponse(
            request, "upload.html",
            {"error": str(e)},
            status_code=400,
        )

    for r in rows:
        r["domain"] = normalize_domain(r.get("url"))
        r["cache_key"] = build_cache_key(r["domain"], r.get("company_name"))

    classify_rows(db, rows)

    first_visits = [r["first_visit"] for r in rows if r["first_visit"]]
    last_visits = [r["last_visit"] for r in rows if r["last_visit"]]

    upload = Upload(
        filename=file.filename or "upload.csv",
        uploaded_by=((uploaded_by or "").strip() or None),
        row_count=len(rows),
        date_range_start=min(first_visits).date() if first_visits else None,
        date_range_end=max(last_visits).date() if last_visits else None,
    )
    db.add(upload)
    db.flush()

    for r in rows:
        db.add(UploadCompany(
            upload_id=upload.id,
            company_name=r.get("company_name"),
            country=r.get("country"),
            url=r.get("url"),
            domain=r.get("domain"),
            cache_key=r.get("cache_key"),
            pages=r.get("pages"),
            sessions=r.get("sessions") or 0,
            first_visit=r.get("first_visit"),
            last_visit=r.get("last_visit"),
            industry=r.get("industry"),
            category=r.get("category"),
            method=r.get("method"),
        ))

    db.commit()
    return RedirectResponse(url=f"/uploads/{upload.id}", status_code=303)
