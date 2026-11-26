# FinNews AI — Financial News Simplifier

An AI-powered financial news platform that fetches the latest financial news
and turns it into short, beginner-friendly summaries — built as a single,
integrated full-stack application (FastAPI serves both the API and the
frontend).

> **Educational purposes only.** FinNews AI does not provide personalized
> financial advice, investment recommendations, or predictions.

---

## ✨ Features

- **Fetch & Simplify** — pulls the latest financial/business news (NewsAPI)
  and simplifies each article with Groq's Llama 3.3 70B model.
- **Explain This** — plain-language explanations of financial terms
  (inflation, P/E ratio, bonds, recession, etc.).
- **Search & categories** — Markets, Stocks, Economy, Business, Banking,
  Technology, Global Finance.
- **Responsive, dynamic UI** — glassmorphism "Midnight Plum × Electric
  Violet" design; works on desktop, laptop, tablet, and mobile.
- **Graceful loading & error states** — skeleton cards, animated loading
  text, and friendly error messages (no raw stack traces reach the user).
- **Mock mode** — the entire app runs end-to-end with realistic sample data
  even without API keys, so you can try it immediately.

---

## 🗂 Project structure

```text
finnews-ai/
├── app/
│   ├── main.py                 # FastAPI app: routes + serves the frontend
│   ├── services/
│   │   ├── news_api.py         # NewsAPI integration (+ mock fallback)
│   │   └── ai_service.py       # Groq / Llama 3.3 70B integration (+ mock fallback)
│   ├── models/
│   │   └── schemas.py          # Pydantic request/response models
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── css/style.css
│       └── js/script.js
├── .env                        # API keys (placeholders — fill in your own)
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 🚀 Getting started

```bash
cd finnews-ai
pip install -r requirements.txt
```

### 1. Configure API keys (optional)

Open `.env` and add your keys:

```env
NEWS_API_KEY=your_newsapi_key
GROQ_API_KEY=your_groq_api_key
```

- Get a NewsAPI key at https://newsapi.org
- Get a Groq API key at https://console.groq.com

Leave them blank (or delete the file) to run in **mock mode** — you'll still
get a fully working app with sample articles and canned explanations.

### 2. Run the app

```bash
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000** in your browser. The frontend and API are
served from the same FastAPI process.

---

## 🔌 API reference

| Method | Endpoint      | Description                                      |
|--------|---------------|---------------------------------------------------|
| GET    | `/`           | Serves the web frontend                           |
| GET    | `/api/status` | App status + whether running in live/mock mode    |
| GET    | `/health`     | `{ "status": "healthy" }`                          |
| GET    | `/news`       | Latest financial news (`?q=` and `?category=`)     |
| POST   | `/simplify`   | `{ headline, content, source }` → AI summary       |
| POST   | `/explain`    | `{ term }` → plain-language explanation            |

All endpoints return friendly, generic error messages (HTTP 502/500) if an
upstream API fails — technical details are logged server-side only.

---

## 🔐 Security notes

- API keys live only in `.env`, read server-side via environment variables.
- `.env` is included in `.gitignore` — never commit real credentials.
- The frontend never talks to NewsAPI or Groq directly; all calls are proxied
  through the FastAPI backend.
- CORS is enabled for local development flexibility.

---

## 🎨 Design system

**Midnight Plum × Electric Violet** — a dark editorial theme built for an
"AI newsroom" feel rather than a typical blue/green fintech dashboard.

| Token              | Hex       |
|---------------------|-----------|
| Background          | `#09070D` |
| Secondary background| `#110D18` |
| Glass cards         | `#17121F` |
| Primary accent      | `#A855F7` |
| Secondary accent    | `#E879F9` |
| Highlight           | `#C4B5FD` |
| Text                | `#F8F7FB` |
| Secondary text      | `#9B94A8` |

Typefaces: **Fraunces** (display/headlines) + **Inter** (body/UI).
