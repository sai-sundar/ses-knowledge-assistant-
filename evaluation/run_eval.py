"""Run DeepEval RAG metrics over the golden set, judged by Gemini.

    uv run python evaluation/run_eval.py

Metrics (all LLM-judged by Gemini, 0..1, higher is better):
  • Faithfulness        — every claim grounded in retrieved context (anti-hallucination)
  • Answer Relevancy    — the answer actually addresses the question
  • Contextual Relevancy— retrieval surfaced the right chunks

The out-of-corpus case is checked separately: it must produce the honest refusal
(found_context == False), which is a hard pass/fail, not a graded metric.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from deepeval.metrics import (  # noqa: E402
    AnswerRelevancyMetric,
    ContextualRelevancyMetric,
    FaithfulnessMetric,
)
from deepeval.test_case import LLMTestCase  # noqa: E402

from backend import llm  # noqa: E402
from backend.prompts import NO_CONTEXT_ANSWER  # noqa: E402
from evaluation.gemini_judge import GeminiJudge  # noqa: E402
from evaluation.golden_set import GOLDEN_SET  # noqa: E402

THRESHOLD = 0.7
RESULTS_DIR = Path(__file__).resolve().parent / "results"


def run() -> int:
    judge = GeminiJudge()
    metrics = [
        FaithfulnessMetric(threshold=THRESHOLD, model=judge, include_reason=True),
        AnswerRelevancyMetric(threshold=THRESHOLD, model=judge, include_reason=True),
        ContextualRelevancyMetric(threshold=THRESHOLD, model=judge, include_reason=True),
    ]

    rows: list[dict] = []
    refusal_pass = True

    for case in GOLDEN_SET:
        print(f"\n▶ {case.question}")
        result = llm.answer_query(case.question)
        answer = result["answer"]
        ctx = result.get("retrieval_context", [])

        # Out-of-corpus case: hard check on the honest refusal, no graded metrics.
        if not case.should_answer:
            ok = (not result["found_context"]) and answer.strip() == NO_CONTEXT_ANSWER
            refusal_pass = refusal_pass and ok
            verdict = "PASS" if ok else "FAIL"
            print(f"   refusal expected → {verdict} (found_context={result['found_context']})")
            rows.append({"question": case.question, "type": "refusal", "passed": ok})
            continue

        if not ctx:
            print("   ⚠ no retrieval context — scoring as 0")
            rows.append({"question": case.question, "type": "graded", "error": "no_context"})
            continue

        test_case = LLMTestCase(
            input=case.question,
            actual_output=answer,
            expected_output=case.reference_answer,
            retrieval_context=ctx,
        )

        scores: dict = {}
        for metric in metrics:
            metric.measure(test_case)
            scores[metric.__class__.__name__] = {
                "score": round(metric.score, 3),
                "reason": metric.reason,
            }
            print(f"   {metric.__class__.__name__:24s} {metric.score:.3f}")
        rows.append({"question": case.question, "type": "graded", "scores": scores})

    # Aggregate
    graded = [r for r in rows if r.get("type") == "graded" and "scores" in r]
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for metric_name in ("FaithfulnessMetric", "AnswerRelevancyMetric", "ContextualRelevancyMetric"):
        vals = [r["scores"][metric_name]["score"] for r in graded if metric_name in r["scores"]]
        if vals:
            print(f"  {metric_name:24s} mean {sum(vals) / len(vals):.3f}  (n={len(vals)})")
    print(f"  Refusal (anti-hallucination) {'PASS' if refusal_pass else 'FAIL'}")

    RESULTS_DIR.mkdir(exist_ok=True)
    out = RESULTS_DIR / f"eval-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps({"threshold": THRESHOLD, "results": rows}, indent=2))
    print(f"\nSaved → {out.relative_to(Path.cwd()) if out.is_relative_to(Path.cwd()) else out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(run())
