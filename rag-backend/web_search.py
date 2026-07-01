from __future__ import annotations

import os
import re
from typing import Any
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup


USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def tavily_search(query: str, max_results: int = 5) -> list[dict[str, str]]:
    """Search using Tavily if TAVILY_API_KEY is configured."""
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not api_key:
        return []

    response = requests.post(
        "https://api.tavily.com/search",
        json={
            "api_key": api_key,
            "query": query,
            "search_depth": "basic",
            "include_answer": False,
            "include_raw_content": False,
            "max_results": max_results,
        },
        timeout=20,
    )
    response.raise_for_status()
    data: dict[str, Any] = response.json()
    results = []
    for item in data.get("results", [])[:max_results]:
        title = clean_text(item.get("title", ""))
        url = clean_text(item.get("url", ""))
        content = clean_text(item.get("content", ""))
        if title and url and content:
            results.append({"title": title, "url": url, "snippet": content, "provider": "tavily"})
    return results


def duckduckgo_lite_search(query: str, max_results: int = 5) -> list[dict[str, str]]:
    """No-key fallback search using DuckDuckGo Lite HTML results.

    This is free and simple, but less reliable than an official API.
    """
    url = f"https://lite.duckduckgo.com/lite/?q={quote_plus(query)}"
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=20)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    results: list[dict[str, str]] = []
    for a in soup.select("a.result-link"):
        title = clean_text(a.get_text(" "))
        href = a.get("href", "")
        if not title or not href:
            continue

        # DDG lite puts snippets in following table rows; find nearby text.
        row = a.find_parent("tr")
        snippet = ""
        if row:
            next_row = row.find_next_sibling("tr")
            if next_row:
                snippet = clean_text(next_row.get_text(" "))

        if href.startswith("//"):
            href = "https:" + href
        results.append({
            "title": title,
            "url": href,
            "snippet": snippet or title,
            "provider": "duckduckgo-lite",
        })
        if len(results) >= max_results:
            break
    return results


def web_search(query: str, course_title: str = "", max_results: int = 5) -> list[dict[str, str]]:
    """Search web using Tavily if configured, otherwise DuckDuckGo Lite.

    Returns a list of {title, url, snippet, provider}.
    """
    enhanced_query = f"{course_title} {query} exam notes examples".strip()

    try:
        tavily_results = tavily_search(enhanced_query, max_results=max_results)
        if tavily_results:
            return tavily_results
    except Exception as exc:
        print(f"[web-search] Tavily failed, falling back to DuckDuckGo Lite: {exc}")

    try:
        return duckduckgo_lite_search(enhanced_query, max_results=max_results)
    except Exception as exc:
        print(f"[web-search] DuckDuckGo Lite failed: {exc}")
        return []


def format_web_context(results: list[dict[str, str]], max_chars: int = 8000) -> str:
    pieces = []
    used = 0
    for i, r in enumerate(results, start=1):
        piece = (
            f"WEB SOURCE {i}\n"
            f"Title: {r.get('title', '')}\n"
            f"URL: {r.get('url', '')}\n"
            f"Provider: {r.get('provider', '')}\n"
            f"Snippet: {r.get('snippet', '')}"
        )
        if used + len(piece) > max_chars:
            break
        pieces.append(piece)
        used += len(piece)
    return "\n\n---\n\n".join(pieces)
