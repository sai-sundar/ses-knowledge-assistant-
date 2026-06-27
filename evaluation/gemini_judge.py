"""A Gemini-backed judge model for DeepEval.

DeepEval defaults to an OpenAI judge. This wrapper plugs Gemini in instead, so
evaluation runs on the same free Gemini credits as the app and needs no OpenAI
key. It supports DeepEval's schema-based (structured JSON) generation path, which
the metrics rely on for reliable parsing.
"""

from __future__ import annotations

from deepeval.models import DeepEvalBaseLLM
from pydantic import BaseModel

from backend import config


class GeminiJudge(DeepEvalBaseLLM):
    def __init__(self, model_name: str | None = None) -> None:
        if not config.GEMINI_API_KEY:
            raise RuntimeError(
                "GEMINI_API_KEY is required to run evaluation (the DeepEval judge uses Gemini). "
                "Add it to .env."
            )
        from google import genai

        self.model_name = model_name or config.DEEPEVAL_JUDGE_MODEL
        self._client = genai.Client(api_key=config.GEMINI_API_KEY)

    def load_model(self):
        return self._client

    def get_model_name(self) -> str:
        return f"gemini-judge:{self.model_name}"

    def generate(self, prompt: str, schema: type[BaseModel] | None = None):
        """Sync generation. When DeepEval passes a pydantic `schema`, use Gemini
        structured output and return a populated instance; otherwise return text."""
        from google.genai import types

        if schema is not None:
            resp = self._client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.0,
                ),
            )
            parsed = resp.parsed
            # google-genai returns a parsed instance; fall back to manual validate.
            return parsed if isinstance(parsed, schema) else schema.model_validate_json(resp.text)

        resp = self._client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.0),
        )
        return (resp.text or "").strip()

    async def a_generate(self, prompt: str, schema: type[BaseModel] | None = None):
        """Async generation via the SDK's aio client."""
        from google.genai import types

        if schema is not None:
            resp = await self._client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.0,
                ),
            )
            parsed = resp.parsed
            return parsed if isinstance(parsed, schema) else schema.model_validate_json(resp.text)

        resp = await self._client.aio.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.0),
        )
        return (resp.text or "").strip()
