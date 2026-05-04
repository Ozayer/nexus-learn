"""
Unified LLM client for Nexus Learn.
Primary: Ollama (local) — Secondary: OpenAI (fallback if Ollama unavailable).
All components should import from here instead of calling openai directly.
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


def _ollama_available():
    try:
        r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


def chat(messages: list[dict], system: str = None) -> str:
    """
    Send a chat request. Tries Ollama first, falls back to OpenAI.

    Args:
        messages: List of {"role": ..., "content": ...} dicts.
        system: Optional system prompt (prepended if provided).

    Returns:
        Response text string.
    """
    if system:
        messages = [{"role": "system", "content": system}] + messages

    if _ollama_available():
        return _ollama_chat(messages)
    return _openai_chat(messages)


def embed(text: str) -> list[float]:
    """
    Generate an embedding vector for the given text.
    Tries Ollama first, falls back to OpenAI.
    """
    if _ollama_available():
        return _ollama_embed(text)
    return _openai_embed(text)


# --- Ollama ---

def _ollama_chat(messages: list[dict]) -> str:
    payload = {"model": OLLAMA_MODEL, "messages": messages, "stream": False}
    r = requests.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload, timeout=120)
    r.raise_for_status()
    return r.json()["message"]["content"]


def _ollama_embed(text: str) -> list[float]:
    payload = {"model": OLLAMA_EMBED_MODEL, "prompt": text}
    r = requests.post(f"{OLLAMA_BASE_URL}/api/embeddings", json=payload, timeout=30)
    r.raise_for_status()
    return r.json()["embedding"]


# --- OpenAI fallback ---

def _openai_chat(messages: list[dict]) -> str:
    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.chat.completions.create(model=OPENAI_MODEL, messages=messages)
    return response.choices[0].message.content


def _openai_embed(text: str) -> list[float]:
    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.embeddings.create(input=text, model="text-embedding-ada-002")
    return response.data[0].embedding
