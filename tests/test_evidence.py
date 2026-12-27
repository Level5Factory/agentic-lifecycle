"""The form of the files in improvement/. Whether a source says what a claim says, only a reader can tell."""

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


def test_each_pass_says_what_came_out():
    days = [entry["day"] for entry in PASSES]
    assert days == sorted(days) and all(type(day) is datetime.date for day in days)
    for entry in PASSES:
        assert set(entry) == {"day", "question", "result"}
        assert all(isinstance(entry[key], str) and entry[key].strip() for key in ("question", "result"))


def test_each_bet_says_what_to_count_and_when_to_look():  # bets.py checks more
    tomllib = pytest.importorskip("tomllib")  # Python 3.11
    bets = tomllib.loads((ROOT / "improvement" / "bets.toml").read_text(encoding="utf-8"))["bet"]
    for bet in bets:
        assert {"what", "because", "count", "before", "expect"} <= {key for key, value in bet.items() if isinstance(value, str)}
        assert all(str(value).strip() for value in bet.values())
        assert type(bet["since"]) is type(bet["look"]) is datetime.date and bet["since"] < bet["look"]
