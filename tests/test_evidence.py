"""The labels in improvement/evidence.yaml are only worth something if a check acts on them."""

import datetime
from pathlib import Path

import pytest
import yaml

QUESTIONS = yaml.safe_load((Path(__file__).parents[1] / "improvement" / "evidence.yaml").read_text(encoding="utf-8"))
TEXTS = {"question", "answer", "wrong_if", "gaps", "sooner_if"}


@pytest.mark.parametrize("name", QUESTIONS)
def test_each_question_says_what_would_prove_its_answer_wrong(name):
    entry = QUESTIONS[name]
    assert set(entry) == TEXTS | {"known", "look_again"}
    assert all(isinstance(entry[key], str) and entry[key].strip() for key in TEXTS)
    assert isinstance(entry["look_again"], datetime.date)


@pytest.mark.parametrize("name", QUESTIONS)
def test_each_claim_has_a_source_that_was_opened_and_a_limit(name):
    assert QUESTIONS[name]["known"]
    for claim in QUESTIONS[name]["known"]:
        assert set(claim) == {"says", "kind", "source", "limit", "checked"}
        assert claim["kind"] in {"MEASURED", "REPORTED"}
        assert claim["source"].startswith("https://") and claim["says"].strip() and claim["limit"].strip()
        assert claim["checked"] < QUESTIONS[name]["look_again"]
