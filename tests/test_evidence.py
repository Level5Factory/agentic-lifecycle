"""The form of improvement/evidence.yaml and passes.yaml. Whether a source says what a claim says, only a reader can tell."""

import datetime
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_lifecycle as v  # noqa: E402

QUESTIONS = v.load(ROOT / "improvement" / "evidence.yaml")
PASSES = v.load(ROOT / "improvement" / "passes.yaml")
TEXTS = {"question", "answer", "wrong_if", "gaps", "sooner_if"}
assert QUESTIONS and PASSES


@pytest.mark.parametrize("name", QUESTIONS)
def test_each_question_says_what_would_prove_its_answer_wrong(name):
    entry = QUESTIONS[name]
    assert set(entry) == TEXTS | {"known", "look_again"}
    assert all(isinstance(entry[key], str) and entry[key].strip() for key in TEXTS)
    assert isinstance(entry["look_again"], datetime.date)


@pytest.mark.parametrize("name", QUESTIONS)
def test_each_claim_names_its_source_its_limit_and_a_day(name):
    assert QUESTIONS[name]["known"]
    for claim in QUESTIONS[name]["known"]:
        assert set(claim) == {"says", "kind", "source", "limit", "checked"}
        assert claim["kind"] in {"MEASURED", "REPORTED"}
        assert claim["source"].startswith("https://") and claim["says"].strip() and claim["limit"].strip()
        assert claim["checked"] < QUESTIONS[name]["look_again"]


def test_each_pass_says_what_it_changed_and_when_to_look_again():
    days = [entry["day"] for entry in PASSES]
    assert days == sorted(days)
    for entry in PASSES:
        assert {"day", "question", "change"} <= set(entry)
        change = entry["change"]
        assert change == "nothing" or (set(change) == {"what", "measure", "then", "expected", "look_again"} and change["look_again"] > entry["day"])
