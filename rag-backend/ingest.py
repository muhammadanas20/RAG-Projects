from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Iterable

import pdfplumber
from docx import Document
from pptx import Presentation

from courses import COURSES, get_course, course_folder

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_BASE = ROOT / "knowledge-base"
INDEX_DIR = Path(__file__).resolve().parent / "indexes"
CHUNK_SIZE_WORDS = 420
CHUNK_OVERLAP_WORDS = 70
SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md", ".docx", ".pptx"}


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(text: str, size: int = CHUNK_SIZE_WORDS, overlap: int = CHUNK_OVERLAP_WORDS) -> list[str]:
    words = text.split()
    if not words:
        return []
    step = max(1, size - overlap)
    chunks = []
    for start in range(0, len(words), step):
        chunk = " ".join(words[start:start + size]).strip()
        if chunk:
            chunks.append(chunk)
        if start + size >= len(words):
            break
    return chunks


def file_fingerprint(path: Path) -> dict:
    """Return a stable fingerprint so unchanged files do not need re-processing."""
    stat = path.stat()
    sha = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(block)
    return {
        "size": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
        "sha256": sha.hexdigest(),
    }


def extract_pdf(path: Path) -> str:
    pieces = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                pieces.append(f"[Page {i}]\n{text}")
    return "\n\n".join(pieces)


def extract_docx(path: Path) -> str:
    doc = Document(path)
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def extract_pptx(path: Path) -> str:
    prs = Presentation(path)
    parts = []
    for slide_no, slide in enumerate(prs.slides, start=1):
        slide_parts = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                slide_parts.append(shape.text.strip())
        if slide_parts:
            parts.append(f"[Slide {slide_no}]\n" + "\n".join(slide_parts))
    return "\n\n".join(parts)


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_pdf(path)
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix == ".docx":
        return extract_docx(path)
    if suffix == ".pptx":
        return extract_pptx(path)
    return ""


def iter_materials(folder: Path) -> Iterable[Path]:
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS and not path.name.startswith("~$"):
            yield path


def load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def process_file(course, folder: Path, file_path: Path) -> tuple[list[dict], dict]:
    rel = str(file_path.relative_to(folder)).replace("\\", "/")
    fingerprint = file_fingerprint(file_path)
    text = clean_text(extract_text(file_path))

    chunks_out = []
    for idx, chunk in enumerate(chunk_text(text), start=1):
        chunks_out.append({
            "course": course.key,
            "course_title": course.title,
            "source": rel,
            "chunk_id": idx,
            "text": chunk,
        })

    manifest_entry = {
        **fingerprint,
        "chunks": len(chunks_out),
    }
    return chunks_out, manifest_entry


def ingest_course(course_key: str, rebuild: bool = False) -> int:
    course = COURSES[course_key]
    folder = course_folder(KNOWLEDGE_BASE, course)
    folder.mkdir(parents=True, exist_ok=True)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    index_path = INDEX_DIR / f"{course.key}.json"
    manifest_path = INDEX_DIR / f"{course.key}.manifest.json"

    old_chunks: list[dict] = [] if rebuild else load_json(index_path, [])
    old_manifest: dict = {} if rebuild else load_json(manifest_path, {})

    old_chunks_by_source: dict[str, list[dict]] = {}
    for chunk in old_chunks:
        old_chunks_by_source.setdefault(chunk.get("source", ""), []).append(chunk)

    new_manifest = {}
    final_chunks: list[dict] = []
    files = list(iter_materials(folder))
    current_sources = set()

    if not files:
        print(f"[{course.key}] No supported files found in: {folder}")

    added = changed = reused = deleted = failed = 0

    for file_path in files:
        rel = str(file_path.relative_to(folder)).replace("\\", "/")
        current_sources.add(rel)
        fingerprint = file_fingerprint(file_path)
        previous = old_manifest.get(rel)

        if not rebuild and previous and previous.get("sha256") == fingerprint["sha256"] and rel in old_chunks_by_source:
            # File is unchanged, reuse its previous chunks.
            final_chunks.extend(old_chunks_by_source[rel])
            new_manifest[rel] = previous
            reused += 1
            print(f"[{course.key}] Reused unchanged: {rel}")
            continue

        try:
            print(f"[{course.key}] Processing {'changed' if previous else 'new'} file: {rel}")
            file_chunks, manifest_entry = process_file(course, folder, file_path)
            final_chunks.extend(file_chunks)
            new_manifest[rel] = manifest_entry
            if previous:
                changed += 1
            else:
                added += 1
        except Exception as exc:
            failed += 1
            print(f"  WARNING: skipped {rel}: {exc}")
            # If processing failed but old chunks exist, keep old chunks instead of deleting them.
            if previous and rel in old_chunks_by_source:
                print(f"  Keeping previous chunks for {rel}")
                final_chunks.extend(old_chunks_by_source[rel])
                new_manifest[rel] = previous

    for old_source in old_manifest:
        if old_source not in current_sources:
            deleted += 1
            print(f"[{course.key}] Removed deleted file from index: {old_source}")

    index_path.write_text(json.dumps(final_chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest_path.write_text(json.dumps(new_manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"[{course.key}] Indexed {len(final_chunks)} chunks -> {index_path}\n"
        f"           files: {added} new, {changed} changed, {reused} unchanged reused, {deleted} deleted, {failed} failed"
    )
    return len(final_chunks)


def parse_args():
    parser = argparse.ArgumentParser(description="Index QuizPrep course materials incrementally.")
    parser.add_argument(
        "--course",
        help="Only ingest one course, e.g. la, dsa, toa, coal, ds, notes, elective",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Force full rebuild instead of reusing unchanged files.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    print(f"Knowledge base: {KNOWLEDGE_BASE}")
    print(f"Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")
    print(f"Mode: {'FULL REBUILD' if args.rebuild else 'incremental update'}\n")

    if args.course:
        course = get_course(args.course)
        if not course:
            valid = ", ".join(COURSES.keys())
            raise SystemExit(f"Unknown course '{args.course}'. Valid: {valid}")
        total = ingest_course(course.key, rebuild=args.rebuild)
    else:
        total = 0
        for key in COURSES:
            total += ingest_course(key, rebuild=args.rebuild)
    print(f"\nDone. Total chunks in selected indexes: {total}")


if __name__ == "__main__":
    main()
