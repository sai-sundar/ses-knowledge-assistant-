"""Document ingestion pipeline.

Fetch SES public docs (HTML pages + PDFs) -> clean -> chunk -> dedupe ->
embed (local) -> persist to ChromaDB. Idempotent: re-running rebuilds the
collection from scratch so the vector store is reproducible.
"""

from __future__ import annotations

import hashlib
import io
import json
import time
from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from backend import config, vectorstore

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36 "
    "SES-Knowledge-Assistant-Demo/0.1"
)
REQUEST_TIMEOUT = 30


@dataclass
class Chunk:
    text: str
    metadata: dict


# RecursiveCharacterTextSplitter works in characters; ~4 chars/token is the
# standard heuristic, so 512 tokens ≈ 2048 chars, 50 tokens overlap ≈ 200 chars.
_CHARS_PER_TOKEN = 4


def _splitter() -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE * _CHARS_PER_TOKEN,
        chunk_overlap=config.CHUNK_OVERLAP * _CHARS_PER_TOKEN,
        separators=["\n\n", "\n", ". ", " ", ""],
    )


def _fetch(url: str) -> requests.Response:
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    return resp


def _clean_html(html: str) -> str:
    """Strip nav/footer/script/style, return main readable text."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "form", "svg"]):
        tag.decompose()
    main = soup.find("main") or soup.find("article") or soup.body or soup
    text = main.get_text(separator="\n")
    # Collapse runs of blank lines / whitespace.
    lines = [ln.strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _extract_html_chunks(source: dict, html: str) -> list[Chunk]:
    text = _clean_html(html)
    chunks = []
    for i, piece in enumerate(_splitter().split_text(text)):
        chunks.append(
            Chunk(
                text=piece,
                metadata={
                    "source_url": source["url"],
                    "document_title": source["title"],
                    "doc_type": source["type"],
                    "chunk_index": i,
                    "page_number": -1,
                },
            )
        )
    return chunks


def _extract_pdf_chunks(source: dict, content: bytes) -> list[Chunk]:
    reader = PdfReader(io.BytesIO(content))
    splitter = _splitter()
    chunks = []
    chunk_index = 0
    for page_number, page in enumerate(reader.pages, start=1):
        page_text = (page.extract_text() or "").strip()
        if not page_text:
            continue
        for piece in splitter.split_text(page_text):
            chunks.append(
                Chunk(
                    text=piece,
                    metadata={
                        "source_url": source["url"],
                        "document_title": source["title"],
                        "doc_type": source["type"],
                        "chunk_index": chunk_index,
                        "page_number": page_number,
                    },
                )
            )
            chunk_index += 1
    return chunks


def fetch_source(source: dict) -> list[Chunk]:
    """Fetch + parse a single source into chunks. Raises on network/parse error."""
    resp = _fetch(source["url"])
    if source["type"] == "pdf":
        return _extract_pdf_chunks(source, resp.content)
    return _extract_html_chunks(source, resp.text)


def _content_hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def load_sources() -> list[dict]:
    with open(config.SOURCES_PATH, encoding="utf-8") as f:
        return json.load(f)


def ingest(rebuild: bool = True) -> dict:
    """Run the full pipeline. Returns a summary dict.

    rebuild=True drops and recreates the collection for a clean, reproducible
    store (idempotent). Per-source failures are collected, not fatal — a single
    SES page being down shouldn't sink the whole demo corpus.
    """
    sources = load_sources()
    client = vectorstore.get_client()

    if rebuild:
        try:
            client.delete_collection(config.CHROMA_COLLECTION)
        except Exception:
            pass  # collection didn't exist yet

    collection = vectorstore.get_collection(create=True)

    all_ids: list[str] = []
    all_docs: list[str] = []
    all_meta: list[dict] = []
    seen_hashes: set[str] = set()

    summary: dict = {"sources": [], "errors": [], "total_chunks": 0}
    started = time.time()

    for source in sources:
        title = source["title"]
        try:
            chunks = fetch_source(source)
        except Exception as exc:  # noqa: BLE001 — report, don't crash
            print(f"  ✗ {title}: {exc}")
            summary["errors"].append({"title": title, "url": source["url"], "error": str(exc)})
            continue

        kept = 0
        for chunk in chunks:
            h = _content_hash(chunk.text)
            if h in seen_hashes or len(chunk.text.strip()) < 40:
                continue  # dedupe + drop trivially short fragments
            seen_hashes.add(h)
            all_ids.append(h)
            all_docs.append(chunk.text)
            all_meta.append(chunk.metadata)
            kept += 1

        print(f"  ✓ {title}: {kept} chunks")
        summary["sources"].append({"title": title, "chunks": kept})

    if all_docs:
        # Batch to keep embedding memory bounded.
        batch = 128
        for i in range(0, len(all_docs), batch):
            collection.add(
                ids=all_ids[i : i + batch],
                documents=all_docs[i : i + batch],
                metadatas=all_meta[i : i + batch],
            )

    summary["total_chunks"] = len(all_docs)
    summary["elapsed_s"] = round(time.time() - started, 1)
    summary["doc_count"] = collection.count()
    return summary


if __name__ == "__main__":
    print("Ingesting SES documentation...")
    result = ingest()
    print(
        f"\nDone in {result['elapsed_s']}s — "
        f"{result['total_chunks']} chunks across {len(result['sources'])} sources "
        f"({len(result['errors'])} errors). Collection now holds {result['doc_count']} docs."
    )
