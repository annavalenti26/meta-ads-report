from collections import Counter
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import asc
from sqlalchemy.orm import Session

from ..models import Upload, UploadCompany
from ..templating import templates
from ._deps import get_db

router = APIRouter()


@router.get("/uploads/{upload_id}")
def dashboard(upload_id: int, request: Request, db: Session = Depends(get_db)):
    upload = db.get(Upload, upload_id)
    if not upload:
        raise HTTPException(404)

    companies = db.query(UploadCompany).filter_by(upload_id=upload_id).all()

    total = len(companies)
    hospitality = [c for c in companies if c.category == "hospitality"]
    not_hosp = sum(1 for c in companies if c.category == "not_hospitality")
    uncertain = sum(1 for c in companies if c.category == "uncertain")
    total_sessions = sum((c.sessions or 0) for c in companies)
    hosp_sessions = sum((c.sessions or 0) for c in hospitality)

    industry_counts = Counter((c.industry or "Unknown") for c in companies)
    top_industries = industry_counts.most_common(12)

    weekly: dict[str, dict[str, int]] = {}
    for c in companies:
        if not c.first_visit:
            continue
        d = c.first_visit.date()
        monday = d - timedelta(days=d.weekday())
        bucket = weekly.setdefault(monday.isoformat(), {"hospitality": 0, "other": 0})
        if c.category == "hospitality":
            bucket["hospitality"] += 1
        else:
            bucket["other"] += 1
    weekly_series = [{"week": w, **weekly[w]} for w in sorted(weekly.keys())]

    metrics = {
        "total_companies": total,
        "hospitality_count": len(hospitality),
        "hospitality_pct": (len(hospitality) / total * 100) if total else 0.0,
        "not_hospitality_count": not_hosp,
        "uncertain_count": uncertain,
        "total_sessions": total_sessions,
        "hosp_sessions": hosp_sessions,
        "hosp_session_pct": (hosp_sessions / total_sessions * 100) if total_sessions else 0.0,
    }

    return templates.TemplateResponse(
        request, "dashboard.html",
        {
            "upload": upload,
            "metrics": metrics,
            "industries": top_industries,
            "weekly": weekly_series,
        },
    )


@router.get("/uploads/{upload_id}/companies")
def companies_json(upload_id: int, db: Session = Depends(get_db)):
    upload = db.get(Upload, upload_id)
    if not upload:
        raise HTTPException(404)
    rows = (
        db.query(UploadCompany)
        .filter_by(upload_id=upload_id)
        .order_by(asc(UploadCompany.id))
        .all()
    )
    return JSONResponse([
        {
            "id": c.id,
            "company_name": c.company_name,
            "country": c.country,
            "url": c.url,
            "domain": c.domain,
            "pages": c.pages,
            "sessions": c.sessions,
            "first_visit": c.first_visit.isoformat() if c.first_visit else None,
            "last_visit": c.last_visit.isoformat() if c.last_visit else None,
            "industry": c.industry,
            "category": c.category,
            "method": c.method,
        }
        for c in rows
    ])
