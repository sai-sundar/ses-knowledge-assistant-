"""ChromaDB client + collection wiring.

Centralised so ingestion and retrieval share the exact same embedding function
and collection settings. Embeddings are computed locally with
sentence-transformers (no API key, works offline).
"""

from __future__ import annotations

import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.utils import embedding_functions

from backend import config

# Cosine distance matches normalised sentence-transformer embeddings and lets us
# convert distance -> similarity cleanly (similarity = 1 - distance).
_COLLECTION_METADATA = {"hnsw:space": "cosine"}

_embedding_fn = None


def get_embedding_function():
    """Lazily build the local sentence-transformers embedding function."""
    global _embedding_fn
    if _embedding_fn is None:
        _embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=config.EMBEDDING_MODEL
        )
    return _embedding_fn


def get_client() -> chromadb.ClientAPI:
    """Persistent on-disk Chroma client."""
    return chromadb.PersistentClient(path=config.CHROMA_PERSIST_PATH)


def get_collection(create: bool = True) -> Collection:
    """Return the SES ops docs collection, creating it if needed."""
    client = get_client()
    if create:
        return client.get_or_create_collection(
            name=config.CHROMA_COLLECTION,
            embedding_function=get_embedding_function(),
            metadata=_COLLECTION_METADATA,
        )
    return client.get_collection(
        name=config.CHROMA_COLLECTION,
        embedding_function=get_embedding_function(),
    )
