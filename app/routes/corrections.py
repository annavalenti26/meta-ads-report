from fastapi import APIRouter, Depends, Form, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from ..classifier import VALID_CATEGORIES, apply_manual_correction
from ._deps import get_db

router = APIRouter()


@router.post("/companies/{company_id}/correct")
def correct(
    company_id: int,
    category: str = Form(...),
    industry: str | None = Form(None),
    db: Session = Depends(get_db),
):
    if category not in VALID_CATEGORIES:
        raise HTTPException(400, "Invalid category.")
    ok = apply_manual_correction(
        db,
        company_id,
        category,
        (industry or "").strip() or None,
    )
    if not ok:
        raise HTTPException(404, "Company not found.")
    return JSONResponse({"ok": True})
