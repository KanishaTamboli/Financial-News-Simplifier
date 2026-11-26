"""
FinNews AI - Financial News Simplifier
A single, integrated full-stack FastAPI application: it serves the
frontend (templates + static assets) AND exposes the REST API that
powers it, so the whole project runs as one process.

Run with:
    uvicorn app.main:app --reload
"""

from __future__ import annotations

import logging
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # Load .env before anything reads os.environ

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.models.schemas import (
    ExplainRequest,
    ExplainResponse,
    HealthResponse,
    NewsResponse,
    RootResponse,
    SimplifyRequest,
    SimplifyResponse,
)
from app.services import ai_service, news_api

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("finnews")

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="FinNews AI",
    description="AI-powered financial news simplification platform.",
    version="1.0.0",
)

# CORS: the frontend is served by this same app, but CORS is enabled so the
# API can also be called from a separately hosted frontend during development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def current_mode() -> str:
    """'live' only when BOTH upstream APIs have configured keys."""
    return "live" if (news_api.is_live() and ai_service.is_live()) else "mock"


# ---------------------------------------------------------------------------
# Frontend
# ---------------------------------------------------------------------------

@app.get("/", include_in_schema=False)
async def serve_frontend(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "mode": current_mode()},
    )


# ---------------------------------------------------------------------------
# Status endpoints
# ---------------------------------------------------------------------------

@app.get("/api/status", response_model=RootResponse, tags=["status"])
async def status():
    return RootResponse(mode=current_mode())


@app.get("/health", response_model=HealthResponse, tags=["status"])
async def health():
    return HealthResponse(status="healthy")


# ---------------------------------------------------------------------------
# News
# ---------------------------------------------------------------------------

@app.get("/news", response_model=NewsResponse, tags=["news"])
async def get_news(q: str | None = None, category: str | None = None):
    """Fetch the latest financial news, optionally filtered by search term or category."""
    try:
        articles = await news_api.fetch_news(query=q, category=category)
    except news_api.NewsAPIError:
        logger.exception("Failed to fetch news")
        return JSONResponse(
            status_code=502,
            content={"detail": "Unable to fetch financial news right now. Please try again."},
        )
    except Exception:
        logger.exception("Unexpected error fetching news")
        return JSONResponse(
            status_code=500,
            content={"detail": "Something went wrong while loading the news. Please try again."},
        )

    return NewsResponse(mode=current_mode(), count=len(articles), articles=articles)


# ---------------------------------------------------------------------------
# AI Simplification
# ---------------------------------------------------------------------------

@app.post("/simplify", response_model=SimplifyResponse, tags=["ai"])
async def simplify(payload: SimplifyRequest):
    try:
        summary, key_points = await ai_service.simplify_article(
            headline=payload.headline,
            content=payload.content,
            source=payload.source or "",
        )
    except ai_service.AIServiceError as exc:
        logger.warning("AI simplify error: %s", exc)
        return JSONResponse(
            status_code=502,
            content={"detail": "Unable to simplify this article right now. Please try again."},
        )
    except Exception:
        logger.exception("Unexpected error during simplification")
        return JSONResponse(
            status_code=500,
            content={"detail": "Something went wrong while simplifying this article."},
        )

    return SimplifyResponse(mode=current_mode(), summary=summary, key_points=key_points)


# ---------------------------------------------------------------------------
# Term explanation
# ---------------------------------------------------------------------------

@app.post("/explain", response_model=ExplainResponse, tags=["ai"])
async def explain(payload: ExplainRequest):
    try:
        explanation = await ai_service.explain_term(payload.term)
    except ai_service.AIServiceError as exc:
        logger.warning("AI explain error: %s", exc)
        return JSONResponse(
            status_code=502,
            content={"detail": "Unable to generate an explanation right now. Please try again."},
        )
    except Exception:
        logger.exception("Unexpected error during term explanation")
        return JSONResponse(
            status_code=500,
            content={"detail": "Something went wrong while explaining this term."},
        )

    return ExplainResponse(mode=current_mode(), term=payload.term, explanation=explanation)


# ---------------------------------------------------------------------------
# Generic error handling — never leak raw tracebacks to the client
# ---------------------------------------------------------------------------

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred. Please try again."},
    )
