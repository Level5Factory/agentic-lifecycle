"""Whether templates/models.toml still says what lifecycle.yaml does. A program reads it to choose models."""

from pathlib import Path

import pytest
import yaml

tomllib = pytest.importorskip("tomllib")

ROOT = Path(__file__).resolve().parents[1]
LIFECYCLE = yaml.safe_load((ROOT / "lifecycle.yaml").read_text(encoding="utf-8"))
RECORD = yaml.safe_load((ROOT / "templates/lifecycle-adoption.yaml").read_text(encoding="utf-8"))
MODELS = tomllib.loads((ROOT / "templates/models.toml").read_text(encoding="utf-8"))
CLASSES = LIFECYCLE["escalation_and_retry_policy"]["failure_taxonomy"]
AGENTS = sorted(set(LIFECYCLE["roles"]) - set(MODELS["without_model"]))


def links(value):
    """Each place in another file that a setting takes something from."""
    if isinstance(value, dict):
        yield from [value["from"]] if "from" in value else []
        for one in value.values():
            yield from links(one)


@pytest.mark.parametrize("place", sorted(set(links(MODELS)) - {"planning/dev_backlog.yaml#tickets"}))
def test_what_it_takes_from_another_file_is_there(place):
    path, _, keys = place.partition("#")
    found = {"governance/lifecycle.yaml": LIFECYCLE, "governance/lifecycle-adoption.yaml": RECORD}[path]
    for key in keys.split("."):
        found = found[key]


def test_it_knows_every_failure_and_what_that_changes():
    rungs = {f"{name}.{rung}": rule for name, one in CLASSES.items() for rung, rule in one.get("recovery_ladder", {}).items()}
    assert sorted(MODELS["after"]) == sorted([*CLASSES, *rungs])
    assert [name for name, one in MODELS["after"].items() if one.get("raise")] == [name for name, rule in rungs.items() if rule.get("promote_failed_dimension_by") == 1]
    decides = {name: one["escalate_to"] for name, one in CLASSES.items() if "escalate_to" in one}
    assert {name: one["decide"] for name, one in MODELS["after"].items() if "decide" in one} == decides


def test_it_knows_who_decides_who_reviews_and_what_tickets_raise():
    assert MODELS["steps"]["keys"] == {"levels": "estimates", "decide": "gate_decided_by"}
    assert MODELS["steps"]["2.3.2"]["roles"]["also"] in LIFECYCLE["system_prompts"]
    raised = {key: MODELS["issues_at"][key]["from"].rsplit(".", 1)[1] for key in ("raise", "raise_by_both")}
    assert raised == {"raise": "by_comprehension", "raise_by_both": "by_either_level"}


def test_it_takes_the_parts_the_levels_and_the_least_level_of_a_decider_from_the_rubric():
    assert MODELS["parts"] == list(LIFECYCLE["routing_rubric"]["dimensions"])
    assert MODELS["levels"] == {"from": "governance/lifecycle.yaml#routing_rubric.tiers"}
    assert MODELS["decide_at_least"] == {"from": "governance/lifecycle.yaml#routing_rubric.model_selection.deciders_at_least"}
    assert MODELS["steps"]["leak_check"] == {"levels": {"from": "governance/lifecycle.yaml#routing_rubric.model_selection.leak_check"}}
    assert MODELS["notes"]["every"] == ["routing_rubric", "escalation_and_retry_policy"]


def test_it_knows_the_steps_of_the_ticket_itself_and_who_can_lead_them():
    steps = {step["id"]: step for phase in LIFECYCLE["lifecycle"] for part in [phase, *phase.get("sub_phases", [])] for step in part.get("steps", [])}
    assert MODELS["issues_at"]["replace"] == [name for name, step in steps.items() if step["estimates"].get("dynamic_per_ticket")]
    assert MODELS["steps"]["2.3.1"]["roles"]["lead"] == MODELS["steps"]["2.3.3"]["roles"]["lead"] == AGENTS
    assert {MODELS["issues"]["keys"]["id"], MODELS["issues"]["keys"]["levels"]} <= set(LIFECYCLE["artifact_templates"]["dev_backlog"]["tickets"][0])
