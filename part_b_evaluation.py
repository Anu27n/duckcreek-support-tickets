"""Aggregate documented human rubric judgments; no model/API is invoked.

This script calculates scores from annotations. It does not automatically
decide whether arbitrary text is semantically correct.
"""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def score_reviews(reviews):
    scored = []
    seen = set()
    for review in reviews:
        ticket_id = review["ticket_id"]
        if ticket_id in seen:
            raise ValueError(f"Duplicate review for {ticket_id}")
        seen.add(ticket_id)
        coverage = review["coverage"]
        if set(coverage) != {"product", "problem", "detail"}:
            raise ValueError("Coverage must contain product, problem, and detail")
        credits = [coverage[key]["credit"] for key in ("product", "problem", "detail")]
        credits += [review["faithfulness"]["credit"], review["clarity"]["credit"]]
        if any(type(value) not in (int, float) or value not in (0, 0.5, 1) for value in credits):
            raise ValueError("Each criterion must be scored 0, 0.5, or 1")
        scored.append({
            **review,
            "coverage_score_out_of_3": sum(credits[:3]),
            "score_out_of_5": sum(credits),
        })
    return {
        "method": "human semantic rubric with deterministic score aggregation",
        "maximum_score": 5,
        "reviews": scored,
        "mean_score_out_of_5": (
            round(sum(item["score_out_of_5"] for item in scored) / len(scored), 4)
            if scored else None
        ),
    }


def main():
    reviews = json.loads((ROOT / "data" / "summary_reviews.json").read_text(encoding="utf-8"))
    print(json.dumps(score_reviews(reviews), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
