# SES Operations Knowledge Assistant

> A proof-of-concept **RAG assistant** that answers operational questions about SES from its
> own technical documentation — with source citations on every answer and an honest *"I don't
> know"* when the documents don't cover the question.
>
> Built as a working demo for the **Senior AI Engineer** role on SES's AI Hub.

---

## The idea in one paragraph

SES has four decades of operational knowledge — satellite specifications, service guides, SLA
frameworks, coverage details, whitepapers — spread across hundreds of PDFs and web pages.
Engineers, customer-support agents, and commercial teams lose hours hunting through them for
answers that already exist somewhere. This demo shows the AI Hub's core deliverable in miniature:
ingest a document corpus, let anyone ask questions in plain language, and return **precise,
grounded, citable answers** — never a confident guess. It's deliberately built on SES's *public*
documentation so it can be shared openly, but the exact same pipeline points at internal ops
manuals, control runbooks, or SLA contracts with no architectural change.

## What it demonstrates

- **AI document processing & RAG** — the AI Hub's bread-and-butter pattern, end to end.
- **Grounding & anti-hallucination** — every answer cites its sources; when retrieval finds
  nothing relevant, the model is *never even called* and the assistant says so. This is a
  structural guarantee, not a polite request in a prompt.
- **Honest engineering trade-offs** — local-first embeddings for cost/data-residency, a
  provider-agnostic LLM layer (cloud or fully offline), and a real evaluation harness instead
  of "trust me, it works."
- **Ship-fast judgement** — a clean, reproducible build that runs from clone in five steps.

---

## What it looks like

A clean dark chat UI. You pick one of five realistic SES ops questions (or type your own); the
assistant returns a structured answer in ~1–2 seconds with **source citation cards** below it —
each showing the document, an excerpt, and a relevance score. Ask something outside the corpus and
it refuses honestly instead of inventing an answer.

```
┌─────────────────────────────────────────────────────────────┐
│  SES Ops Assistant            ● Knowledge base loaded · 432   │
├─────────────────────────────────────────────────────────────┤
│                         What is O3b mPOWER and how does it    │
│                         differ from traditional GEO sats?  ◀  │
│                                                               │
│  ▶ O3b mPOWER is SES's next-generation Medium Earth Orbit     │
│    (MEO) system… predictable low latency, fiber-like…         │
│    answered in 1532 ms                                        │
│    ┌──────────────────────┐ ┌──────────────────────┐         │
│    │ SES Annual Report '23│ │ O3b mPOWER Overview   │         │
│    │ 67% match  ▰▰▰▰▱▱     │ │ 57% match  ▰▰▰▱▱▱     │         │
│    └──────────────────────┘ └──────────────────────┘         │
└─────────────────────────────────────────────────────────────┘
```

The five demo questions, and what each one shows:

| # | Question | Demonstrates |
|---|----------|--------------|
| 1 | What is O3b mPOWER and how does it differ from traditional GEO satellites? | Core product knowledge, single-source grounding |
| 2 | What maritime connectivity solutions does SES offer? | Vertical-market retrieval (FlexMaritime) |
| 3 | How does SES manage satellite operations across its global ground station network? | Multi-source synthesis |
| 4 | What services does SES provide to government customers? | Vertical-market breadth |
| 5 | What are SES's capabilities for media and broadcast distribution? | Broadcasting / Astra coverage |

Then ask *"What is SES's internal headcount by department?"* → the honest refusal. **That answer
matters as much as the right ones** — it's the difference between a tool people trust and one they
double-check.

---

## How it works

```
[Public SES docs: HTML pages + PDFs]
        │
        ▼
[Python ingestion pipeline]              backend/ingest.py
  fetch → strip nav/footer → chunk (512 tok / 50 overlap) → dedupe (content hash)
        │
        ▼
[Embeddings — LOCAL, free, offline]      sentence-transformers/all-MiniLM-L6-v2
        │
        ▼
[Vector store]                           ChromaDB (persistent, on-disk)
  collection "ses_ops_docs" · metadata: source_url, title, doc_type, chunk_index, page
        │
        ▼
[Retrieval]                              backend/retrieval.py
  top-k=5, cosine similarity, relevance threshold 0.3
        │
        ▼ (no chunk above threshold → skip the LLM entirely → honest refusal)
        │
        ▼
[LLM answer generation]                  backend/llm.py
  Gemini 2.5 Flash   (primary — fast, cheap, for the live demo)
  Gemma via Ollama   (offline fallback — set LLM_PROVIDER=ollama, no API key)
  grounded-only system prompt; answer + citations
        │
        ▼
[React + Vite + TS frontend]             frontend/
  chat UI · source citation cards · "I don't know" state · one-click demo questions
```

