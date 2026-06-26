from __future__ import annotations

from typing import Any, Dict, List, Optional
import re

from .llm import llm_text
from .config import SETTINGS


def _src(hit: Dict[str, Any]) -> Dict[str, Any]:
    return hit.get("_source") or {}


def _needs_location_context(user_query: str, intent: str) -> bool:
    q = (user_query or "").lower()
    return intent in {"portal_link", "contact_info"} or bool(re.search(r"\b(where|which page|which website|view|download|access|submit|find)\b", q))



def build_context(user_query: str, intent: str, hits: List[Dict[str, Any]], max_chars: int = 7000) -> str:
    blocks: List[str] = []
    used = 0
    include_source = _needs_location_context(user_query, intent)

    for h in hits[:12]:
        s = _src(h)
        doc_title = (s.get("doc_title") or "").strip()
        section_path = (s.get("section_path") or "").strip()
        heading = (s.get("heading") or "").strip()
        section = (s.get("section_title") or "").strip()
        topic = (s.get("policy_topic") or "").strip()
        source_url = (s.get("source_url") or s.get("url") or "").strip()
        text = (s.get("text") or s.get("snippet") or "").strip()
        text = re.sub(r"\s+", " ", text)

        meta_parts = [topic, section, heading, section_path, doc_title]
        if include_source and source_url:
            meta_parts.append(source_url)
        meta = " | ".join([x for x in meta_parts if x])
        piece = f"[{meta}] {text}" if meta else text

        if len(piece) > 900:
            piece = piece[:900].rstrip() + "…"

        if used + len(piece) > max_chars:
            break

        blocks.append(piece)
        used += len(piece)

    return "\n".join(blocks).strip()


def synthesize_answer(
    *,
    user_query: str,
    intent: str,
    clarifying_questions: Optional[List[str]],
    hits: List[Dict[str, Any]],
) -> str:
    if not SETTINGS.use_llm_answer_synthesis:
        return ""
    if not SETTINGS.openai_api_key:
        return ""

    ctx = build_context(user_query, intent, hits)
    if not ctx:
        return ""

    has_clarifiers = bool(clarifying_questions)

    system = (
        "You are an IIT international student policy chatbot.\n"
        "STRICT RULES:\n"
        "1) Use ONLY the provided policy context.\n"
        "2) If the policy context supports an answer, answer directly and do NOT add any uncertainty disclaimer afterward.\n"
        "3) Use the fallback sentence ONLY when the context truly does not support the answer: "
        "\"I can’t confirm this from the provided IIT policy excerpts.\"\n"
        "4) Do NOT invent legal consequences, deadlines, fees, office hours, emails, or URLs.\n"
        "5) Do NOT include a Sources section.\n"
        "6) Do NOT include 'Keywords:' anywhere.\n"
        "7) Do NOT include separators like ---.\n"
        "8) For definition questions: give a short, direct explanation.\n"
        "9) For procedure questions: give only steps supported by the context.\n"
        "10) For compare questions: compare both items side by side using only supported facts. "
        "If one side has weaker evidence, do not say it is undefined unless the context truly lacks it; instead say what is supported and what is not explicitly stated.\n"
        "11) If clarifying questions are provided, summarize the relevant policy constraints briefly, then ask for the missing details. "
        "Do not make a final determination while required details are still missing.\n"
        "12) For questions asking where to view, download, access, or submit something, use the provided source page metadata or source URL when the context supports it.\n"
    )

    user = (
        f"User question: {user_query}\n"
        f"Intent: {intent}\n"
        f"Need clarification: {has_clarifiers}\n"
        f"Clarifying questions: {clarifying_questions or []}\n\n"
        f"Policy context:\n{ctx}\n\n"
        "Write the answer now."
    )

    return llm_text(system=system, user=user, temperature=0.2).strip()