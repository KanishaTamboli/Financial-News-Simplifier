(function () {
  "use strict";

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  // ---------- state ----------
  let currentCategory = "";
  let currentQuery = "";
  let articlesCache = [];

  // ---------- elements ----------
  const fetchBtn = $("#fetchBtn");
  const newsGrid = $("#newsGrid");
  const loadingState = $("#loadingState");
  const loadingText = $("#loadingText");
  const errorState = $("#errorState");
  const errorText = $("#errorText");
  const retryBtn = $("#retryBtn");
  const resultsMeta = $("#resultsMeta");
  const modeIndicator = $("#modeIndicator");

  const searchInput = $("#searchInput");
  const searchBtn = $("#searchBtn");
  const categoryChips = $("#categoryChips");

  const termInput = $("#termInput");
  const explainBtn = $("#explainBtn");
  const explainResult = $("#explainResult");
  const termTags = $$(".tag");

  const navToggle = $("#navToggle");
  const navLinks = $("#navLinks");

  const modalBackdrop = $("#modalBackdrop");
  const modalClose = $("#modalClose");
  const modalSource = $("#modalSource");
  const modalHeadline = $("#modalHeadline");
  const modalSummary = $("#modalSummary");
  const modalReadOriginal = $("#modalReadOriginal");

  // ---------- helpers ----------
  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str ?? "";
    return div.innerHTML;
  }

  function formatDate(iso) {
    if (!iso) return "";
    try {
      const d = new Date(iso);
      return d.toLocaleDateString(undefined, { day: "2-digit", month: "short", year: "numeric" }).toUpperCase();
    } catch {
      return "";
    }
  }

  async function safeFetch(url, options) {
    const res = await fetch(url, options);
    let body = null;
    try { body = await res.json(); } catch { /* no body */ }
    if (!res.ok) {
      const message = (body && body.detail) || "Something went wrong. Please try again.";
      throw new Error(message);
    }
    return body;
  }

  // ---------- mobile nav ----------
  navToggle.addEventListener("click", () => {
    const isOpen = navLinks.classList.toggle("is-open");
    navToggle.setAttribute("aria-expanded", String(isOpen));
  });
  navLinks.addEventListener("click", (e) => {
    if (e.target.tagName === "A") navLinks.classList.remove("is-open");
  });

  // ---------- status / mode ----------
  async function loadStatus() {
    try {
      const data = await safeFetch("/api/status");
      if (data.mode === "mock") {
        modeIndicator.textContent = "Running in demo mode — connect NewsAPI & Groq keys for live data.";
      } else {
        modeIndicator.textContent = "Live mode — powered by NewsAPI and Groq Llama 3.3 70B.";
      }
    } catch {
      modeIndicator.textContent = "";
    }
  }

  // ---------- news fetch + render ----------
  function setLoading(isLoading, message) {
    loadingState.hidden = !isLoading;
    if (message) loadingText.textContent = message;
    fetchBtn.disabled = isLoading;
    if (isLoading) {
      errorState.hidden = true;
      newsGrid.innerHTML = "";
    }
  }

  function showError(message) {
    errorState.hidden = false;
    errorText.textContent = message || "Unable to fetch financial news right now. Please try again.";
    loadingState.hidden = true;
  }

  function renderCards(articles) {
    newsGrid.innerHTML = "";
    if (!articles.length) {
      resultsMeta.textContent = "No articles found for this search. Try a different term or category.";
      return;
    }
    resultsMeta.textContent = `Showing ${articles.length} simplified ${articles.length === 1 ? "story" : "stories"}.`;

    const frag = document.createDocumentFragment();
    articles.forEach((a) => {
      const card = document.createElement("article");
      card.className = "news-card";
      card.innerHTML = `
        <div class="news-card-meta">
          <span class="source">${escapeHtml(a.source)}</span>
          <span>${escapeHtml(formatDate(a.published_at))}</span>
        </div>
        <h3>${escapeHtml(a.headline)}</h3>
        <p class="news-card-desc">${escapeHtml(a.description)}</p>
        <div class="ai-block">
          <div class="ai-label">✦ AI SIMPLIFIED</div>
          <p class="ai-summary">Loading simplified summary…</p>
        </div>
        <div class="news-card-footer">
          <span class="category-pill">${escapeHtml(a.category || "Markets")}</span>
          <a class="read-original" href="${a.url ? escapeHtml(a.url) : "#"}" target="_blank" rel="noopener">Read Original →</a>
        </div>
      `;
      card.dataset.id = a.id;
      frag.appendChild(card);

      card.querySelector(".ai-block").addEventListener("click", () => openModal(a));
    });
    newsGrid.appendChild(frag);

    // Kick off simplification for each card, independently, so slow ones
    // don't block fast ones.
    articles.forEach((a) => simplifyCard(a));
  }

  async function simplifyCard(article) {
    const card = newsGrid.querySelector(`[data-id="${CSS.escape(article.id)}"]`);
    if (!card) return;
    const summaryEl = card.querySelector(".ai-summary");
    try {
      const data = await safeFetch("/simplify", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          headline: article.headline,
          content: article.content || article.description || "",
          source: article.source,
        }),
      });
      article.summary = data.summary;
      summaryEl.textContent = data.summary;
    } catch (err) {
      summaryEl.textContent = "AI simplification unavailable for this article right now.";
    }
  }

  async function loadNews() {
    setLoading(true, "Fetching latest financial news…");
    try {
      const params = new URLSearchParams();
      if (currentQuery) params.set("q", currentQuery);
      if (currentCategory) params.set("category", currentCategory);

      const data = await safeFetch(`/news?${params.toString()}`);
      articlesCache = data.articles || [];

      setLoading(true, "AI is simplifying the news…");
      await new Promise((r) => setTimeout(r, 350)); // let the state read naturally
      setLoading(false);
      renderCards(articlesCache);
    } catch (err) {
      setLoading(false);
      showError(err.message);
    }
  }

  fetchBtn.addEventListener("click", loadNews);
  retryBtn.addEventListener("click", loadNews);

  searchBtn.addEventListener("click", () => {
    currentQuery = searchInput.value.trim();
    loadNews();
    document.getElementById("dashboard").scrollIntoView({ behavior: "smooth" });
  });
  searchInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") searchBtn.click();
  });

  categoryChips.addEventListener("click", (e) => {
    const btn = e.target.closest(".chip");
    if (!btn) return;
    $$(".chip").forEach((c) => c.classList.remove("is-active"));
    btn.classList.add("is-active");
    currentCategory = btn.dataset.category || "";
    loadNews();
    document.getElementById("dashboard").scrollIntoView({ behavior: "smooth" });
  });

  // ---------- modal ----------
  function openModal(article) {
    modalSource.textContent = `${article.source} · ${formatDate(article.published_at)}`;
    modalHeadline.textContent = article.headline;
    modalSummary.textContent = article.summary || "Simplified summary is still loading — check back in a moment.";
    modalReadOriginal.href = article.url || "#";
    modalBackdrop.hidden = false;
  }
  function closeModal() {
    modalBackdrop.hidden = true;
  }
  modalClose.addEventListener("click", closeModal);
  modalBackdrop.addEventListener("click", (e) => {
    if (e.target === modalBackdrop) closeModal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeModal();
  });

  // ---------- explain this ----------
  async function explainTerm(term) {
    if (!term) return;
    explainResult.innerHTML = `<p class="explain-placeholder">Thinking through "${escapeHtml(term)}"…</p>`;
    try {
      const data = await safeFetch("/explain", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ term }),
      });
      explainResult.innerHTML = `
        <div>
          <div class="explain-term-title">${escapeHtml(data.term)}</div>
          <div class="explain-term-body">${escapeHtml(data.explanation)}</div>
        </div>
      `;
    } catch (err) {
      explainResult.innerHTML = `<p class="explain-placeholder">Unable to generate an explanation right now. Please try again.</p>`;
    }
  }

  explainBtn.addEventListener("click", () => explainTerm(termInput.value.trim()));
  termInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") explainBtn.click();
  });
  termTags.forEach((tag) => {
    tag.addEventListener("click", () => {
      const term = tag.dataset.term;
      termInput.value = term;
      explainTerm(term);
    });
  });

  // ---------- init ----------
  loadStatus();
})();