### Key engineering decisions (and why)

| Decision | Why |
|----------|-----|
| **Local embeddings** (sentence-transformers) | Zero API cost and zero data egress — document text never leaves the machine. For *internal* SES docs that's a hard requirement, not a nicety. |
| **Gemini 2.5 Flash for generation** | Fast and cheap with a generous free tier; keeps live-demo latency ~1–2s. |
| **Provider-agnostic LLM layer** | One env var (`LLM_PROVIDER`) swaps Gemini for a fully-offline local Gemma via Ollama — same code path, no lock-in. Swapping to Claude or an internal model is a one-line change. |
| **Hard retrieval threshold** | No relevant context → the LLM is never invoked → hallucination is structurally impossible, not just discouraged. |
| **DeepEval harness** | Quantifies faithfulness and hallucination with numbers, not vibes (see below). |
| **`uv` + pinned Python 3.12** | Reproducible environment independent of the host's Python. |

---

## Run it locally (5 steps, clone → running)

> Prerequisites: [`uv`](https://docs.astral.sh/uv/), Node 18+, and `pnpm`. `uv` manages Python 3.12
> for you, so your system Python version doesn't matter.

```bash
# 1. Install Python deps (uv fetches Python 3.12 automatically)
uv sync --extra eval

# 2. Configure environment
cp .env.example .env
#    add a free Gemini key (https://aistudio.google.com/apikey)
#    — OR set LLM_PROVIDER=ollama for the fully-offline path (needs `ollama serve`)

# 3. Ingest the SES documentation into ChromaDB
uv run python scripts/run_ingest.py

# 4. Start the backend  (terminal 1)
uv run uvicorn backend.main:app --reload --port 8000

# 5. Start the frontend (terminal 2)
cd frontend && pnpm install && pnpm dev
#    open the URL it prints (http://localhost:5173)
```

| Task | Command |
|------|---------|
| Ingestion (idempotent rebuild) | `uv run python scripts/run_ingest.py` |
| Backend API | `uv run uvicorn backend.main:app --reload --port 8000` |
| Frontend | `cd frontend && pnpm dev` |
| Health check | `curl localhost:8000/api/health` |
| Quick chat test | `curl -s localhost:8000/api/chat -H 'content-type: application/json' -d '{"message":"What is O3b mPOWER?"}'` |
| Evaluation | `uv run python evaluation/run_eval.py` |

### API

| Endpoint | Purpose |
|----------|---------|
| `POST /api/chat` | Grounded answer + source citations for a question |
| `GET /api/health` | Vector-store status (document count, active provider) |
| `GET /api/demo-questions` | The five pre-loaded demo questions |

---

## Measuring quality (not just claiming it)

Most RAG demos *assert* they don't hallucinate. This one **measures** it. The
[`evaluation/`](evaluation/) harness uses **DeepEval** with a **Gemini judge** (not the default
OpenAI one) over a golden set built from the demo questions:

- **Faithfulness** — is every claim grounded in the retrieved context? *(the anti-hallucination metric)*
- **Answer Relevancy** — does the answer actually address the question?
- **Contextual Relevancy** — did retrieval surface the right chunks?
- **Refusal check** — the out-of-corpus question must trigger the honest *"I don't know"* (hard pass/fail).

```bash
uv run python evaluation/run_eval.py
```

This is how I'd gate a RAG system in production — the same suite wired into CI as a quality check
on every change.

---

## Project layout

```
backend/      FastAPI app, ingestion, retrieval, provider-agnostic LLM layer
  data/       sources.json (the corpus) + the persisted ChromaDB store
evaluation/   DeepEval harness, Gemini judge, golden set
frontend/     React + Vite + TypeScript + Tailwind chat UI
scripts/      run_ingest.py — one-shot, reproducible ingestion
```

## Intentionally out of scope (and why)

- **Auth / user management** — a demo; it adds friction without showing AI capability.
- **Server-side conversation persistence** — multi-turn lives in the client; no DB needed.
- **Internal/proprietary SES documents** — the corpus is strictly *public* docs so the demo is shareable.
- **Analytics / logging / admin ingestion UI** — out of scope for a focused proof-of-concept.

## From prototype to production

The natural next steps, roughly a four-week build from here:
- Point ingestion at **internal** SES documentation — ops runbooks, satellite specs, SLA commitments.
- Integrate with the existing service desk (e.g. OTRS) for customer-support triage.
- Add a thumbs up/down feedback loop that tunes retrieval ranking over time.
- Wire the DeepEval suite into CI as a quality gate.

---

*A proof-of-concept for the SES Senior AI Engineer role — built by Sai Sundar Kandarpa.*
