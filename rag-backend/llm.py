from __future__ import annotations

import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()


def generate_study_content(context: str, topic: str, system_prompt: str, web_context: str = "") -> str:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key.startswith("replace_"):
        raise RuntimeError("GROQ_API_KEY is missing. Put it in rag-backend/.env")

    client = Groq(api_key=api_key)
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    if context.strip() or web_context.strip():
        user_message = f"""COURSE MATERIAL CONTEXT from uploaded files:
---
{context if context.strip() else "No matching uploaded course context found."}
---

WEB SEARCH CONTEXT, if available:
---
{web_context if web_context.strip() else "No web search context provided."}
---

TASK: Generate a complete exam-preparation document for this topic: {topic}
Notes:
Important rules for content:
1. Use uploaded COURSE MATERIAL CONTEXT first and treat it as the main source.
2. Use WEB SEARCH CONTEXT second when uploaded context is incomplete.
3. If both uploaded context and web context are insufficient, use your general academic knowledge to complete the document.
4. Clearly label anything from web as "Web supplemental note". Include the relevant source URL from WEB SEARCH CONTEXT when possible.
5. Do not pretend web/AI supplemental content came from uploaded course files.
6. Keep it highly exam-focused, structured, and practical.
"""
    else:
        user_message = f"No relevant uploaded context or web context was found for topic: {topic}. Generate a helpful exam-prep document using general academic knowledge, but clearly label the whole answer as AI supplemental because no matching source was found."

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        temperature=0.1,
        max_tokens=4096,
    )
    return response.choices[0].message.content or "No content generated."
