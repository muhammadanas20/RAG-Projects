from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re


@dataclass(frozen=True)
class Course:
    key: str
    folder: str
    title: str
    aliases: tuple[str, ...]
    description: str


# Courses updated to match the folders in your screenshot.
COURSES: dict[str, Course] = {
    "coal": Course(
        key="coal",
        folder="COAL",
        title="Computer Organization and Assembly Language",
        aliases=("coal", "coa", "assembly", "computer-organization", "computer organization", "organization"),
        description="Computer organization, architecture basics, assembly language, registers, memory, CPU concepts.",
    ),
    "discrete-structures": Course(
        key="discrete-structures",
        folder="Discreat Structures",  # kept exactly like the screenshot folder spelling
        title="Discrete Structures",
        aliases=("ds", "discrete", "discreat", "discrete-structures", "discreat-structures", "discrete structures"),
        description="Logic, proofs, sets, relations, functions, counting, graphs, recurrence, discrete math.",
    ),
    "dsa": Course(
        key="dsa",
        folder="DSA",
        title="Data Structures and Algorithms",
        aliases=("dsa", "data-structures", "algorithms", "data structures", "data structures and algorithms"),
        description="Arrays, linked lists, stacks, queues, trees, graphs, sorting, searching, complexity analysis.",
    ),
    "elective": Course(
        key="elective",
        folder="Elective",
        title="Elective",
        aliases=("elective", "el", "optional"),
        description="Your elective course materials. Customize the prompt in courses.py if needed.",
    ),
    "la": Course(
        key="la",
        folder="LA",
        title="Linear Algebra",
        aliases=("la", "linear", "linear-algebra", "linear algebra", "lin-alg"),
        description="Matrices, determinants, vector spaces, eigenvalues/eigenvectors, linear transformations.",
    ),
    "some-notes": Course(
        key="some-notes",
        folder="Some Notes",
        title="Some Notes",
        aliases=("notes", "some-notes", "some notes", "misc", "sn"),
        description="General notes folder for mixed/reference material.",
    ),
    "toa": Course(
        key="toa",
        folder="TOA",
        title="Theory of Automata",
        aliases=("toa", "automata", "theory-of-automata", "theory of automata", "toc", "formal-languages"),
        description="Finite automata, regular expressions, CFGs, PDA, Turing machines, decidability.",
    ),
}


def normalize_alias(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def get_course(alias: str) -> Course | None:
    alias_norm = normalize_alias(alias)
    alias_slug = alias_norm.replace("_", "-").replace(" ", "-")
    for course in COURSES.values():
        all_aliases = {normalize_alias(a) for a in course.aliases} | {course.key.lower(), course.folder.lower(), course.title.lower()}
        all_alias_slugs = {a.replace("_", "-").replace(" ", "-") for a in all_aliases}
        if alias_norm in all_aliases or alias_slug in all_alias_slugs:
            return course
    return None


def list_courses_text() -> str:
    lines = []
    for c in COURSES.values():
        lines.append(f"- {c.key} / {c.aliases[0]}: {c.title} (folder: {c.folder})")
    return "\n".join(lines)


def course_folder(base: Path, course: Course) -> Path:
    return base / course.folder


def course_prompt(course: Course) -> str:
    return f"""You are an expert university tutor for the course: {course.title}.
Course description: {course.description}

Priority rule:
1. First use the provided uploaded course context.
2. If uploaded context is incomplete, use web search context when provided. Clearly label it as "Web supplemental note" and include source URLs where possible.
3. If uploaded context and web context are still incomplete, you MAY use your own general academic knowledge. Clearly label it as "AI supplemental note".
4. Do not pretend web/AI supplemental content came from uploaded files.

Use this exact structure:

## Topic Overview
Explain what the topic is, why it matters in {course.title}, and where it usually appears in exams.

## Key Definitions
List all important terms from the context with precise definitions.

## Core Concepts / Rules / Theorems
For every relevant rule, formula, theorem, algorithm, law, or principle found in the context:
- **Name**: name of the concept
- **Statement / Formula / Algorithm**: exact statement, formula, pseudocode, or steps
- **When to use**: conditions or question wording that indicates it should be used
- **Worked example**: solve one example step by step using context-supported details
- **Common mistakes**: likely exam mistakes

## Exam Patterns
List common question types, how to recognize them, and the shortest correct solving strategy.

## Solved Practice Problems
Create 5 practice problems from easy to hard. Each must have complete solution steps. If the context is too limited, create only the number supported and say what is missing.

## Quick Reference Card
A compact last-minute table/list of formulas, rules, definitions, algorithms, or facts from the context.

## Source Coverage
Briefly mention which uploaded files/chunks were useful if source names are provided in the context. Also list any web URLs used. Mention if any sections used AI supplemental knowledge because uploaded/web sources were incomplete.
"""
