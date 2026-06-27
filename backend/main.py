"""FastAPI app — the demo's HTTP surface.

Endpoints:
  POST /api/chat            grounded RAG answer + source citations
  GET  /api/health          vector store status (doc count)
  GET  /api/demo-questions  the 5 pre-loaded demo questions
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend import config, llm, vectorstore

app = FastAPI(title="SES Operations Knowledge Assistant", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DEMO_QUESTIONS = [
    "What is O3b mPOWER and how does it differ from traditional GEO satellites?",
    "What maritime connectivity solutions does SES offer?",
    "How does SES manage satellite operations across its global ground station network?",
    "What services does SES provide to government customers?",
    "What are SES's capabilities for media and broadcast distribution?",
]


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    conversation_history: list[Message] = Field(default_factory=list)


class Source(BaseModel):
    title: str
    url: str
    excerpt: str
    relevance_score: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]
    found_context: bool
    query_time_ms: int


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    history = [m.model_dump() for m in req.conversation_history]
    try:
        result = llm.answer_query(req.message, history)
    except Exception as exc:  # noqa: BLE001 — surface a clean error, never a stack trace
        return ChatResponse(
            answer=(
                "Sorry — the assistant hit an error generating an answer. "
                f"({type(exc).__name__}). Please check the backend logs and try again."
            ),
            sources=[],
            found_context=False,
            query_time_ms=0,
        )
    return ChatResponse(**result)


@app.get("/api/health")
def health() -> dict:
    try:
        collection = vectorstore.get_collection(create=True)
        count = collection.count()
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "detail": str(exc), "doc_count": 0}
    return {
        "status": "ok" if count > 0 else "empty",
        "doc_count": count,
        "collection": config.CHROMA_COLLECTION,
        "llm_provider": config.LLM_PROVIDER,
        "embedding_model": config.EMBEDDING_MODEL,
    }


@app.get("/api/demo-questions")
def demo_questions() -> dict:
    return {"questions": DEMO_QUESTIONS}
