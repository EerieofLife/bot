from __future__ import annotations

"""Week 3: OpenAI helpers.

We use the LLM for:
  - intent classification
  - slot extraction
  - response narration (NOT eligibility decisions)

All eligibility decisions MUST come from the deterministic rule engine.
"""

from typing import Any, Dict, Optional
import json

from openai import OpenAI

from .config import SETTINGS


_client: Optional[OpenAI] = None


def _get_client() -> Optional[OpenAI]:
    global _client
    if _client is not None:
        return _client
    if not SETTINGS.openai_api_key:
        return None
    _client = OpenAI(api_key=SETTINGS.openai_api_key)
    return _client


def llm_json(
    *,
    system: str,
    user: str,
    schema_hint: Dict[str, Any],
    temperature: float = 0.0,
) -> Dict[str, Any]:
    """Return a dict parsed from the model output.

    Robust behaviors:
      - If no API key, return {}.
      - If parsing fails, try to salvage a JSON object.
    """
    client = _get_client()
    if client is None:
        return {}

    guidance = (
        "You MUST respond with ONLY valid JSON. No markdown. No extra text. "
        "If unsure, use null values.\n\n"
        f"Schema hint (informal): {json.dumps(schema_hint)}"
    )

    resp = client.chat.completions.create(
        model=SETTINGS.openai_chat_model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system + "\n\n" + guidance},
            {"role": "user", "content": user},
        ],
    )
    txt = (resp.choices[0].message.content or "").strip()
    try:
        return json.loads(txt)
    except Exception:
        try:
            start = txt.find("{")
            end = txt.rfind("}")
            if start >= 0 and end > start:
                return json.loads(txt[start : end + 1])
        except Exception:
            pass
        return {}


def llm_text(
    *,
    system: str,
    user: str,
    temperature: float = 0.2,
) -> str:
    client = _get_client()
    if client is None:
        return ""
    resp = client.chat.completions.create(
        model=SETTINGS.openai_chat_model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return (resp.choices[0].message.content or "").strip()
