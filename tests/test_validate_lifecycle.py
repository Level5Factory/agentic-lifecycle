"""Each test breaks one thing in the real lifecycle.yaml and expects the validator to name it."""

import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_lifecycle as v  # noqa: E402

LIFECYCLE = v.load(ROOT / "lifecycle.yaml")


@pytest.fixture
def doc():
    return copy.deepcopy(LIFECYCLE)


@pytest.fixture
def record():
    filled = v.load(ROOT / "templates" / "lifecycle-adoption.yaml")
    filled["lifecycle"]["ref"] = "0123abc"
    filled["project"] = {"name": "Example", "human_operator": "A. Person"}
    filled["model_map"] = {tier: "some-model" for tier in filled["model_map"]}
    return filled


def step(doc, step_id):
    return v.all_steps(doc)[step_id]


def test_lifecycle_has_no_problems(doc):
    assert v.check_lifecycle(doc) == []


def lead_decides_own_gate(doc):
    step(doc, "2.4.1")["gate_decided_by"] = ["Verifier"]


def unknown_transition(doc):
    step(doc, "2.4.1")["transitions"][0]["to"] = "2.9.9"


def dead_end(doc):
    step(doc, "4.2")["transitions"] = [{"when": "gate_passed", "to": "0.1"}]


def no_exit_without_operations(doc):
    step(doc, "2.4.2")["transitions"] = [{"when": "gate_passed", "to": "3.1.1"}]


def range_as_estimate(doc):
    step(doc, "2.3.1")["estimates"]["comprehension"] = "M-H"


def input_from_nowhere(doc):
    step(doc, "2.3.1")["inputs"].append("wish_list.yaml")


def output_nobody_reads(doc):
    step(doc, "2.2.1")["optional_inputs"].remove("maintenance_tickets.yaml")


def approval_already_given(doc):
    doc["artifact_templates"]["raw_corpus_index"]["sources"][0]["compliance_verified"] = True


def verifier_writes_source(doc):
    permissions = doc["artifact_templates"]["autonomy_matrix"]["role_permissions"]
    permissions["Verifier"]["write_paths"].append("src/")


def overspent_budget(doc):
    permissions = doc["artifact_templates"]["autonomy_matrix"]["role_permissions"]
    permissions["Builder"]["budget_share"] = 0.5


def step_without_escalation(doc):
    ladder = doc["escalation_and_retry_policy"]["failure_taxonomy"]["Class_B_Gate_Failure"]["recovery_ladder"]
    del ladder["tier_3_exhausted"]["routing"]["3.1.1"]


def stale_step_in_prompt(doc):
    doc["system_prompts"]["Builder"]["template"] += "Then go to 2.7.1."


@pytest.mark.parametrize(
    "break_it, expected",
    [
        (lead_decides_own_gate, "2.4.1: lead Verifier decides its own gate"),
        (unknown_transition, "2.4.1: transition to unknown step 2.9.9"),
        (dead_end, "can never lead to END"),
        (no_exit_without_operations, "profile development: step 2.4.2 can never lead to END"),
        (range_as_estimate, "2.3.1: comprehension estimate 'M-H' is not a tier"),
        (input_from_nowhere, "input wish_list.yaml is neither produced"),
        (output_nobody_reads, "output maintenance_tickets.yaml is never used"),
        (approval_already_given, "raw_corpus_index.sources.compliance_verified starts as true"),
        (verifier_writes_source, "src/ should be writable by ['Builder'], not ['Builder', 'Verifier']"),
        (overspent_budget, "more than 1"),
        (step_without_escalation, "Class B routing has no route for step 3.1.1"),
        (stale_step_in_prompt, "mentions step 2.7.1, which does not exist"),
    ],
)
def test_validator_finds(doc, break_it, expected):
    break_it(doc)
    problems = v.check_lifecycle(doc)
    assert any(expected in problem for problem in problems), problems


def test_filled_adoption_record_passes(doc, record):
    assert list(v.check_adoption(doc, record)) == []


def test_unfilled_adoption_record_fails(doc):
    blank = v.load(ROOT / "templates" / "lifecycle-adoption.yaml")
    assert list(v.check_adoption(doc, blank))


def test_adoption_record_cannot_change_a_core_rule(doc, record):
    record["tailoring"] = [{"target": "CR-03", "change": "Skip V&V", "reason": "In a hurry"}]
    assert any("CR-03" in problem for problem in v.check_adoption(doc, record))


def test_adoption_record_must_match_the_version(doc, record):
    record["lifecycle"]["version"] = "1.0.0"
    assert any("version 1.0.0" in problem for problem in v.check_adoption(doc, record))


def test_two_owners_cannot_share_a_directory(doc, record):
    record["layout_overrides"] = {"tests/acceptance/": "tests/", "tests/unit/": "tests/"}
    assert any("tests/" in problem for problem in v.check_adoption(doc, record))
