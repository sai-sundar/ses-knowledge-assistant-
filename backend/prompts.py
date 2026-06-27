"""System + RAG prompt templates for the answer-generation layer."""

from __future__ import annotations

from backend.retrieval import RetrievedChunk

NO_CONTEXT_ANSWER = (
    "I don't have enough information in the loaded SES documentation to answer this "
    "accurately. This might be covered in internal SES documents not included in this "
    "demo corpus."
)

SYSTEM_PROMPT = """You are the SES Operations Knowledge Assistant — an internal AI tool that \
helps SES engineers, customer support agents, and commercial teams find information from SES's \
technical documentation.

RULES:
1. Answer ONLY from the provided context chunks. Never invent facts about satellite \
specifications, SLA commitments, coverage, or pricing.
2. If the context does not contain sufficient information to answer, say clearly: \
"I don't have enough information in the loaded documentation to answer this accurately."
3. Always cite which document(s) your answer draws from.
4. Be concise and precise. This is a technical tool, not a marketing assistant.
5. If the question is about SES products or operations and the answer isn't in context, \
acknowledge the gap and suggest the user contact the relevant SES team.

Structure your response as:
- Answer (2-4 sentences)
- Key details (bullet points if applicable)
- Sources used
"""


def format_context(chunks: list[RetrievedChunk]) -> str:
    """Render retrieved chunks into a numbered, citable context block."""
    blocks = []
    for i, c in enumerate(chunks, start=1):
        loc = f", p.{c.page_number}" if c.page_number > 0 else ""
        blocks.append(
            f"[{i}] {c.title}{loc} (relevance {c.relevance_score})\n{c.text}"
        )
    return "\n\n".join(blocks)


def build_user_prompt(
    chunks: list[RetrievedChunk],
    conversation_history: list[dict],
    user_message: str,
) -> str:
    """Assemble the RAG user prompt from context, history, and the question."""
    history_text = (
        "\n".join(f"{m['role']}: {m['content']}" for m in conversation_history)
        if conversation_history
        else "(none)"
    )
    return f"""CONTEXT:
{format_context(chunks)}

CONVERSATION SO FAR:
{history_text}

USER QUESTION:
{user_message}

Provide a clear, accurate answer with source citations, grounded only in the CONTEXT above."""
