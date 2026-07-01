from __future__ import annotations

import os
import re
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from courses import COURSES, get_course, list_courses_text, course_prompt
from search import search, format_context
from web_search import web_search, format_web_context
from llm import generate_study_content
from docgen import markdown_to_docx, OUTPUT_DIR

app = FastAPI(title="QuizPrep RAG API", version="1.0.0")


class QuizRequest(BaseModel):
    course_alias: str = Field(..., examples=["la", "dsa", "toa"])
    topic: str = Field(..., examples=["eigenvalues", "binary search trees"])


@app.get("/health")
def health():
    return {"status": "ok", "courses": list(COURSES.keys())}


@app.get("/courses")
def courses():
    return {
        "courses": [
            {"key": c.key, "folder": c.folder, "title": c.title, "aliases": list(c.aliases), "description": c.description}
            for c in COURSES.values()
        ]
    }


@app.post("/generate")
def generate(req: QuizRequest):
    course = get_course(req.course_alias)
    if not course:
        raise HTTPException(status_code=400, detail=f"Unknown course '{req.course_alias}'. Valid courses:\n{list_courses_text()}")
    topic = req.topic.strip()
    if len(topic) < 2:
        raise HTTPException(status_code=400, detail="Topic is too short.")

    try:
        results = search(course.key, topic, top_k=int(os.getenv("TOP_K", "8")))
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    context = format_context(results, max_chars=int(os.getenv("MAX_CONTEXT_CHARS", "18000")))

    web_results = []
    web_context = ""
    if os.getenv("ENABLE_WEB_SEARCH", "true").lower() in {"1", "true", "yes", "on"}:
        web_results = web_search(topic, course.title, max_results=int(os.getenv("WEB_SEARCH_MAX_RESULTS", "5")))
        web_context = format_web_context(web_results, max_chars=int(os.getenv("MAX_WEB_CONTEXT_CHARS", "8000")))

    try:
        content = generate_study_content(context, topic, course_prompt(course), web_context=web_context)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"LLM/API error: {exc}")

    safe_topic = re.sub(r"[^\w\s-]", "", topic).strip().replace(" ", "_")[:60] or "topic"
    filename = f"QuizPrep_{course.key}_{safe_topic}.docx"
    file_path = markdown_to_docx(content, topic, course.title, filename)
    return {
        "status": "ok",
        "course": course.key,
        "topic": topic,
        "filename": filename,
        "file_path": file_path,
        "download_url": f"/download/{filename}",
        "sources": [{"source": r.get("source"), "chunk_id": r.get("chunk_id"), "score": r.get("score")} for r in results],
        "web_sources": web_results,
    }


@app.get("/download/{filename}")
def download(filename: str):
    safe = Path(filename).name
    path = OUTPUT_DIR / safe
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", filename=safe)
