"""One-shot ingestion runner.

    uv run python scripts/run_ingest.py

Reproducible: rebuilds the ChromaDB collection from backend/data/sources.json.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running as a plain script (not just `python -m`).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.ingest import ingest  # noqa: E402


def main() -> int:
    print("=" * 60)
    print("SES Operations Knowledge Assistant — ingestion")
    print("=" * 60)
    result = ingest(rebuild=True)

    print("\nPer-source:")
    for s in result["sources"]:
        print(f"  • {s['title']}: {s['chunks']} chunks")

    if result["errors"]:
        print("\nErrors (sources skipped):")
        for e in result["errors"]:
            print(f"  ✗ {e['title']} — {e['error']}")

    print(
        f"\n✓ Done in {result['elapsed_s']}s — {result['total_chunks']} chunks, "
        f"collection holds {result['doc_count']} docs."
    )
    # Non-zero exit only if literally nothing ingested.
    return 0 if result["total_chunks"] > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
