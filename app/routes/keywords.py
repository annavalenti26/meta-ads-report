from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..models import HospitalityKeyword
from ..templating import templates
from ._deps import get_db

router = APIRouter()


@router.get("/settings/keywords")
def list_kw(request: Request, db: Session = Depends(get_db)):
    kws = (
        db.query(HospitalityKeyword)
        .order_by(HospitalityKeyword.pattern)
        .all()
    )
    return templates.TemplateResponse(
        request, "keywords.html", {"keywords": kws},
    )


@router.post("/settings/keywords/add")
def add_kw(
    pattern: str = Form(...),
    notes: str | None = Form(None),
    db: Session = Depends(get_db),
):
    p = (pattern or "").strip().lower()
    if not p:
        return RedirectResponse("/settings/keywords", 303)
    existing = db.query(HospitalityKeyword).filter_by(pattern=p).first()
    if existing:
        existing.active = True
        if notes and notes.strip():
            existing.notes = notes.strip()
    else:
        db.add(HospitalityKeyword(
            pattern=p,
            notes=(notes or "").strip() or None,
            active=True,
        ))
    db.commit()
    return RedirectResponse("/settings/keywords", 303)


@router.post("/settings/keywords/{kw_id}/toggle")
def toggle_kw(kw_id: int, db: Session = Depends(get_db)):
    kw = db.get(HospitalityKeyword, kw_id)
    if kw:
        kw.active = not kw.active
        db.commit()
    return RedirectResponse("/settings/keywords", 303)


@router.post("/settings/keywords/{kw_id}/delete")
def delete_kw(kw_id: int, db: Session = Depends(get_db)):
    kw = db.get(HospitalityKeyword, kw_id)
    if kw:
        db.delete(kw)
        db.commit()
    return RedirectResponse("/settings/keywords", 303)
