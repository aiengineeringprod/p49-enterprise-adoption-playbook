"""Regression lock: the shipped illustrative samples must keep producing the same results.

If a rule changes on purpose, bump SCORING_VERSION and update these expected values in the same commit.
"""

import json

from app.config import FIXTURES_DIR
from app.evaluate import evaluate

EXPECTED = {
    "ILLUSTRATIVE early-stage pilot": {
        "overall_score": 18.7, "band": "Initial", "readiness": "blocked",
        "gate_failures": ["gov-1", "gov-2", "sec-1", "dat-1", "ppl-2"], "gaps": 17,
        "domains": [("governance", 15.0), ("security", 27.5), ("data", 15.0), ("operations", 21.4),
                    ("people", 10.0)],
    },
    "ILLUSTRATIVE mid-maturity review": {
        "overall_score": 56.1, "band": "Developing", "readiness": "conditional", "gate_failures": [], "gaps": 12,
        "domains": [("governance", 60.0), ("security", 65.0), ("data", 45.0), ("operations", 60.7),
                    ("people", 45.0)],
    },
}


def test_shipped_samples_match_locked_results():
    samples = json.loads((FIXTURES_DIR / "sample_assessments.json").read_text(encoding="utf-8"))
    assert {s["name"] for s in samples} == set(EXPECTED)
    for sample in samples:
        expected = EXPECTED[sample["name"]]
        result = evaluate(sample["answers"])
        card = result["scorecard"]
        assert card["overall_score"] == expected["overall_score"]
        assert card["band"] == expected["band"]
        assert card["readiness"] == expected["readiness"]
        assert card["gate_failures"] == expected["gate_failures"]
        assert len(result["gaps"]) == expected["gaps"]
        assert [(d["key"], d["score"]) for d in card["domains"]] == expected["domains"]
