"""
Pydantic models used for request validation and response shaping
across the FinNews AI API.
"""

from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "healthy"


class RootResponse(BaseModel):
    app: str = "FinNews AI"
    status: str = "online"
    mode: str = Field(description="'live' when real API keys are configured, otherwise 'mock'")
    version: str = "1.0.0"


class Article(BaseModel):
    """A single news article as returned to the frontend."""

    id: str
    source: str
    headline: str
    description: Optional[str] = ""
    content: Optional[str] = ""
    url: Optional[str] = None
    image_url: Optional[str] = None
    published_at: Optional[str] = None
    category: Optional[str] = "Markets"


class NewsResponse(BaseModel):
    mode: str
    count: int
    articles: List[Article]


class SimplifyRequest(BaseModel):
    headline: str = Field(..., min_length=1, max_length=500)
    content: str = Field(..., min_length=1, max_length=8000)
    source: Optional[str] = None


class SimplifyResponse(BaseModel):
    mode: str
    summary: str
    key_points: List[str] = []


class ExplainRequest(BaseModel):
    term: str = Field(..., min_length=1, max_length=120)


class ExplainResponse(BaseModel):
    mode: str
    term: str
    explanation: str


class SearchRequest(BaseModel):
    query: Optional[str] = ""
    category: Optional[str] = None
