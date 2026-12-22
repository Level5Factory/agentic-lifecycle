"""What route.py answers on a real lifecycle.yaml, and the agent files that it writes.

LIFECYCLE names the lifecycle.yaml to test with, from 4.0.0 on. Without it, one beside this file is used.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

HERE = Path(__file__).resolve().parent
SOURCE = Path(os.environ.get("LIFECYCLE", HERE / "lifecycle.yaml"))
sys.path.insert(0, str(HERE))

import route

LIFECYCLE = yaml.safe_load(SOURCE.read_text(encoding="utf-8"))
MODELS = {
    "L": {"model": "small", "effort": "low"},
    "M": {"model": "large", "effort": "medium"},
    "H": {"model": "large", "effort": "high"},
    "MAX": {"model": "large", "effort": "xhigh"},
}
B = "Class_B_Gate_Failure"


def answer(stage, role, tasks=None, situation="", failed="", models=None, decides=False):
    """The levels that it names, such as "H" for one conversation and "H, M" for two. `tasks` is such as "H,M L,L"."""
    pairs = [pair.split(",") for pair in (tasks or "").split()]
    found, _ = route.conversations(LIFECYCLE, MODELS if models is None else models, stage, role, pairs, situation, failed, decides)
    assert [one["for"] for one in found] in (["comprehension and action"], ["comprehension", "action"], ["action"])
    return ", ".join(one["level"] for one in found)


@pytest.mark.parametrize(("stage", "role", "tasks", "expected"), [
    ("2.3.4", "Builder", None, "L"),  # as the step is estimated
    ("2.1.1", "Planner", None, "M"),
    ("1.2.2", "Researcher", None, "MAX"),
    ("2.3.3", "Governance", None, "M"),  # takes part without deciding
    ("2.1.1", "Governance", None, "H"),  # decides a gate at a step of level M
    ("3.1.2", "Governance", None, "H"),
    ("2.3.2", "Verifier", None, "H"),
    ("2.3.2", "Independent_Review", None, "H"),  # another name for the Verifier there
    ("2.2.1", "Planner", "H,L", "H"),  # working out a harder issue
    ("2.2.1", "Planner", "L,MAX", "M"),  # what is hard to do later is not hard to work out
    ("2.2.1", "Planner", "L,L H,L M,M", "H"),  # the hardest of several issues counts
    ("2.3.2", "Verifier", "MAX,L", "MAX"),
    ("2.3.2", "Verifier", "L,MAX", "MAX"),  # what was hard to build is hard to judge
    ("2.4.1", "Verifier", "L,L L,MAX", "MAX"),
    ("2.1.1", "Planner", "MAX,L", "M"),  # finds out what the issues are
    ("1.2.1", "Researcher", "MAX,L", "MAX"),
    ("2.3.4", "Builder", "MAX,MAX", "L"),  # a step that has nothing to do with how hard the ticket is
    ("2.2.2", "Planner", "MAX,MAX", "M"),
    ("2.3.1", "Builder", "H,M", "H, M"),  # a plan, and then a new conversation
    ("2.3.1", "Builder", "MAX,L", "MAX, L"),
    ("2.3.1", "Builder", "L,M M,L", "M"),  # two tickets in one conversation: the highest of each part
    ("2.3.1", "Builder", "M,M", "M"),
    ("2.3.1", "Builder", "L,H", "H"),
    ("2.3.1", "Governance", "H,M", "H, M"),  # for its own files
])
def test_levels(stage, role, tasks, expected):
    assert answer(stage, role, tasks) == expected


@pytest.mark.parametrize(("stage", "role", "tasks", "situation", "failed", "expected"), [
    ("2.3.1", "Builder", "H,M", B, "", "H, M"),
    ("2.3.1", "Builder", "H,M", f"{B}.attempt_1", "", "H, M"),
    ("2.3.1", "Builder", "H,M", f"{B}.attempt_1", "action", "M"),  # the plan stands
    ("2.3.1", "Builder", "H,M", f"{B}.attempt_1", "comprehension", "H, M"),
    ("2.3.1", "Builder", "H,M", f"{B}.attempt_2", "action", "H"),
    ("2.3.1", "Builder", "H,M", f"{B}.attempt_2", "comprehension", "MAX, M"),
    ("2.3.1", "Builder", "MAX,L", f"{B}.attempt_2", "action", "M"),
    ("2.3.1", "Builder", "L,H", f"{B}.attempt_2", "comprehension", "MAX"),  # one conversation does both, so it is raised
    ("2.3.1", "Builder", "L,L", f"{B}.attempt_2", "", "M"),
    ("2.3.1", "Governance", "L,L", f"{B}.attempt_1", "", "L"),  # its own files again
    ("2.3.1", "Governance", "H,M", f"{B}.attempt_2", "action", "H"),
    ("2.3.2", "Verifier", None, f"{B}.attempt_2", "", "MAX"),
    ("2.4.2", "Builder", None, f"{B}.attempt_1", "", "L"),  # someone who helps
    ("2.4.2", "Builder", None, f"{B}.attempt_2", "", "M"),
    ("2.1.1", "Governance", None, f"{B}.attempt_2", "", "H"),  # what it checks failed, not its own work
    ("2.3.1", "Planner", "L,L", f"{B}.tier_3_exhausted", "", "H"),
    ("2.3.1", "Builder", "MAX,L", f"{B}.tier_3_exhausted", "", "MAX"),
    ("2.3.4", "Planner", None, f"{B}.tier_3_exhausted", "", "H"),
    ("2.3.1", "Builder", "M,L", "Class_E_Broken_Main", "", "M, L"),  # goes on with its own ticket
    ("2.1.1", "Researcher", None, "Class_C_Budget_Overrun", "", "H"),  # takes no part, so it is there for the failure
    ("2.3.5", "Governance", None, "Class_D_Guardrail_Breach", "", "H"),
])
def test_levels_after_a_failure(stage, role, tasks, situation, failed, expected):
    assert answer(stage, role, tasks, situation, failed) == expected


def test_whoever_decides_gets_at_least_h():
    assert answer("2.3.3", "Governance", decides=True) == "H"  # merges without a merge bot
    assert answer("2.3.3", "Builder", None, "Class_E_Broken_Main", decides=True) == "H"
    assert answer("2.3.1", "Planner", "L,L", "Class_C_Budget_Overrun", decides=True) == "H"
    assert answer("2.2.1", "Planner", "MAX,L", decides=True) == "MAX"
    assert answer("2.3.4", "Verifier", decides=True) == "H"


@pytest.mark.parametrize(("args", "reason"), [
    (("2.3", "Builder"), "2.3 is not a step"),
    (("2.3.1", "Architect"), "not a role"),
    (("2.1.1", "Researcher"), "takes no part"),
    (("2.4.1", "Independent_Review"), "not a role"),
    (("2.3.1", "Builder", "H,M", f"{B}.attempt_2"), "Say with --failed"),
    (("2.3.1", "Builder", "H"), "needs two levels"),
    (("2.3.1", "Builder", "H,M,L"), "needs two levels"),
    (("2.3.1", "Builder", "H,HIGH"), "needs two levels"),
    (("2.3.1", "Builder", "h,m"), "needs two levels"),
    (("2.3.4", "Builder", None, "", "", {**MODELS, "XH": {"model": "x"}}), "XH, which is not one of L, M, H, MAX and not above one"),
    (("2.3.4", "Builder", None, "", "", {"MAX": {"model": "x", "effort": ""}}), "not a word or a number"),
    (("2.3.4", "Builder", None, "", "", {"MAX": {"model": "x", "effort": True}}), "not a word or a number"),  # YAML makes this of `on`
    (("2.3.4", "Builder", None, "", "", {"MAX": {"model": ["a", "b"]}}), "no model for level MAX"),
    (("2.3.4", "Builder", None, "", "", {"MAX": {"model": " "}}), "no model for level MAX"),
    (("2.3.4", "Builder", None, "", "", {**MODELS, "XH": {"model": "x", "above": "MAX"}}), "a level above MAX"),
    (("2.3.4", "Builder", None, "", "", {**MODELS, "XA": {"model": "x", "above": "H"}, "XB": {"model": "y", "above": "H"}}), "two above the same one"),
    (("2.3.4", "Builder", None, "", "", {**MODELS, "h": {"model": "x", "above": "H"}}), "differ only in capitals"),
    (("2.1.1", "Researcher", None, "hotfix"), "takes no part"),  # a situation that it does not know changes nothing
    (("2.3.4", "Builder", "rubbish"), "needs two levels"),
    (("2.3.4", "Builder", None, "", "", {"L": {"model": ""}, "MAX": {"model": "x"}}), "no model for level L"),
])
def test_no_answer(args, reason):
    with pytest.raises(route.NoAnswer, match=re.escape(reason)):
        answer(*args)


@pytest.mark.parametrize(("args", "instead"), [
    (("2.3.1", "Human_Operator"), "needs no model"),
    (("2.3.1", "automated_check"), "needs no model"),
    (("2.3.1", "Builder", "MAX,L", f"{B}.attempt_2", "comprehension"), "go to tier_3_exhausted"),
    (("2.3.1", "Builder", "MAX,MAX", f"{B}.attempt_2"), "go to tier_3_exhausted"),
])
def test_nothing_to_start(args, instead):
    with pytest.raises(route.NothingToStart, match=re.escape(instead)):
        answer(*args)


@pytest.mark.parametrize("situation", ["Class_Z", f"{B}.attempt_9", ".", f"{B}.", "hotfix", "Class_E_Broken_Main.attempt_2"])
def test_a_situation_that_it_does_not_know_is_passed_over(situation):
    found, why = route.conversations(LIFECYCLE, MODELS, "2.3.1", "Builder", [["H", "M"]], situation)
    assert [one["level"] for one in found] == ["H", "M"]
    assert f"{situation} is not a situation of the lifecycle, so it was passed over" in why


def test_it_says_why():
    def why(*args, **more):
        return route.conversations(LIFECYCLE, MODELS, *args, **more)[1]

    hard = [["H", "M"]]
    assert why("2.3.4", "Builder") == "2.3.4 is estimated at L to work out and L to do"
    assert "Governance decides something here, which takes at least H" in why("2.1.1", "Governance")
    assert "no issue or ticket was named, and a harder one can raise this" in why("2.2.1", "Planner")
    assert "what it works on takes H" in why("2.2.1", "Planner", hard)
    assert "the levels of issues and tickets do not count here" in why("2.3.4", "Builder", hard)
    assert why("2.3.1", "Builder", hard) == "these are the levels of the ticket; a plan first, and then a new conversation that carries it out"
    assert "the plan stands; attempt_2 raises action" in why("2.3.1", "Builder", hard, f"{B}.attempt_2", "action")
    assert "attempt_2 raises comprehension and action" in why("2.3.1", "Builder", [["L", "H"]], f"{B}.attempt_2", "action")


ONE = {"MAX": {"model": "only"}}
TWO = {"M": {"model": "small"}, "MAX": {"model": "large"}}
FIVE = {**MODELS, "XH": {"model": "proofs", "above": "H", "use_for": "Proofs"}}


def test_any_number_of_models():
    def models(tasks, models, **more):
        found, _ = route.conversations(LIFECYCLE, models, "2.3.1", "Builder", [tasks.split(",")], **more)
        return [one["model"] for one in found]

    assert answer("2.3.4", "Builder", models=ONE) == "L"
    assert models("H,M", ONE) == ["only"]  # two would be the same one
    assert models("H,L", TWO) == ["large", "small"]  # L is left out, so M does it
    assert models("M,L", TWO) == ["small"]
    assert models("M,L", TWO, situation=f"{B}.attempt_2") == ["large"]  # and so nobody has to say what failed
    assert answer("2.3.1", "Builder", "H,H", f"{B}.attempt_2", models=FIVE) == "XH"
    assert answer("2.3.1", "Builder", "XH,L", models=FIVE) == "XH, L"
    assert answer("2.3.1", "Builder", "XH,M", models=FIVE) == "XH, M"
    assert answer("2.3.2", "Verifier", "XH,M", models=FIVE) == "XH"
    for level in ("H", "MAX"):  # nothing in the record is stronger
        with pytest.raises(route.NothingToStart, match="go to tier_3_exhausted"):
            answer("2.3.1", "Builder", f"{level},{level}", f"{B}.attempt_2", models=TWO)


def test_the_order_of_the_levels_does_not_depend_on_the_file():
    assert route.all_levels(LIFECYCLE, FIVE) == route.all_levels(LIFECYCLE, dict(sorted(FIVE.items()))) == ["L", "M", "H", "XH", "MAX"]


def test_everyone_in_every_step_gets_an_answer_and_deciders_a_high_one():
    steps = [step for phase in LIFECYCLE["lifecycle"] for part in [phase, *phase.get("sub_phases", [])] for step in part.get("steps", [])]
    assert len(steps) > 25
    for step in steps:
        for names in [*step["roles"].values(), step["gate_decided_by"]]:
            for name in [names] if isinstance(names, str) else names:
                if name not in route.NOT_AGENTS:
                    assert answer(step["id"], name) in ("H", "MAX") or name not in step["gate_decided_by"]


def write(path, content):
    path.write_text(yaml.safe_dump(content), encoding="utf-8")


@pytest.fixture
def project(tmp_path):
    (tmp_path / "governance").mkdir()
    (tmp_path / "planning").mkdir()
    shutil.copy(SOURCE, tmp_path / "governance/lifecycle.yaml")
    write(tmp_path / "governance/lifecycle-adoption.yaml", {"model_map": MODELS})
    write(tmp_path / "planning/dev_backlog.yaml", {"tickets": ["?", {"ticket_id": "TKT-001", "estimates": {"comprehension": "H", "action": "L"}}, {"ticket_id": "TKT-002"}]})
    return tmp_path


def run(project, *args):
    done = subprocess.run([sys.executable, str(HERE / "route.py"), *args], cwd=project, capture_output=True, text=True, check=False)
    assert "Traceback" not in done.stderr, done.stderr
    return done.returncode, done.stdout, done.stderr


STEP = ("--stage", "2.3.1", "--role", "Builder")


def test_the_command(project):
    code, output, _ = run(project, *STEP, "--task", "TKT-001", "--json")
    assert code == 0
    assert json.loads(output) == {
        "conversations": [
            {"for": "comprehension", "level": "H", "model": "large", "effort": "high", "agent": "level-h"},
            {"for": "action", "level": "L", "model": "small", "effort": "low", "agent": "level-l"},
        ],
        "why": "these are the levels of the ticket; a plan first, and then a new conversation that carries it out",
    }
    code, output, _ = run(project, *STEP, "--levels", "H,L")
    assert code == 0
    assert output.splitlines()[:2] == ["comprehension: large, effort high (level H, agent level-h)", "action: small, effort low (level L, agent level-l)"]
    code, output, _ = run(project, *STEP, "--levels", "MAX,MAX", "--situation", f"{B}.attempt_2", "--json")
    assert code == 0 and json.loads(output)["conversations"] == [] and "tier_3_exhausted" in json.loads(output)["why"]
    code, output, _ = run(project, "--stage", "2.4.1", "--role", "Verifier", "--task", "TKT-001", "--levels", "L,MAX")
    assert code == 0 and "(level MAX, agent level-max)" in output  # the highest of both
    code, output, _ = run(project, "--stage", "2.3.3", "--role", "Governance", "--decides")
    assert code == 0 and "(level H, agent level-h)" in output
    for wrong, reason in (("TKT-002", "needs two levels"), ("TKT-999", "has no ticket TKT-999"), ("", "has no ticket")):
        code, output, error = run(project, *STEP, "--task", wrong)
        assert (code, output) == (2, "") and reason in error
    assert run(project, *STEP, "--levels", "")[0] == 2
    assert run(project, "--stage", "2.3.4", "--role", "Builder", "--task", "TKT-999")[0] == 0  # its levels do not count there


def test_the_record_is_heard(project):
    (project / "planning").rename(project / "plans")
    tailoring = [
        {"target": "2.3.1", "change": "always MAX", "reason": "x"},
        {"target": "2.3", "change": "whole part"},
        {"target": "escalation_and_retry_policy.max_retries", "change": "one retry"},
        {"target": "routing_rubric.model_selection", "change": "rubric"},
        {"target": "2.3.1.estimates", "change": "part of it → MAX"},
        {"target": "2.3.4", "change": "other"},
        {"target": "2.3.10", "change": "other"},
        {"target": "2", "change": "whole phase"},
    ]
    write(project / "governance/lifecycle-adoption.yaml", {"model_map": {"MAX": {"model": "only"}}, "layout_overrides": {"planning/": "plans/"}, "tailoring": tailoring})
    code, output, _ = run(project, *STEP, "--task", "TKT-001")
    assert code == 0
    assert output.startswith("comprehension and action: only (level H, agent level-max)\n")
    for heard in ("always MAX", "whole part", "whole phase", "part of it", "one retry", "rubric"):
        assert heard in output
    assert "other" not in output
    assert "always MAX" in run(project, *STEP, "--task", "TKT-001", "--situation", f"{B}.attempt_2")[1]  # also if nothing is to be started


@pytest.mark.parametrize("content", [None, "", "- a list", "model_map: [", "model_map: {MAX: {effort: low}}", "model_map: {MAX: small}", "model_map: {H: null}", "model_map: x"])
def test_a_bad_record_gets_a_reason(project, content):
    record = project / "governance/lifecycle-adoption.yaml"
    record.unlink()
    if content is not None:
        record.write_text(content, encoding="utf-8")
    code, output, error = run(project, "--stage", "2.3.4", "--role", "Builder")
    assert (code, output) == (2, "")
    assert "lifecycle-adoption.yaml" in error


@pytest.mark.parametrize(("file", "content"), [
    ("governance/lifecycle-adoption.yaml", {"model_map": MODELS, "layout_overrides": ["a"]}),
    ("governance/lifecycle-adoption.yaml", {"model_map": MODELS, "layout_overrides": {"planning/": None}}),
    ("governance/lifecycle-adoption.yaml", {"model_map": MODELS, "tailoring": {"target": "2.3.1", "change": "a dash is missing"}}),
    ("governance/lifecycle-adoption.yaml", {"model_map": MODELS, "tailoring": ["2.3.1: always MAX"]}),
    ("planning/dev_backlog.yaml", {"tickets": 5}),
    ("planning/dev_backlog.yaml", {"tickets": [{"ticket_id": "TKT-001", "estimates": "H"}]}),
    ("planning/dev_backlog.yaml", {"tickets": [{"ticket_id": "TKT-001", "estimates": {"comprehension": ["H"], "action": "H"}}]}),
    ("governance/lifecycle.yaml", {"version": "3.0.0", "routing_rubric": {"tiers": {}}}),
])
def test_a_file_of_another_shape_gets_a_reason(project, file, content):
    write(project / file, content)
    code, output, error = run(project, *STEP, "--task", "TKT-001")
    assert (code, output) == (2, "") and error


def test_folders_can_be_elsewhere(project):
    (project / "docs").mkdir()
    (project / "governance").rename(project / "docs/rules")
    (project / "planning").rename(project / "docs/plans")
    write(project / "docs/rules/lifecycle-adoption.yaml", {"model_map": MODELS, "layout_overrides": {"governance/": "docs/rules/", "planning/": "docs/plans/"}})
    code, output, error = run(project, *STEP, "--task", "TKT-001", "--governance", "docs/rules")
    assert code == 0 and "(level H, agent level-h)" in output, error


def test_a_console_that_cannot_show_everything(project):
    write(project / "governance/lifecycle-adoption.yaml", {"model_map": MODELS, "tailoring": [{"target": "2.3.1", "change": "→ MAX"}]})
    done = subprocess.run([sys.executable, str(HERE / "route.py"), *STEP], cwd=project, capture_output=True, check=False, env={**os.environ, "PYTHONIOENCODING": "cp1252"})
    assert done.returncode == 0 and b"MAX" in done.stdout


def test_an_effort_can_be_a_number(project):
    write(project / "governance/lifecycle-adoption.yaml", {"model_map": {"MAX": {"model": "x", "effort": 0}}})
    assert ", effort 0 (level L" in run(project, "--stage", "2.3.4", "--role", "Builder")[1]
    assert run(project, "--claude-code", "agents")[0] == 0
    assert "effort: 0\n" in (project / "agents/level-max.md").read_text(encoding="utf-8")


def test_agent_files(project):
    agents, folder = ("--claude-code", ".claude/agents"), project / ".claude/agents"
    assert run(project, *agents, "--check")[0] == 1
    assert not folder.exists()
    assert run(project, *agents)[0] == 0
    assert run(project, *agents, "--check")[:2] == (0, "")
    assert sorted(path.stem for path in folder.iterdir()) == ["level-h", "level-l", "level-m", "level-max"]
    for name, chosen in MODELS.items():
        header = yaml.safe_load((folder / f"level-{name.lower()}.md").read_text(encoding="utf-8").split("---\n")[1])
        assert {**chosen, "name": f"level-{name.lower()}"}.items() <= header.items()
        assert f"at level {name}." in header["description"]

    write(project / "governance/lifecycle-adoption.yaml", {"model_map": {**MODELS, "L": {"model": "tiny"}}})
    code, output, _ = run(project, *agents, "--check")
    assert (code, output.replace("\\", "/")) == (1, ".claude/agents/level-l.md: out of date\n")
    assert run(project, *agents)[0] == 0
    changed = (folder / "level-l.md").read_text(encoding="utf-8")
    assert 'model: "tiny"\n---' in changed and "effort" not in changed

    write(project / "governance/lifecycle-adoption.yaml", {"model_map": {name: MODELS[name] for name in ("M", "H", "MAX")}})
    code, output, _ = run(project, *agents, "--check")
    assert code == 1 and "level-l.md: its level has no model any more" in output
    (folder / "level-l.md").write_text("mine\n", encoding="utf-8")  # what somebody else wrote is none of its business
    assert run(project, *agents, "--check")[:2] == (0, "")


def test_a_file_that_somebody_else_wrote_stays(project):
    mine = project / ".claude/agents/level-l.md"
    mine.parent.mkdir(parents=True)
    mine.write_text("mine\n", encoding="utf-8")
    code, _, error = run(project, "--claude-code", ".claude/agents")
    assert code == 2 and "somebody else wrote" in error
    assert mine.read_text(encoding="utf-8") == "mine\n" and len(list(mine.parent.iterdir())) == 1
    mine.rename(mine.with_name("level-notes.md")).write_bytes(b"caf\xe9")  # not UTF-8, and none of its business
    assert run(project, "--claude-code", ".claude/agents")[0] == 0
    code, _, error = run(project, "--claude-code", "governance/lifecycle.yaml/agents")
    assert code == 2 and "lifecycle.yaml" in error and "older than" not in error
