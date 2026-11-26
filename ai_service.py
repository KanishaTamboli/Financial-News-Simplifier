"""
AI simplification service powered by Groq's Llama 3.3 70B model.

Provides:
  - simplify_article(): turns a raw financial news article into a short,
    beginner-friendly, fact-preserving summary.
  - explain_term(): explains a financial term in plain language.

Falls back to a deterministic mock mode when GROQ_API_KEY is not set,
so the app runs end-to-end without live credentials.
"""

from __future__ import annotations

import os
import re
import logging
from typing import List, Tuple

import httpx

logger = logging.getLogger("finnews.ai_service")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = (
    "You are the AI simplification engine for FinNews AI, an educational financial "
    "news platform. Given a financial news article, produce a short, beginner-friendly "
    "explanation that:\n"
    "1. Identifies the main event.\n"
    "2. Removes unnecessary financial jargon, explaining any term you must keep.\n"
    "3. Summarizes only the key information.\n"
    "4. Preserves the facts from the original article — never invent details.\n"
    "5. Clearly separates facts from interpretation.\n"
    "6. Is concise (3-5 short sentences) and uses plain, everyday language.\n"
    "You must NOT give personalized financial advice, recommend buying or selling "
    "any asset, guarantee future market movements, or invent information that is not "
    "in the article. If the article lacks enough information, say so plainly instead "
    "of guessing."
)

TERM_SYSTEM_PROMPT = (
    "You are a financial literacy assistant for FinNews AI. Explain the given financial "
    "term in 2-4 simple sentences a beginner would understand, with a small concrete "
    "example if it helps. Do not give personalized financial advice or recommendations."
)

MOCK_TERMS = {
    "inflation": "Inflation means prices of goods and services increase over time, so the same amount of money buys fewer things than before.",
    "interest rate": "An interest rate is the cost of borrowing money, usually shown as a percentage. When rates rise, loans and mortgages become more expensive.",
    "gdp": "GDP (Gross Domestic Product) measures the total value of everything a country produces in a given period. It's a common way to gauge economic health.",
    "recession": "A recession is a period when a country's economy shrinks for a sustained time, often shown by falling output, rising unemployment, and reduced spending.",
    "bull market": "A bull market is a period when prices of investments, like stocks, are generally rising and investor confidence is high.",
    "bear market": "A bear market is a period when prices of investments are generally falling, often alongside pessimism about the economy.",
    "market capitalization": "Market capitalization is the total value of a company's shares, calculated by multiplying the share price by the number of shares outstanding.",
    "p/e ratio": "The P/E (price-to-earnings) ratio compares a company's share price to its earnings per share, giving a sense of whether a stock is expensive relative to its profits.",
    "dividend": "A dividend is a portion of a company's profit paid out to shareholders, usually on a regular schedule, as a reward for holding its stock.",
    "bonds": "Bonds are loans investors give to governments or companies in exchange for regular interest payments and the return of the original amount at a set future date.",
}


class AIServiceError(Exception):
    """Raised when the upstream Groq API cannot be reached or errors out."""


def is_live() -> bool:
    return bool(GROQ_API_KEY)


async def _call_groq(system_prompt: str, user_prompt: str, max_tokens: int = 400) -> str:
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.3,
        "max_tokens": max_tokens,
    }
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(GROQ_API_URL, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        logger.error("Groq HTTP error (%s): %s", status, exc)
        if status == 429:
            raise AIServiceError("The AI service is currently rate-limited. Please try again shortly.") from exc
        raise AIServiceError("The AI service returned an error.") from exc
    except httpx.RequestError as exc:
        logger.error("Groq network error: %s", exc)
        raise AIServiceError("Could not reach the AI service.") from exc

    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        logger.error("Unexpected Groq response shape: %s", data)
        raise AIServiceError("The AI service returned an unexpected response.") from exc


def _extract_key_points(summary: str) -> List[str]:
    sentences = re.split(r"(?<=[.!?])\s+", summary.strip())
    return [s.strip() for s in sentences if s.strip()][:4]


async def simplify_article(headline: str, content: str, source: str = "") -> Tuple[str, List[str]]:
    if not content or not content.strip():
        raise AIServiceError("This article has no readable content to simplify.")

    if not is_live():
        summary = _mock_simplify(headline, content)
        return summary, _extract_key_points(summary)

    user_prompt = (
        f"Headline: {headline}\n"
        f"Source: {source or 'Unknown'}\n\n"
        f"Article content:\n{content[:6000]}\n\n"
        "Write the simplified, beginner-friendly explanation now."
    )
    summary = await _call_groq(SYSTEM_PROMPT, user_prompt)
    return summary, _extract_key_points(summary)


async def explain_term(term: str) -> str:
    clean_term = term.strip()
    if not clean_term:
        raise AIServiceError("Please provide a financial term to explain.")

    if not is_live():
        return _mock_explain(clean_term)

    user_prompt = f"Explain this financial term for a beginner: {clean_term}"
    return await _call_groq(TERM_SYSTEM_PROMPT, user_prompt, max_tokens=200)


def _mock_simplify(headline: str, content: str) -> str:
    trimmed = content.strip().split(". ")
    gist = ". ".join(trimmed[:2]).rstrip(".") + "."
    return (
        f"Here's the main idea: {gist} In simple terms, this story is about a change that "
        f"could affect everyday costs, investments, or the wider economy. This is a simplified, "
        f"educational summary — not financial advice — based only on the information in the "
        f"original article about \"{headline.strip()}\"."
    )


def _mock_explain(term: str) -> str:
    key = term.strip().lower()
    if key in MOCK_TERMS:
        return MOCK_TERMS[key]
    return (
        f"\"{term.strip()}\" is a financial term. In general, financial terms describe how "
        f"money, markets, or the economy behave. Connect a live Groq API key to get a full "
        f"AI-generated explanation of this specific term."
    )
