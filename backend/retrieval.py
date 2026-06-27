"""RAG retrieval layer — query ChromaDB, return top-k chunks with metadata.

Converts cosine distance to a 0..1 similarity score and applies the relevance
threshold so the LLM layer can cleanly fall back to "I don't know".
"""

from __future__ import annotations

from dataclasses import dataclass

from backend import config, vectorstore


@dataclass
class RetrievedChunk:
    text: str
    title: str
    url: str
    doc_type: str
    page_number: int
    relevance_score: float  # 0..1, higher is better


def retrieve(query: str, top_k: int | None = None) -> list[RetrievedChunk]:
    """Return the most relevant chunks above the similarity threshold."""
    top_k = top_k or config.TOP_K_RESULTS
    collection = vectorstore.get_collection(create=True)

    if collection.count() == 0:
        return []

    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )

    docs = results["documents"][0]
    metas = results["metadatas"][0]
    dists = results["distances"][0]

    chunks: list[RetrievedChunk] = []
    for text, meta, dist in zip(docs, metas, dists, strict=False):
        # cosine distance in [0, 2]; similarity = 1 - distance.
        similarity = 1.0 - float(dist)
        if similarity < config.SIMILARITY_THRESHOLD:
            continue
        chunks.append(
            RetrievedChunk(
                text=text,
                title=meta.get("document_title", "Unknown"),
                url=meta.get("source_url", ""),
                doc_type=meta.get("doc_type", ""),
                page_number=int(meta.get("page_number", -1)),
                relevance_score=round(similarity, 3),
            )
        )
    return chunks
