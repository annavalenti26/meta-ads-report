from fastapi import APIRouter, Depends, Request
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ..models import Upload
from ..templating import templates
from ._deps import get_db

router = APIRouter()


@router.get("/")
def history_page(request: Request, db: Session = Depends(get_db)):
    uploads = db.query(Upload).order_by(desc(Upload.uploaded_at)).all()
    return templates.TemplateResponse(
        request, "history.html", {"uploads": uploads},
    )
