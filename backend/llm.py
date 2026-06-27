"""Answer generation — provider-agnostic over Gemini (primary) and Ollama (offline).

The provider is chosen by `LLM_PROVIDER`. Both implement a single `generate()`
that takes a system prompt + user prompt and returns text. The RAG orchestration
(`answer_query`) is provider-independent.
"""

from __future__ import annotations

import time
from typing import Protocol

from backend import config, prompts
from backend.retrieval import RetrievedChunk, retrieve


class LLMProvider(Protocol):
    name: str

    def generate(self, system_prompt: str, user_prompt: str) -> str: ...


class GeminiProvider:
    """Google Gemini via the google-genai SDK."""

    def __init__(self) -> None:
        if not config.GEMINI_API_KEY:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Add it to .env or switch LLM_PROVIDER=ollama."
            )
        from google import genai

        self.name = f"gemini:{config.GEMINI_MODEL}"
        self._client = genai.Client(api_key=config.GEMINI_API_KEY)
        self._model = config.GEMINI_MODEL

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        from google.genai import types

        resp = self._client.models.generate_content(
            model=self._model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.2,
                # Disable "thinking" on 2.5 models — grounded RAG doesn't need it,
                # and it roughly halves latency for the live demo. Ignored by models
                # that don't support thinking.
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )
        return (resp.text or "").strip()


class OllamaProvider:
    """Local Gemma via Ollama — fully offline, no API key."""

    def __init__(self) -> None:
        import ollama

        self.name = f"ollama:{config.OLLAMA_MODEL}"
        self._client = ollama.Client(host=config.OLLAMA_HOST)
        self._model = config.OLLAMA_MODEL

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        resp = self._client.chat(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            options={"temperature": 0.2},
        )
        return resp["message"]["content"].strip()


_provider: LLMProvider | None = None


def get_provider() -> LLMProvider:
    """Build (once) the configured LLM provider."""
    global _provider
    if _provider is None:
        if config.LLM_PROVIDER == "ollama":
            _provider = OllamaProvider()
        elif config.LLM_PROVIDER == "gemini":
            _provider = GeminiProvider()
        else:
            raise RuntimeError(
                f"Unknown LLM_PROVIDER '{config.LLM_PROVIDER}'. Use 'gemini' or 'ollama'."
            )
    return _provider


def _sources_payload(chunks: list[RetrievedChunk]) -> list[dict]:
    """De-duplicate chunks down to one citation card per source document."""
    by_url: dict[str, dict] = {}
    for c in chunks:
        existing = by_url.get(c.url)
        if existing and existing["relevance_score"] >= c.relevance_score:
            continue
        excerpt = c.text.strip().replace("\n", " ")
        if len(excerpt) > 240:
            excerpt = excerpt[:237] + "..."
        by_url[c.url] = {
            "title": c.title,
            "url": c.url,
            "excerpt": excerpt,
            "relevance_score": c.relevance_score,
        }
    return sorted(by_url.values(), key=lambda s: s["relevance_score"], reverse=True)


def answer_query(message: str, conversation_history: list[dict] | None = None) -> dict:
    """Full RAG turn: retrieve -> ground -> generate. Returns the API payload.

    Falls back to the canned "I don't know" answer (no LLM call) when retrieval
    finds nothing above threshold — the demo's anti-hallucination guarantee.
    """
    conversation_history = conversation_history or []
    started = time.time()

    chunks = retrieve(message)

    if not chunks:
        return {
            "answer": prompts.NO_CONTEXT_ANSWER,
            "sources": [],
            "found_context": False,
            "query_time_ms": int((time.time() - started) * 1000),
            "retrieval_context": [],
        }

    provider = get_provider()
    user_prompt = prompts.build_user_prompt(chunks, conversation_history, message)
    answer = provider.generate(prompts.SYSTEM_PROMPT, user_prompt)

    return {
        "answer": answer,
        "sources": _sources_payload(chunks),
        "found_context": True,
        "query_time_ms": int((time.time() - started) * 1000),
        # Raw retrieved chunk texts — used by the DeepEval harness, ignored by the API.
        "retrieval_context": [c.text for c in chunks],
    }
