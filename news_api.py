"""
NewsAPI integration.

Handles fetching the latest financial / business news. Falls back to a
small curated set of mock articles when NEWS_API_KEY is not configured,
so the application is fully runnable without live credentials.
"""

from __future__ import annotations

import os
import logging
from datetime import datetime, timezone
from typing import List, Optional

import httpx

logger = logging.getLogger("finnews.news_api")

NEWS_API_KEY = os.getenv("NEWS_API_KEY", "").strip()
NEWS_API_URL = "https://newsapi.org/v2/everything"
NEWS_API_TOP_HEADLINES_URL = "https://newsapi.org/v2/top-headlines"

CATEGORY_QUERIES = {
    "Markets": "stock market OR equities OR Wall Street",
    "Stocks": "stocks OR shares OR earnings",
    "Economy": "economy OR inflation OR GDP OR jobs report",
    "Business": "business OR corporate OR merger",
    "Banking": "bank OR banking OR federal reserve OR central bank",
    "Technology": "tech company OR technology stocks",
    "Global Finance": "global finance OR world economy OR currency",
}

MOCK_ARTICLES = [
    {
        "id": "mock-1",
        "source": "Reuters",
        "headline": "Global Markets React to Interest Rate Decision",
        "description": "Central banks adjust rates in an effort to balance inflation control with economic growth.",
        "content": (
            "The Federal Reserve announced a change to its benchmark interest rate on Thursday, "
            "citing persistent inflation pressures and a resilient labor market. Equity markets "
            "swung in early trading as investors weighed the impact on borrowing costs, corporate "
            "earnings, and consumer spending. Analysts noted that the decision signals a cautious "
            "approach heading into next quarter, with policymakers keeping future moves data-dependent."
        ),
        "url": "https://www.reuters.com/markets/",
        "image_url": None,
        "published_at": datetime.now(timezone.utc).isoformat(),
        "category": "Markets",
    },
    {
        "id": "mock-2",
        "source": "Bloomberg",
        "headline": "Tech Giant Reports Record Quarterly Earnings",
        "description": "Strong cloud and AI division revenue drives profit beyond analyst expectations.",
        "content": (
            "A leading technology company posted quarterly revenue well above Wall Street forecasts, "
            "driven largely by growth in its cloud computing and artificial intelligence divisions. "
            "The company also raised its full-year guidance, pointing to sustained enterprise demand. "
            "Shares rose in after-hours trading following the announcement, while some analysts "
            "cautioned that valuations remain stretched relative to historical averages."
        ),
        "url": "https://www.bloomberg.com/markets",
        "image_url": None,
        "published_at": datetime.now(timezone.utc).isoformat(),
        "category": "Technology",
    },
    {
        "id": "mock-3",
        "source": "Financial Times",
        "headline": "Inflation Slows for Third Consecutive Month",
        "description": "Cooling energy and housing costs contribute to a broader easing in price growth.",
        "content": (
            "New government data showed consumer prices rose at a slower annual pace for the third "
            "straight month, driven by declining energy costs and a moderation in housing inflation. "
            "Economists say the trend supports the case for a more patient approach to monetary policy, "
            "though core inflation in services remains elevated. Markets reacted positively, with bond "
            "yields easing on expectations of a steadier rate path ahead."
        ),
        "url": "https://www.ft.com/markets",
        "image_url": None,
        "published_at": datetime.now(timezone.utc).isoformat(),
        "category": "Economy",
    },
    {
        "id": "mock-4",
        "source": "Associated Press",
        "headline": "Major Bank Announces Merger with Regional Lender",
        "description": "The deal aims to expand retail banking presence across new metropolitan markets.",
        "content": (
            "One of the country's largest banks confirmed plans to acquire a mid-sized regional lender "
            "in a deal valued at several billion dollars. The merger, pending regulatory approval, is "
            "expected to expand the acquirer's retail footprint and deposit base. Executives framed the "
            "move as a response to rising compliance costs and the need for greater scale in digital "
            "banking infrastructure."
        ),
        "url": "https://apnews.com/hub/business",
        "image_url": None,
        "published_at": datetime.now(timezone.utc).isoformat(),
        "category": "Banking",
    },
    {
        "id": "mock-5",
        "source": "CNBC",
        "headline": "Oil Prices Climb on Supply Concerns",
        "description": "Geopolitical tensions and production cuts push crude prices to a three-month high.",
        "content": (
            "Crude oil prices rose sharply this week after several major producers signaled further "
            "output cuts, adding to concerns about tightening global supply. The move has raised "
            "questions about its downstream effect on transportation and manufacturing costs. Analysts "
            "are watching whether the increase feeds into broader inflation figures in the coming months."
        ),
        "url": "https://www.cnbc.com/energy/",
        "image_url": None,
        "published_at": datetime.now(timezone.utc).isoformat(),
        "category": "Global Finance",
    },
    {
        "id": "mock-6",
        "source": "Wall Street Journal",
        "headline": "Retail Sector Shows Resilience Despite Higher Rates",
        "description": "Consumer spending holds steady as shoppers shift toward value-focused purchases.",
        "content": (
            "Retail sales data released this week beat analyst expectations, suggesting consumers "
            "remain willing to spend despite elevated borrowing costs. Discount and value-oriented "
            "retailers reported the strongest gains, while luxury segments showed signs of slowing. "
            "Economists say the figures complicate the outlook for policymakers weighing further "
            "rate decisions."
        ),
        "url": "https://www.wsj.com/finance",
        "image_url": None,
        "published_at": datetime.now(timezone.utc).isoformat(),
        "category": "Business",
    },
]


def is_live() -> bool:
    return bool(NEWS_API_KEY)


async def fetch_news(query: Optional[str] = None, category: Optional[str] = None, page_size: int = 12) -> List[dict]:
    """
    Fetch latest financial news. Uses the real NewsAPI when a key is
    configured, otherwise returns curated mock articles filtered to
    roughly match the requested query/category.
    """
    if not is_live():
        return _mock_search(query, category)

    search_terms = query or CATEGORY_QUERIES.get(category, "finance OR markets OR economy")

    params = {
        "q": search_terms,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": min(page_size, 20),
        "apiKey": NEWS_API_KEY,
    }

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.get(NEWS_API_URL, params=params)
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPStatusError as exc:
        logger.error("NewsAPI HTTP error: %s", exc)
        raise NewsAPIError("NewsAPI returned an error response.") from exc
    except httpx.RequestError as exc:
        logger.error("NewsAPI network error: %s", exc)
        raise NewsAPIError("Could not reach NewsAPI.") from exc

    articles = []
    for idx, item in enumerate(data.get("articles", [])):
        articles.append(
            {
                "id": f"live-{idx}-{hash(item.get('url', idx))}",
                "source": (item.get("source") or {}).get("name", "Unknown Source"),
                "headline": item.get("title") or "Untitled",
                "description": item.get("description") or "",
                "content": item.get("content") or item.get("description") or "",
                "url": item.get("url"),
                "image_url": item.get("urlToImage"),
                "published_at": item.get("publishedAt"),
                "category": category or "Markets",
            }
        )
    return articles


def _mock_search(query: Optional[str], category: Optional[str]) -> List[dict]:
    results = MOCK_ARTICLES
    if category:
        results = [a for a in results if a["category"].lower() == category.lower()] or MOCK_ARTICLES
    if query:
        q = query.lower()
        filtered = [
            a for a in results
            if q in a["headline"].lower() or q in a["description"].lower() or q in a["content"].lower()
        ]
        results = filtered or results
    return results


class NewsAPIError(Exception):
    """Raised when the upstream NewsAPI cannot be reached or errors out."""
