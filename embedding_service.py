from __future__ import annotations
from openai import OpenAI
from .config import SETTINGS

_client: OpenAI | None = None

def get_client() -> OpenAI:
    global _client
    if _client is None:
        if not SETTINGS.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is missing. Set it in .env")
        _client = OpenAI(api_key=SETTINGS.openai_api_key)
    return _client

def embed_text(text: str) -> list[float]:
    client = get_client()
    resp = client.embeddings.create(
        model=SETTINGS.openai_embed_model,
        input=text
    )
    return resp.data[0].embedding
