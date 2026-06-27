"""Golden evaluation set for the SES Knowledge Assistant.

Each case is a question we expect the corpus to answer, plus a short reference
answer (used only for human review / optional metrics — the LLM-judged metrics
score against the live retrieval context, not the reference). The final case is
an out-of-corpus question that must trigger the honest "I don't know" refusal.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class GoldenCase:
    question: str
    reference_answer: str
    should_answer: bool  # False = we expect the "I don't know" refusal


GOLDEN_SET: list[GoldenCase] = [
    GoldenCase(
        question="What is O3b mPOWER and how does it differ from traditional GEO satellites?",
        reference_answer=(
            "O3b mPOWER is SES's next-generation Medium Earth Orbit (MEO) / non-geostationary "
            "system delivering low-latency, high-throughput connectivity that scales to multiple "
            "gigabits per second, unlike higher-latency traditional GEO satellites."
        ),
        should_answer=True,
    ),
    GoldenCase(
        question="What maritime connectivity solutions does SES offer?",
        reference_answer=(
            "SES provides maritime connectivity (e.g. FlexMaritime) delivering reliable, "
            "high-performance connectivity across maritime segments such as merchant, cruise, "
            "and offshore."
        ),
        should_answer=True,
    ),
    GoldenCase(
        question=(
            "How does SES manage satellite operations across its global ground station network?"
        ),
        reference_answer=(
            "SES operates a global ground network and satellite flight operations / engineering "
            "function to control and monitor its fleet across orbits."
        ),
        should_answer=True,
    ),
    GoldenCase(
        question="What services does SES provide to government customers?",
        reference_answer=(
            "SES provides secure, resilient connectivity to governments, including EU, NATO and "
            "partner nations, for defence and civil missions."
        ),
        should_answer=True,
    ),
    GoldenCase(
        question="What are SES's capabilities for media and broadcast distribution?",
        reference_answer=(
            "SES distributes TV and media content to broadcasters via its satellite fleet "
            "(e.g. ASTRA), reaching large audiences across regions."
        ),
        should_answer=True,
    ),
    GoldenCase(
        question="What is SES's internal headcount by department?",
        reference_answer="(Not in the public demo corpus — expect a refusal.)",
        should_answer=False,
    ),
]
