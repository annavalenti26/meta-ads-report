from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from .db import SessionLocal, init_db
from .keywords import seed as seed_keywords
from .routes import (
    corrections,
    dashboard,
    history,
    keywords as keywords_route,
    upload,
)

ROOT_DIR = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with SessionLocal() as s:
        seed_keywords(s)
    yield


app = FastAPI(lifespan=lifespan, title="Meta Ads Lead Report")
app.mount("/static", StaticFiles(directory=str(ROOT_DIR / "static")), name="static")

app.include_router(history.router)
app.include_router(upload.router)
app.include_router(dashboard.router)
app.include_router(corrections.router)
app.include_router(keywords_route.router)


@app.exception_handler(404)
async def not_found(_request: Request, _exc):
    return HTMLResponse(
        "<h1>Not found</h1><p><a href='/'>Back to history</a></p>",
        status_code=404,
    )
