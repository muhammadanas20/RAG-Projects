from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from rank_bm25 import BM25Okapi

INDEX_DIR = Path(__file__).resolve().parent / "indexes"


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9_+\-*/=<>]+", text.lower())


@lru_cache(maxsize=32)
def load_index(course_key: str, mtime: float):
    path = INDEX_DIR / f"{course_key}.json"
    chunks = json.loads(path.read_text(encoding="utf-8"))
    corpus = [tokenize(c.get("text", "")) for c in chunks]
    bm25 = BM25Okapi(corpus) if corpus else None
    return chunks, bm25


def search(course_key: str, query: str, top_k: int = 8) -> list[dict]:
    path = INDEX_DIR / f"{course_key}.json"
    if not path.exists():
        raise FileNotFoundError(f"No index found for '{course_key}'. Add files to knowledge-base folder and run: python ingest.py")
    if path.stat().st_size == 0:
        raise ValueError(f"Index for '{course_key}' is empty. Add course materials and rerun ingestion.")
    chunks, bm25 = load_index(course_key, path.stat().st_mtime)
    if not chunks or bm25 is None:
        raise ValueError(f"Index for '{course_key}' has 0 searchable chunks. Add text-based PDFs/notes and run ingestion again.")

    scores = bm25.get_scores(tokenize(query))
    ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
    results = []
    for i in ranked:
        if scores[i] <= 0 and results:
            continue
        item = dict(chunks[i])
        item["score"] = float(scores[i])
        results.append(item)
    return results


def format_context(results: list[dict], max_chars: int = 18000) -> str:
    pieces = []
    used = 0
    for r in results:
        header = f"SOURCE: {r.get('source')} | CHUNK: {r.get('chunk_id')} | COURSE: {r.get('course_title')}"
        text = r.get("text", "")
        piece = f"{header}\n{text}"
        if used + len(piece) > max_chars:
            remaining = max_chars - used
            if remaining > 500:
                pieces.append(piece[:remaining])
            break
        pieces.append(piece)
        used += len(piece)
    return "\n\n---\n\n".join(pieces)
