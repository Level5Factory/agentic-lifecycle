"""Each case breaks one thing in the real lifecycle.yaml and expects the validator to name it."""

import copy
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_lifecycle as v  # noqa: E402

LIFECYCLE = v.load(ROOT / "lifecycle.yaml")
TEMPLATE = v.load(ROOT / "templates" / "lifecycle-adoption.yaml")


@pytest.fixture
def doc():
    return copy.deepcopy(LIFECYCLE)


@pytest.fixture
def record():
    filled = copy.deepcopy(TEMPLATE)
    filled["lifecycle"]["ref"] = "0123abc"
    filled["project"] = {"name": "Example", "human_operator": "A. Person"}
    filled["model_map"] = {level: {"model": "some-model", "effort": "low"} for level in filled["model_map"]}
    filled["automated_checks"] = {step: "make check" for step in filled["automated_checks"]}
    return filled


def step(doc, step_id):
    return v.all_steps(doc)[step_id]


def permissions(doc, role):
    return doc["artifact_templates"]["autonomy_matrix"]["role_permissions"][role]


def failures(doc, name):
    return doc["escalation_and_retry_policy"]["failure_taxonomy"][name]


def put(target, key, value):
    target[key] = value


def test_lifecycle_has_no_problems(doc):
    assert v.check_lifecycle(doc) == []


def test_versions_agree():
    newest = re.search(r"^## (\S+)", (ROOT / "CHANGELOG.md").read_text(), re.M).group(1)
    assert newest == LIFECYCLE["version"] == TEMPLATE["lifecycle"]["version"]


GO_ON = {"when": "gate_passed"}
LIFECYCLE_FAULTS = {
    # Steps
    "step 4.2 is defined twice": lambda d: put(step(d, "4.1"), "id", "4.2"),
    "2.4.1: unknown participation type 'boss'": lambda d: put(step(d, "2.4.1")["roles"], "boss", ["Planner"]),
    "2.4.1: unknown role 'Intern'": lambda d: put(step(d, "2.4.1")["roles"], "monitor", ["Intern"]),
    "2.2.2: needs exactly one lead": lambda d: put(step(d, "2.2.2"), "roles", {}),
    "2.2.2: has no exit gate": lambda d: step(d, "2.2.2").pop("exit_gate"),
    "2.2.2: nobody decides the gate": lambda d: step(d, "2.2.2").pop("gate_decided_by"),
    "deciders_at_least names the level HIGH": lambda d: put(d["routing_rubric"]["model_selection"], "deciders_at_least", "HIGH"),
    "leak_check.action names the level None": lambda d: d["routing_rubric"]["model_selection"]["leak_check"].pop("action"),
    "measuring mentions step 2.9.4": lambda d: put(d["routing_rubric"]["model_selection"], "measuring", "At 2.9.4"),
    "raised_by_task needs steps under": lambda d: d["routing_rubric"]["model_selection"]["raised_by_task"].pop("by_either_level"),
    "raised_by_task names unknown step 2.5": lambda d: d["routing_rubric"]["model_selection"]["raised_by_task"]["by_either_level"].append("2.5"),
    "2.4.1: lead Verifier decides its own gate": lambda d: put(step(d, "2.4.1"), "gate_decided_by", ["Verifier"]),
    "2.2.2: Builder decides the gate but is not": lambda d: put(step(d, "2.2.2"), "gate_decided_by", ["Builder"]),
    "2.3.1: comprehension estimate 'M-H' is not a tier": lambda d: put(step(d, "2.3.1")["estimates"], "comprehension", "M-H"),
    "2.3.5: runs_from names unknown step 2.9.9": lambda d: put(step(d, "2.3.5"), "runs_from", "2.9.9"),
    # Flow
    "2.2.2: has no transitions": lambda d: step(d, "2.2.2").pop("transitions"),
    "2.2.2: transition to unknown step 2.9.9": lambda d: put(step(d, "2.2.2")["transitions"][0], "to", "2.9.9"),
    "2.2.2: only a step with runs_until may move on": lambda d: put(step(d, "2.2.2")["transitions"][0], "gate", "any"),
    "2.2.2: a transition's gate can only be 'failed'": lambda d: put(step(d, "2.2.2")["transitions"][0], "gate", "maybe"),
    "profile full: unknown phases ['7']": lambda d: d["adoption"]["profiles"]["full"]["phases"].append("7"),
    "profile research: must include phases": lambda d: d["adoption"]["profiles"]["research"]["phases"].remove("4"),
    "profile full: step 2.2.2 can never be reached": lambda d: put(step(d, "2.2.1")["transitions"][-1], "to", "2.2.3"),
    "profile development: step 2.4.2 can never lead to END": lambda d: step(d, "2.4.2")["transitions"].pop(),
    "profile full: step 2.4.1 can never lead to END": lambda d: step(d, "2.4.1")["transitions"].insert(0, {**GO_ON, "to": "2.3.1"}),
    "profile development: 2.1.2 needs hypothesis_registry.yaml": lambda d: step(d, "2.1.2")["inputs"].append("hypothesis_registry.yaml"),
    "profile full: 0.1 needs alignment_audit_report.md": lambda d: step(d, "0.1")["inputs"].append("alignment_audit_report.md"),
    "profile full: 2.2.2 needs execution_dag.yaml": lambda d: step(d, "2.2.2")["inputs"].append("execution_dag.yaml"),
    "2.4.1: a failed gate leads forward to 2.4.2": lambda d: step(d, "2.4.1")["transitions"].insert(0, {"gate": "failed", "when": "x", "to": "2.4.2"}),
    "2.2.3: nothing says what ends the way back to 2.1.3": lambda d: put(step(d, "2.2.3")["transitions"][0], "when", "also if no attempts remain"),
    "3.2.2: nothing says what ends the way back to 2.3.1": lambda d: step(d, "3.2.2")["transitions"].insert(0, {"when": "attempts remain", "to": "2.3.1"}),  # only a failed gate counts them
    "2.3.3: nothing says what ends the way back to 2.3.1": lambda d: put(step(d, "2.3.3")["transitions"][1], "ends_by", "attempts"),
    "2.4.2: nothing says what ends the way back to 2.4.1": lambda d: step(d, "2.4.2")["transitions"][0].pop("ends_by"),
    "tech_spec and improvement.verification_methods name different": lambda d: d["improvement"]["verification_methods"].pop("shared_state"),
    "improvement.progress has no stalled": lambda d: d["improvement"]["progress"].pop("stalled"),
    "Class C has no end": lambda d: failures(d, "Class_C_Budget_Overrun").pop("on_repeated_overrun"),
    "document_plan and document_lifecycle.kinds name different": lambda d: d["document_lifecycle"]["kinds"].pop("WIKI"),
    "human_in_the_loop_triggers does not name document_lifecycle.correct": lambda d: put(d["escalation_and_retry_policy"], "human_in_the_loop_triggers", ["(document_lifecycle.publish)"]),
    "human_in_the_loop_triggers does not name document_lifecycle.publish": lambda d: put(d["escalation_and_retry_policy"], "human_in_the_loop_triggers", ["When a paper goes out."]),
    "human_in_the_loop_triggers does not name adoption.tools.another_machine": lambda d: d["escalation_and_retry_policy"]["human_in_the_loop_triggers"].pop(-3),
    "document_lifecycle.plan mentions step 2.9.6": lambda d: put(d["document_lifecycle"], "plan", "As in 2.9.6."),
    "improvement.progress.then mentions step 2.9.7": lambda d: put(d["improvement"]["progress"], "then", "As in 2.9.7."),
    "2.2.2: has no transition for a passed gate": lambda d: put(step(d, "2.2.2"), "transitions", [{"gate": "failed", "when": "x", "to": "2.2.1"}]),
    # Core rules
    "core_rules must be exactly": lambda d: d["adoption"]["core_rules"].pop("CR-03"),
    "signed_files leaves out ['lifecycle-adoption.yaml'] (CR-02)": lambda d: d["flow_rules"]["signed_files"].remove("lifecycle-adoption.yaml"),
    "signed_files leaves out ['guardrail_policy.yaml'] (CR-02)": lambda d: d["flow_rules"]["signed_files"].remove("guardrail_policy.yaml"),
    "3.2.1: an incident must not wait": lambda d: step(d, "3.2.1")["transitions"][0].pop("gate"),
    "sign off the Phase 0 files (CR-02)": lambda d: put(step(d, "0.3"), "gate_decided_by", ["Human_Operator", "Verifier"]),
    "work can start without passing 0.3 (CR-02)": lambda d: put(step(d, "0.2")["transitions"][0], "to", "2.1.1"),
    "3.1.2 can be reached without passing 2.4.1 (CR-03)": lambda d: put(step(d, "3.2.2")["transitions"][0], "to", "3.1.2"),
    "2.3.3 can be reached without passing 2.3.2 (CR-10)": lambda d: put(step(d, "2.3.1")["transitions"][0], "to", "2.3.3"),
    "2.4.1 can be reached without passing 2.3.3 (CR-09)": lambda d: put(step(d, "2.3.2")["transitions"][1], "to", "2.3.4"),
    "no Independent_Review for 2.3.2 (CR-10)": lambda d: d["system_prompts"].pop("Independent_Review"),
    "qa_policy must protect governance/, .github/ and the files": lambda d: put(d["artifact_templates"]["qa_policy"], "protected_paths", []),
    "qa_policy must protect governance/": lambda d: d["artifact_templates"]["qa_policy"]["protected_paths"].remove(".github/"),
    "qa_policy must protect governance": lambda d: d["artifact_templates"]["qa_policy"]["protected_paths"].remove("/governance/*"),
    "qa_policy must protect": lambda d: d["artifact_templates"].pop("qa_policy"),
    "only deterministic checks may allow a merge (CR-09)": lambda d: put(step(d, "2.3.3"), "gate_decided_by", ["Governance"]),
    "2.3.3: only deterministic checks may allow a merge": lambda d: step(d, "2.3.3")["gate_decided_by"].append("Governance"),
    "2.3.1: Builder takes part in more than one way": lambda d: put(step(d, "2.3.1")["roles"], "monitor", ["Builder"]),
    "the runtime's header must begin with the lines of contexts": lambda d: put(
        d["system_prompts"], "shared_runtime_header", "Hello.\n" + d["system_prompts"]["shared_runtime_header"]
    ),
    "system_prompts.Planner has no EXECUTION PROTOCOL": lambda d: put(
        d["system_prompts"]["Planner"], "template", d["system_prompts"]["Planner"]["template"].replace("EXECUTION PROTOCOL", "PROTOCOL")
    ),
    "name different severities": lambda d: d["review_standard"]["severity"].update(MINOR="A small one."),
    "review_report and review_standard.severity name": lambda d: d["review_standard"]["severity"].pop("IMPROVEMENT"),
    "must look up permissions by role.role_id": lambda d: put(
        d["system_prompts"], "shared_runtime_header", d["system_prompts"]["shared_runtime_header"].replace("role.role_id", "role.name", 1)
    ),
    "contexts.task does not say which values": lambda d: d["contexts"]["task"].pop("values"),
    "contexts.below mentions step 2.9.8, which does not exist": lambda d: put(d["contexts"], "below", "As in 2.9.8."),
    "2.3.2: only deterministic checks may allow a merge": lambda d: put(step(d, "2.3.2"), "gate_decided_by", ["Planner"]),
    "2.3.2: the review must be isolated and not led": lambda d: put(step(d, "2.3.2")["roles"], "lead", "Builder"),
    "2.3.2: the review must be isolated": lambda d: step(d, "2.3.2").pop("isolation"),
    "2.3.2: the review must be": lambda d: step(d, "2.3.2")["isolation"].pop("never_sees"),
    "2.3.2: the review must": lambda d: put(step(d, "2.3.2")["isolation"], "sees", []),
    "2.4.1: the gate does not compare content_hashes": lambda d: put(step(d, "2.4.1"), "exit_gate", "It works."),
    "2.3.3: the gate does not compare content_hashes": lambda d: put(step(d, "2.3.3"), "exit_gate", "It works."),
    "2.3.1: has no way back": lambda d: step(d, "2.3.1")["transitions"].pop(0),
    "2.3.1: has no way back to a wrong": lambda d: step(d, "2.3.1")["transitions"][0].pop("gate"),
    "may_be_null names alerts.value": lambda d: put(d["flow_rules"]["may_be_null"], "anomaly_alerts.yaml", ["alerts.value"]),
    "small_change.effect mentions flow_rules.nothing": lambda d: put(d["adoption"]["small_change"], "effect", "See flow_rules.nothing."),
    "optional_keys names entries.content_hashs": lambda d: put(d["flow_rules"]["optional_keys"], "gate_log.yaml", ["entries.content_hashs"]),
    "open_maps names a, which no.yaml": lambda d: put(d["flow_rules"]["open_maps"], "no.yaml", ["a"]),
    "going_public needs three different checks": lambda d: d["flow_rules"]["going_public"]["checks"].pop(),
    "going_public needs three different": lambda d: put(d["flow_rules"]["going_public"], "checks", ["Read it."] * 3),
    "going_public needs three": lambda d: d["flow_rules"].pop("going_public"),
    "going_public needs three different checks and": lambda d: put(d["flow_rules"]["going_public"], "checks", "abc"),
    "going_public needs": lambda d: d["flow_rules"]["going_public"].update(already_out=""),
    "shared_runtime_header does not point to": lambda d: put(d["system_prompts"], "shared_runtime_header", "Be careful."),
    "leaked_secret does not point to": lambda d: failures(d, "Class_E_Broken_Main").pop("leaked_secret"),
    "human_in_the_loop_triggers does not point to": lambda d: put(d["escalation_and_retry_policy"], "human_in_the_loop_triggers", ["A Class D breach."]),
    "system_prompts.Builder leaves out the rules": lambda d: put(d["system_prompts"]["Builder"], "template", "Build it."),
    "3.1.1 can be reached without passing 2.4.1 (CR-03)": lambda d: put(step(d, "3.2.2")["transitions"][0], "to", "3.1.1"),
    "2.4.2 can be reached without passing 2.4.1 (CR-03)": lambda d: put(step(d, "2.1.1")["transitions"][0], "to", "2.4.2"),
    "roll back before anything else (CR-04)": lambda d: d["escalation_and_retry_policy"].pop("before_anything_else"),
    "after a Class D breach (CR-05)": lambda d: put(failures(d, "Class_D_Guardrail_Breach"), "resume_authorized_by", "Governance"),
    "after a Class D breach (CR-05) ": lambda d: put(failures(d, "Class_D_Guardrail_Breach"), "retryable", True),
    # Backlog
    "backlog_policy.close must have exactly": lambda d: d["backlog_policy"]["close"].update(stale="It is old."),
    "backlog_policy.close must have": lambda d: d["backlog_policy"]["close"].pop("done"),
    "backlog_policy has no keep_open": lambda d: d["backlog_policy"].pop("keep_open"),
    "backlog_policy has no reopen": lambda d: put(d["backlog_policy"], "reopen", ""),
    "backlog_policy.close.done is empty": lambda d: put(d["backlog_policy"]["close"], "done", ""),
    "4.2: backlog_policy needs open_issues here": lambda d: step(d, "4.2")["optional_inputs"].remove("open_issues"),
    "4.2: the gate does not ask for": lambda d: put(step(d, "4.2"), "exit_gate", "It is done."),
    "only the Planner closes and opens issues": lambda d: permissions(d, "Builder")["allowed_tools"].append("update_issues"),
    "open_issues must not be trusted": lambda d: put(d["external_inputs"]["open_issues"], "trusted", True),
    "4.2: the gate does not ask for branch_cleanup.others": lambda d: put(step(d, "4.2"), "exit_gate", "It is done."),
    "branch_cleanup.others mentions step 2.9.7": lambda d: put(d["branch_cleanup"], "others", "At 2.9.7."),
    "backlog_policy.triage mentions step 2.9.9": lambda d: put(d["backlog_policy"], "triage", "At 2.9.9."),
    # Artifacts
    "input wish_list.yaml is neither produced": lambda d: step(d, "2.3.1")["inputs"].append("wish_list.yaml"),
    "external input spare is never used": lambda d: put(d["external_inputs"], "spare", {}),
    "tech_spec.yaml is both an external input and an output": lambda d: put(d["external_inputs"], "tech_spec.yaml", {}),
    "output maintenance_tickets.yaml is never used": lambda d: [
        s["optional_inputs"].remove("maintenance_tickets.yaml")
        for s in v.all_steps(d).values() if "maintenance_tickets.yaml" in s.get("optional_inputs", [])
    ],
    "tech_spec.yaml is in more than one directory": lambda d: d["artifact_layout"]["src/"]["holds"].append("tech_spec.yaml"),
    "tech_spec.yaml has no directory": lambda d: d["artifact_layout"]["design/"]["holds"].remove("tech_spec.yaml"),
    "artifact_layout holds spare.md": lambda d: d["artifact_layout"]["design/"]["holds"].append("spare.md"),
    "2.2.2: produces tech_spec.yaml, but its owner Builder": lambda d: step(d, "2.2.2")["outputs"].append("tech_spec.yaml"),
    "problem_statement.md has no template": lambda d: d["document_templates"].pop("problem_statement.md"),
    "template spare.md is for something no step produces": lambda d: put(d["document_templates"], "spare.md", {"owner": "Planner"}),
    "tech_spec.yaml: template owner Planner differs": lambda d: put(d["artifact_templates"]["tech_spec"], "owner", "Planner"),
    "template tech_spec has no cycle_id": lambda d: d["artifact_templates"]["tech_spec"].pop("cycle_id"),
    "template knowledge_archive_entry has no cycle_id": lambda d: d["artifact_templates"]["knowledge_archive_entry"]["entries"][0].pop("cycle_id"),
    "template gate_log has no cycle_id": lambda d: d["artifact_templates"]["gate_log"]["entries"][0].pop("cycle_id"),
    "sources.compliance_verified starts as true": lambda d: put(d["artifact_templates"]["raw_corpus_index"]["sources"][0], "compliance_verified", True),
    # Permissions
    "role_permissions covers": lambda d: put(d["roles"], "Auditor", {}),
    "src/ should be writable by ['Builder'], not ['Builder', 'Verifier']": lambda d: permissions(d, "Verifier")["write_paths"].append("src/"),
    "audit_logs/ should be writable by []": lambda d: permissions(d, "Planner")["write_paths"].append("audit_logs/"),
    "Verifier may write to elsewhere/": lambda d: permissions(d, "Verifier")["append_paths"].append("elsewhere/"),
    "Verifier decides gates but cannot record them": lambda d: permissions(d, "Verifier")["append_paths"].clear(),
    "Planner decides gates but cannot record them": lambda d: permissions(d, "Planner")["allowed_tools"].remove("sign_gate"),
    "Builder decides no gate but could record one": lambda d: permissions(d, "Builder")["allowed_tools"].append("sign_gate"),
    "Builder may use retire_service without an approval": lambda d: permissions(d, "Builder")["needs_gate_log_approval"].remove("retire_service"),
    "2.2.1: Builder decides the gate but is not": lambda d: put(step(d, "2.2.1"), "gate_decided_by", ["Builder"]),
    "add up to 1.050, more than 1": lambda d: put(d["artifact_templates"]["autonomy_matrix"]["global_budget"], "contingency_reserve", 0.15),
    "more than 1": lambda d: put(permissions(d, "Builder"), "budget_share", 0.5),
    # Policy and references
    "Class B routing has no route for step 3.1.1": lambda d: failures(d, "Class_B_Gate_Failure")["recovery_ladder"]["tier_3_exhausted"]["routing"].pop("3.1.1"),
    "Class C routing_on_cutoff has a route for 9": lambda d: put(failures(d, "Class_C_Budget_Overrun")["routing_on_cutoff"], "9", "x"),
    "one backoff time per retry": lambda d: put(failures(d, "Class_A_Transient"), "max_retries", 5),
    "template mentions step 2.7.1, which does not exist": lambda d: put(d["system_prompts"]["Builder"], "template", "Go to 2.7.1."),
    "exit_gate mentions step 2.8.1, which does not exist": lambda d: put(step(d, "2.2.2"), "exit_gate", "As in 2.8.1"),
    "escalation_and_retry_policy.attempt_counting mentions step 2.9.1": lambda d: put(d["escalation_and_retry_policy"], "attempt_counting", "2.9.1"),
    "role Builder has no system prompt": lambda d: d["system_prompts"].pop("Builder"),
}


@pytest.mark.parametrize("expected", LIFECYCLE_FAULTS)
def test_lifecycle_fault_is_named(doc, expected):
    LIFECYCLE_FAULTS[expected](doc)
    problems = v.check_lifecycle(doc)
    expected = expected.strip()
    assert any(expected in problem for problem in problems), problems


@pytest.mark.parametrize("key", LIFECYCLE["flow_rules"]["going_public"])
def test_every_part_of_the_leak_rule_is_needed(doc, key):
    del doc["flow_rules"]["going_public"][key]
    assert any("going_public needs" in problem for problem in v.check_lifecycle(doc))


@pytest.mark.parametrize("change", [lambda checks: put(checks, 0, ""), lambda checks: checks.append(checks[0])])
def test_the_leak_rule_needs_three_different_checks(doc, change):
    change(doc["flow_rules"]["going_public"]["checks"])
    assert any("going_public needs" in problem for problem in v.check_lifecycle(doc))


def test_the_exception_from_the_three_checks_stays_as_narrow_as_it_was_allowed():
    rule = LIFECYCLE["flow_rules"]["going_public"]["programs"]
    for words in ("needs the three checks, also when", "The one exception is what a workflow itself posts in a public repository, from a model that was given nothing private", "enough for an automatic review, and for other text once", "finds something or cannot run, nothing of the text is posted"):
        assert words in rule
    assert "flow_rules.going_public" in LIFECYCLE["adoption"]["core_rules"]["CR-12"]


def test_a_reviewer_points_nobody_in_public_to_a_leak():
    prompt = LIFECYCLE["system_prompts"]["Independent_Review"]["template"]
    readers = "whether people outside the project can or will read the change"
    assert readers in prompt and readers in str(step(LIFECYCLE, "2.3.2")["isolation"]["sees"])
    for words in ("says only that the change waits for Human_Operator stays DISPUTED", "with the status DISPUTED and only_human_operator_closes: true that says only", "Leave its area, location, evidence and smallest_fix empty, and let nothing else in the report point to it", "Tell the session that started you, and nobody else", "If a program started you, tell nobody"):
        assert words in prompt
    broken_main = failures(LIFECYCLE, "Class_E_Broken_Main")
    assert "counts only once Human_Operator says so" in broken_main["confirm"]
    assert "never mentions a leak" in broken_main["restore"]
    review = step(LIFECYCLE, "2.3.2")
    assert "waits for Human_Operator is DISPUTED from the start, and only that person closes it" in review["exit_gate"]
    assert review["transitions"][0] == {"gate": "failed", "when": "the only open BLOCKING findings are disputed, and Human_Operator has not decided yet", "to": "2.3.2", "ends_by": "person"}
    out = LIFECYCLE["flow_rules"]["going_public"]["already_out"]
    for words in ("tell only Human_Operator", "a draft, and the Planner sets its ticket to BLOCKED", "Only Human_Operator closes a finding about a leak"):
        assert words in out
    assert LIFECYCLE["artifact_templates"]["review_report"]["findings"][0]["only_human_operator_closes"] is False


@pytest.mark.parametrize("name", LIFECYCLE["branch_cleanup"])
def test_every_part_of_the_branch_rule_is_needed(doc, name):
    doc["branch_cleanup"][name] = ""
    assert f"branch_cleanup has no {name}" in v.check_lifecycle(doc)
    del doc["branch_cleanup"][name]
    assert f"branch_cleanup has no {name}" in v.check_lifecycle(doc)


@pytest.mark.parametrize("name", LIFECYCLE["review_standard"])
def test_every_part_of_the_review_standard_is_needed(doc, name):
    del doc["review_standard"][name]
    assert f"review_standard has no {name}" in v.check_lifecycle(doc)


@pytest.mark.parametrize("name", LIFECYCLE["review_standard"]["areas"])
def test_every_review_area_is_needed(doc, name):
    doc["review_standard"]["areas"][name] = ""
    assert f"review_standard.areas has no {name}" in v.check_lifecycle(doc)


@pytest.mark.parametrize("name", LIFECYCLE["improvement"])
def test_every_part_of_the_rules_for_improvement_is_needed(doc, name):
    doc["improvement"][name] = None
    assert f"improvement has no {name}" in v.check_lifecycle(doc)


OLD_GATES = [("2.3.2", "every area of review_standard"), ("4.1", "review_standard.evaluation")]
OLD_GATES += [("4.2", rule) for rule in ("review_standard.follow_up", "review_standard.changes", "backlog_policy.triage", "branch_cleanup.others")]


@pytest.mark.parametrize("step_id, rule", OLD_GATES + [(step_id, rule) for step_id, rules in v.GATES.items() for rule in rules if (step_id, rule) not in OLD_GATES])
def test_a_gate_asks_for_each_rule_that_it_needs(doc, step_id, rule):
    step(doc, step_id)["exit_gate"] = step(doc, step_id)["exit_gate"].replace(rule, "the usual")
    assert f"{step_id}: the gate does not ask for {rule}" in v.check_lifecycle(doc)


@pytest.mark.parametrize("name", LIFECYCLE["document_lifecycle"])
def test_every_part_of_the_rules_for_documents_is_needed(doc, name):
    doc["document_lifecycle"][name] = None
    assert f"document_lifecycle has no {name}" in v.check_lifecycle(doc)


@pytest.mark.parametrize("key", ["reader_test", "tickets", "rests_on", "checked_at", "look_again_at"])
def test_the_plan_of_documents_has_what_its_rules_need(doc, key):
    doc["artifact_templates"]["document_plan"]["documents"][0].pop(key)
    assert f"document_plan and document_lifecycle do not both have {key}" in v.check_lifecycle(doc)


def test_the_rules_for_documents_use_what_the_plan_has(doc):
    rules = doc["document_lifecycle"]
    rules["keep_true"] = rules["keep_true"].replace("rests_on", "a source")
    assert "document_plan and document_lifecycle do not both have rests_on" in v.check_lifecycle(doc)


def test_the_gates_ask_about_documents_only_where_a_plan_exists():
    steps = v.all_steps(LIFECYCLE)
    asked = [step_id for step_id, step in steps.items() if "document_plan.yaml" in step["inputs"] + step["outputs"]]
    gates = {step_id: re.findall(r"document_lifecycle\.\w+", step["exit_gate"]) for step_id, step in steps.items() if "document_lifecycle" in step["exit_gate"]}
    assert not asked and gates == {"2.3.2": ["document_lifecycle.check", "document_lifecycle.keep_true"], "4.1": ["document_lifecycle.measures"], "4.2": ["document_lifecycle.keep_true"]}
    conditions = {"2.3.2": "for every document in document_plan.yaml that is no record whether what the ticket was to add is there, if it names the ticket", "4.1": "if the project has document_plan.yaml", "4.2": "documents in document_plan.yaml"}
    assert all(words in steps[step_id]["exit_gate"] for step_id, words in conditions.items())
    prompts = LIFECYCLE["system_prompts"]
    assert "with the documents in document_plan.yaml that name it" in prompts["Builder"]["template"] and "for each document in document_plan.yaml that is no record whether what the ticket was to add is there, if it names the ticket" in prompts["Independent_Review"]["template"]
    assert "in document_plan.yaml that it makes wrong" in LIFECYCLE["document_lifecycle"]["keep_true"]
    assert LIFECYCLE["document_lifecycle"]["starts"].startswith("Nothing here applies before project.writing_standard")
    assert "acceptance_criteria (none about a document in document_plan.yaml)" in prompts["Planner"]["template"]
    assert "acceptance_criteria: # none about a document in document_plan.yaml, which has its reader_test" in (ROOT / "lifecycle.yaml").read_text(encoding="utf-8")


def test_whoever_checks_a_document_gets_the_plan_and_the_sources():
    steps = v.all_steps(LIFECYCLE)
    assert {step_id for step_id, step in steps.items() if "document_plan.yaml" in step.get("optional_inputs", [])} == {"1.1.1", "2.1.1", "2.2.1", "1.3.1", "1.3.2", "2.3.1", "2.3.2", "2.4.2", "3.2.2", "4.1", "4.2"}
    prompt = LIFECYCLE["system_prompts"]["Independent_Review"]["template"]
    assert "what the documents rest on that the gate asks about, also if it is a record" in str(steps["2.3.2"]["isolation"]["sees"])
    assert "what the documents rest on that the gate asks about" in prompt and "whether the change leaves it true, if it is touched or becomes due (document_lifecycle.check)" in prompt


def test_every_status_of_a_document_is_explained():
    rules = str(LIFECYCLE["document_lifecycle"])
    assert all(status in rules for status in LIFECYCLE["artifact_templates"]["document_plan"]["documents"][0]["status"].split(" | ")[1:])


def test_the_words_for_the_end_of_a_loop_are_explained():
    assert all(end in LIFECYCLE["flow_rules"]["loops"] for end in v.LOOP_ENDS)
    assert "After two hotfixes in a row" in step(LIFECYCLE, "3.2.2")["exit_gate"]


def test_a_change_that_was_taken_back_is_undone_where_it_stands():
    assert all("or undone if it was TAKEN_BACK" in step(LIFECYCLE, step_id)["exit_gate"] for step_id in ("0.1", "0.2", "0.3"))


def test_every_agent_is_told_to_mark_statements_and_to_stop():
    header = LIFECYCLE["system_prompts"]["shared_runtime_header"]
    assert "8. Mark each statement" in header and "two tries in a row brought nothing new" in header


@pytest.mark.parametrize("name", ["conduct", "areas", "severity"])
def test_the_reviewer_is_given_the_standard(doc, name):
    prompt = doc["system_prompts"]["Independent_Review"]
    prompt["template"] = prompt["template"].replace(f"{{{{review_standard.{name}}}}}", "as usual")
    assert f"system_prompts.Independent_Review is not given review_standard.{name}" in v.check_lifecycle(doc)


@pytest.mark.parametrize("policy", ["guardrail_policy.yaml", "qa_policy.yaml"])
def test_the_reviewer_is_given_the_policies(doc, policy):
    step(doc, "2.3.2")["inputs"].remove(policy)
    assert "2.3.2: the reviewer is not given guardrail_policy.yaml and qa_policy.yaml" in v.check_lifecycle(doc)


@pytest.mark.parametrize("name", LIFECYCLE["contexts"])
def test_every_part_of_contexts_is_needed(doc, name):
    del doc["contexts"][name]
    assert any("contexts" in problem for problem in v.check_lifecycle(doc))


@pytest.mark.parametrize("role", sorted(LIFECYCLE["roles"].keys() - {"Human_Operator"}))
@pytest.mark.parametrize("line", ["Keep it sharp.", "Keep it sharp (2.3.1)", "In (0.1 to 0.3): Go.", "In (2.3.1, 2.3.9): Go.", "In (2.3): Go.", "Go: Now.\n\n10. Keep it sharp."])
def test_a_protocol_line_that_a_tool_could_misread(doc, role, line):
    prompt = doc["system_prompts"][role]
    prompt["template"] = prompt["template"].replace("\n\nREQUIRED OUTPUTS", f"\n9. {line}\n\nREQUIRED OUTPUTS")
    assert any(f"system_prompts.{role} must say where this applies" in problem for problem in v.check_lifecycle(doc))


@pytest.mark.parametrize("line", ["Keep (the knives) sharp: Go.", "On Class B: Go.", "During Coding (2.3.1, 2.3.3): Go.", "During (1.2.2):", "Go: Now.\n   - An indented line"])
def test_a_protocol_line_that_a_tool_reads_right(doc, line):
    prompt = doc["system_prompts"]["Builder"]
    prompt["template"] = prompt["template"].replace("\n\nREQUIRED OUTPUTS", f"\n9. {line}\n\nREQUIRED OUTPUTS")
    assert v.check_lifecycle(doc) == []


@pytest.mark.parametrize("name", LIFECYCLE["backlog_policy"])
def test_every_part_of_the_backlog_rule_is_needed(doc, name):
    del doc["backlog_policy"][name]
    assert any("backlog_policy" in problem for problem in v.check_lifecycle(doc))


@pytest.mark.parametrize("step_id", ["1.1.1", "2.1.1", "2.4.2", "3.2.1", "3.2.2", "4.2"])
def test_who_works_with_issues_is_given_them(doc, step_id):
    step(doc, step_id)["optional_inputs"].remove("open_issues")
    assert f"{step_id}: backlog_policy needs open_issues here" in v.check_lifecycle(doc)


@pytest.mark.parametrize(
    "part, words",
    [
        ("new_work", "ends only with their answer, whatever others write meanwhile"),
        ("urgent", "told in private, at once, of every report that may be about a security problem"),
        ("urgent", "nothing about it is added in public except that it waits for them"),
        ("urgent", "goes by flow_rules.going_public.already_out, which comes before everything here"),
        ("closing", "Only Human_Operator decides against a fault that is still there"),
        ("closing", "the issue waits until the fixed version is out"),
        ("keep_open", "are no reasons to close anything"),
        ("tickets", "in a way that does not close them on merge"),
    ],
)
def test_the_backlog_rule_keeps_what_the_person_decided(part, words):
    assert words in LIFECYCLE["backlog_policy"][part]


@pytest.mark.parametrize(
    "step_id, words, to",
    [
        ("0.3", "issues that are new work", "3.2.1"),
        ("0.3", "issues that are new work", "END"),
        ("1.1.1", "nothing is left to research, and the profile has no Phase 2", "4.1"),
        ("2.1.1", "a HOTFIX that backlog_policy.urgent names", "2.3.1"),
        ("2.1.1", "nothing is left to build on this path", "3.2.1"),
        ("2.1.1", "nothing is left to build on this path", "4.1"),
        ("3.2.1", "a problem that backlog_policy.urgent names", "3.2.2"),
        ("4.2", "issues that are new work included", "0.1"),
    ],
)
def test_the_ways_that_the_backlog_rule_needs_exist(step_id, words, to):
    assert any(words in move["when"] and move["to"] == to for move in step(LIFECYCLE, step_id)["transitions"])


def test_a_missing_step_does_not_stop_the_other_checks(doc):
    assert not list(v.check_backlog(doc, {}))
    assert "4.2: the gate does not ask for backlog_policy.triage" in list(v.check_references(doc, {}))


def test_nobody_runs_commands_from_an_issue_and_a_release_waits_for_its_issues():
    assert "Nobody runs commands from an issue" in LIFECYCLE["backlog_policy"]["close"]["done"]
    assert "the issues that its closed tickets finish are closed" in step(LIFECYCLE, "2.4.2")["exit_gate"]


@pytest.mark.parametrize("behind, barrier", [("2.3.3", "2.3.2"), ("2.4.1", "2.3.3"), ("2.4.2", "2.4.1")])
def test_a_way_around_a_gate_in_one_profile_only(doc, behind, barrier):
    """What stands behind the first gate_passed of 0.3 is taken only in profiles without Phase 1."""
    step(doc, "0.3")["transitions"].insert(-1, {"when": "the change is urgent", "to": behind})
    assert any(f"{behind} can be reached without passing {barrier} " in problem for problem in v.check_lifecycle(doc))


def test_a_way_around_a_gate_shows_without_any_profile(doc):
    doc["adoption"]["profiles"] = {}
    step(doc, "2.1.1")["transitions"].insert(0, {"when": "the change is urgent", "to": "2.4.2"})
    assert any("2.4.2 can be reached without passing 2.4.1 " in problem for problem in v.check_lifecycle(doc))


def test_a_step_may_have_only_unconditional_exits(doc):
    for transition in step(doc, "3.2.1")["transitions"]:
        transition["gate"] = "any"
    assert not any("no transition for a passed gate" in problem for problem in v.check_lifecycle(doc))


@pytest.mark.parametrize("name", sorted(v.BROKEN_MAIN_RULES))
@pytest.mark.parametrize("empty", [None, [], ""])
def test_every_part_of_the_rule_for_a_broken_main_is_needed(doc, name, empty):
    failures(doc, "Class_E_Broken_Main")[name] = empty
    assert any(f"Class_E_Broken_Main has no {name} " in problem for problem in v.check_lifecycle(doc))


POLICY = LIFECYCLE["artifact_templates"]["qa_policy"]


@pytest.mark.parametrize("name", sorted(v.QA_VALUES))
@pytest.mark.parametrize("empty", [None, [], ""])
def test_every_value_of_the_policy_is_needed(doc, name, empty):
    doc["artifact_templates"]["qa_policy"][name] = empty
    assert any(f"qa_policy.{name} is empty" in problem for problem in v.check_lifecycle(doc))


@pytest.mark.parametrize("name, key", [(name, key) for name in sorted(v.QA_KEYS) for key in POLICY[name]])
def test_every_part_of_the_policy_is_needed(doc, name, key):
    doc["artifact_templates"]["qa_policy"][name][key] = ""
    assert any(f"qa_policy.{name} must have" in problem for problem in v.check_lifecycle(doc))


def test_the_validator_knows_every_key_of_the_policy():
    others = {"file", "owner", "cycle_id", "protected_paths", "generated_paths", "needs_human_operator", "switched_off"}  # each has a test or a check of its own
    assert set(POLICY) == others | v.QA_VALUES | set(v.QA_KEYS)
    assert {"checks", "test_audit", "change_size", "circuit_breaker"} == set(v.QA_KEYS)


@pytest.mark.parametrize("name, value", [("needs_human_operator", ["change_size", "removed_tests"]), ("needs_human_operator", None), ("switched_off", {"mutations": "x"}), ("switched_off", None)])
def test_a_project_starts_with_every_question_and_every_check(doc, name, value):
    doc["artifact_templates"]["qa_policy"][name] = value
    assert any("must start with needs_human_operator" in problem for problem in v.check_lifecycle(doc))


def test_a_signed_file_always_needs_the_person():
    merge = step(LIFECYCLE, "2.3.3")["exit_gate"]
    assert "removes or skips tests passes those checks only if Human_Operator approved it" in merge
    assert "All three do if the key is missing" in merge
    assert "A change to a file in flow_rules.signed_files, or to one generated from it, always needs that person" in merge
    assert "generated_paths lists every file that is generated from a signed one" in step(LIFECYCLE, "0.2")["exit_gate"]
    assert "signed files always do" in LIFECYCLE["adoption"]["core_rules"]["CR-09"]
    assert "Human_Operator approved what needs that by 2.3.3" in str(LIFECYCLE["adoption"]["without_a_merge_bot"]["conditions"])
    assert "A change needs that person's approval (2.3.3, 2.4.1)" in str(LIFECYCLE["escalation_and_retry_policy"]["human_in_the_loop_triggers"])


def test_only_a_part_of_the_test_audit_can_be_switched_off_and_the_result_says_so():
    merge = step(LIFECYCLE, "2.3.3")["exit_gate"]
    assert "except what switched_off there names, which every result and receipt lists as switched off. It can name only the two parts of test_audit, each with a reason" in merge
    assert "What 2.3.3 lets switched_off name is not asked for" in step(LIFECYCLE, "2.3.1")["exit_gate"]
    assert "switched_off there names only what 2.3.3 allows" in step(LIFECYCLE, "0.2")["exit_gate"]
    assert "test_audit needs no command if that is both of its parts" in step(LIFECYCLE, "0.2")["exit_gate"]
    reviewer = LIFECYCLE["system_prompts"]["Independent_Review"]["template"]
    assert "a copy of the code outside the repository, the one place beside WRITE_PATHS where you may write" in reviewer
    assert "Never write outside WRITE_PATHS (Independent_Review has one exception)" in LIFECYCLE["system_prompts"]["shared_runtime_header"]
    assert "Say under tests which faults you tried and whether a test caught each. One that none caught is a finding" in reviewer


@pytest.mark.parametrize("path", sorted(v.PROTECTED))
def test_every_protected_path_is_needed(doc, path):
    doc["artifact_templates"]["qa_policy"]["protected_paths"].remove(path)
    assert any("qa_policy must protect" in problem for problem in v.check_lifecycle(doc))


@pytest.mark.parametrize("path", ["!.github/", "!/governance/qa_policy.yaml"])
def test_no_protected_path_is_opened_again(doc, path):
    doc["artifact_templates"]["qa_policy"]["protected_paths"].append(path)
    assert any("qa_policy must protect" in problem for problem in v.check_lifecycle(doc))


@pytest.mark.parametrize("target", ["2.1.2", "2.1.3", "2.2.3", "2.3.1"])
def test_every_way_back_from_the_verification_is_needed(doc, target):
    step(doc, "2.4.1")["transitions"] = [t for t in step(doc, "2.4.1")["transitions"] if t["to"] != target]
    assert any("2.4.1: needs a way back" in problem for problem in v.check_lifecycle(doc))


@pytest.mark.parametrize("name", ["gate_log.yaml", "functional_reqs.yaml", "tech_spec.yaml", "architecture_blueprint.md"])
def test_the_verification_is_given_what_it_measures_against(doc, name):
    step(doc, "2.4.1")["inputs"].remove(name)
    assert any("2.4.1: needs gate_log.yaml and" in problem for problem in v.check_lifecycle(doc))


@pytest.mark.parametrize("name", ["flow_rules.reaching_mian", "flow_ruls.reaching_main", "Class_E_Broken_Mian.confirm", "reviw_standard.follow_up", "adoptoin.small_change", "isolation.see", "Class_B_Gate_Failure.attempt_9", "backlog_policy.close.done.now"])
def test_a_name_that_leads_nowhere_is_found(doc, name):
    step(doc, "2.2.2")["exit_gate"] = f"It holds ({name})."
    assert any(f"exit_gate mentions {name}, which" in problem for problem in v.check_lifecycle(doc))


@pytest.mark.parametrize("name", ["flow_rules.reaching_main", "isolation.sees", "Class_B_Gate_Failure.attempt_1", "Class_B_Gate_Failure.max_retries", "qa_policy.yaml", "qa_policy.checks.tests", "adoption.", "other.name", "see flow_rules.md", "lifecycle.ref", "qa_policy.json", "window.close", "role.role_id"])
def test_a_name_that_leads_somewhere_is_accepted(doc, name):
    step(doc, "2.2.2")["exit_gate"] = f"It holds ({name})."
    assert v.check_lifecycle(doc) == []


@pytest.mark.parametrize("path", ["README.md", "specs/issue-list.md", "specs/merge-gate.md", "templates/lifecycle-adoption.yaml"])  # the changelog also names what is gone
def test_the_documents_name_only_rules_that_exist(path):
    assert list(v.missing_names(v.named_sections(LIFECYCLE), (ROOT / path).read_text(encoding="utf-8"))) == []


def test_ordinary_numbers_are_not_step_references(doc):
    step(doc, "2.3.1")["exit_gate"] += " Responds within 1.5 seconds on Python 3.10.2, API 1.0.0, section 7.1.2 and v2.7.1."
    assert v.check_lifecycle(doc) == []


@pytest.fixture
def listed(doc, tmp_path):
    """Says in which lists of the qa_policy template a file is, with Git's own matching."""
    subprocess.run(["git", "init", "-q", tmp_path], check=True)

    def lists(path):
        found = set()
        for name in ("code_paths", "test_paths", "lockfile_paths", "protected_paths", "record_paths"):
            (tmp_path / ".gitignore").write_text("\n".join(doc["artifact_templates"]["qa_policy"][name]))
            if subprocess.run(["git", "check-ignore", "-q", "--no-index", path], cwd=tmp_path).returncode == 0:
                found.add(name)
        return found

    return lists


def test_paths_of_the_policy_template(doc, listed):
    for name in doc["flow_rules"]["signed_files"]:
        assert listed(f"governance/{name}") == {"protected_paths"}
    for directory in ("planning", "research/poc", "release", "verification", "governance"):
        assert "protected_paths" in listed(f"{directory}/AGENTS.md")
        assert "protected_paths" in listed(f"{directory}/.claude/settings.json")
    for record in ("governance/control_actions.yaml", "governance/alignment_audit_report.md", "planning/dev_backlog.yaml",
                   "audit_logs/gate_log.yaml", "research/poc/src/main.py", "research/poc/tests/test_main.py"):
        assert listed(record) == {"record_paths"}
    assert listed("planning/functional_reqs.yaml") == set()
    assert listed("src/main.py") == {"code_paths"}
    assert listed("tests/unit/test_main.py") == {"test_paths"}


def test_filled_adoption_record_passes(doc, record):
    assert list(v.check_adoption(doc, record)) == []


@pytest.mark.parametrize("ref", [LIFECYCLE["version"], f"v{LIFECYCLE['version']}", "0123ABC", "a" * 40])
def test_fixed_refs_are_accepted(doc, record, ref):
    record["lifecycle"]["ref"] = ref
    assert list(v.check_adoption(doc, record)) == []


@pytest.mark.parametrize("ref", ["main", "v1.0.0", "0123abc-dirty", "abc", "", None])
def test_other_refs_are_refused(doc, record, ref):
    record["lifecycle"]["ref"] = ref
    assert any("lifecycle.ref must be the commit" in problem for problem in v.check_adoption(doc, record))


def test_longest_escalation_route_wins():
    assert v.matching_prefix("3.1.2", {"3": "", "3.1": "", "3.1.2": "", "2": ""}) == "3.1.2"
    assert v.matching_prefix("3.1.2", {"3": "", "3.1": ""}) == "3.1"
    assert v.matching_prefix("3.1.2", {"3.1.20": "", "3.10": ""}) is None


def test_only_the_steps_to_main_of_a_left_out_phase_need_a_check(doc, record):
    commands = record["automated_checks"]
    record["profile"], record["automated_checks"] = "research", {}
    assert list(v.check_adoption(doc, record)) == [f"automated_checks has no command for step {s}" for s in ("2.3.1", "2.3.2", "2.3.3")]
    record["automated_checks"] = {s: commands[s] for s in ("2.3.1", "2.3.2", "2.3.3")}
    assert list(v.check_adoption(doc, record)) == []


def test_model_map_fits_any_number_of_models(doc, record):
    record["model_map"] = {"MAX": {"model": "the-only-one", "effort": 32000}}
    assert list(v.check_adoption(doc, record)) == []
    record["model_map"] = {"L": {"model": "a", "vendor": "another"}, "H": {"model": "b"}, "XH": {"model": "c", "above": "H", "use_for": "Proofs"}, "MAX": {"model": "d"}}
    assert list(v.check_adoption(doc, record)) == []


@pytest.mark.parametrize("wrong", [None, "some-model", []])
def test_a_model_map_of_another_kind_is_named(doc, record, wrong):
    record["model_map"] = wrong
    assert list(v.check_adoption(doc, record)) == ["model_map needs a model for level MAX"]


@pytest.mark.parametrize("path", ["{src,governance}/", "~/x", "$HOME/x", "C:/x", ".git/hooks", ".GIT", "/x", "a//../../x", "a b", "", "src/.git/hooks", "governance./code", ".git./hooks"])
def test_only_a_plain_directory_name_is_accepted(doc, record, path):
    problems = list(v.check_adoption(doc, {**record, "layout_overrides": {"src/": path}}))
    assert any("not a plain directory" in problem for problem in problems), problems


@pytest.mark.parametrize("path", ["lib", ".gitlab/", "packages/@acme/core-2", "c++", "quellcode_ä/", "quellcode_a\u0308/", "\u0938\u094d\u0930\u094b\u0924/"])
def test_plain_directory_names_are_accepted(doc, record, path):
    assert list(v.check_adoption(doc, {**record, "layout_overrides": {"src/": path}})) == []


def test_two_spellings_of_one_name_are_one_directory(doc, record):
    record["layout_overrides"] = {"src/": "pr\u00fcfung/", "verification/": "pru\u0308fung/"}
    assert any("inside" in problem for problem in v.check_adoption(doc, record))


def test_one_owner_may_merge_its_own_directories(doc, record):
    record["layout_overrides"] = {"design/": "app/", "src/": "app/"}
    assert list(v.check_adoption(doc, record)) == []


def test_a_similar_name_is_not_inside_a_directory(doc, record):
    record["layout_overrides"] = {"src/": "verification-src/"}
    assert list(v.check_adoption(doc, record)) == []


CHANGE = {"target": "1.2.1", "change": "Compare 5", "reason": "Crowded field"}
MACHINE = {"machine": "a small server", "cost": "as agreed", "sent": "src/ and tests/"}
RECORD_FAULTS = {
    "is for version 1.0.0": lambda r: put(r["lifecycle"], "version", "1.0.0"),
    "unknown key tailorings": lambda r: put(r, "tailorings", []),
    "project.name is empty": lambda r: put(r["project"], "name", ""),
    "project.human_operator is empty": lambda r: put(r["project"], "human_operator", ""),
    "human_operator must name a person": lambda r: put(r["project"], "human_operator", "governance"),
    "profile '['full']' is not one of": lambda r: put(r, "profile", ["full"]),
    "model_map needs a model for level MAX": lambda r: r["model_map"].pop("MAX"),
    "model_map has no model for level H": lambda r: put(r["model_map"]["H"], "effort", " "),
    "model_map has no model for level M": lambda r: put(r["model_map"], "M", "some-model"),
    "model_map has no model for level L": lambda r: put(r["model_map"]["L"], "model", ""),
    "model_map has 'Hgh', which is not one of": lambda r: put(r["model_map"], "Hgh", {"model": "some-model"}),
    "model_map has 'XH', which is not one of": lambda r: put(r["model_map"], "XH", {"model": "some-model", "above": "H"}),
    "model_map has no model for level XN": lambda r: put(r["model_map"], "XN", {"model": "m", "effort": None}),
    "model_map has no model for level XO": lambda r: put(r["model_map"], "XO", {"model": "m", "effort": ["low", "high"]}),
    "or an effort that is not a word or a number": lambda r: put(r["model_map"]["MAX"], "effort", True),
    "model_map has 'XM', which is not one of": lambda r: put(r["model_map"], "XM", {"model": "m", "above": "MAX", "use_for": "Proofs"}),
    "model_map has 'XL', which is not one of": lambda r: put(r["model_map"], "XL", {"model": "m", "above": "nonsense", "use_for": "Proofs"}),
    "model_map has 'XS', which is not one of": lambda r: put(r["model_map"], "XS", {"model": "m", "use_for": "Proofs"}),
    "model_map has no model for level XT": lambda r: put(r["model_map"], "XT", "some-model"),
    "model_map has a level '5' that is not one word of A-Z": lambda r: put(r["model_map"], 5, {"model": "m", "above": "H", "use_for": "Proofs"}),
    "model_map has a level 'False' that is not one word of A-Z": lambda r: put(r["model_map"], False, {"model": "m", "above": "H", "use_for": "Proofs"}),
    "model_map has a level 'h' that is not one word of A-Z, a-z, 0-9, _ and - in quotes, or that differs": lambda r: put(r["model_map"], "h", {"model": "m", "above": "H", "use_for": "Proofs"}),
    "model_map has a level 'm' that is not one word": lambda r: r["model_map"].update(m=r["model_map"].pop("M")),
    "model_map has a vendor without a name in level M": lambda r: put(r["model_map"], "M", {"model": "m", "effort": "low", "vendor": ["a"]}),
    "model_map has an unknown key efort in level MAX": lambda r: put(r["model_map"], "MAX", {"model": "m", "efort": "high"}),
    "model_map has two levels of its own above": lambda r: r["model_map"].update(
        {name: {"model": "some-model", "above": "H", "use_for": "Proofs"} for name in ("XH", "XXH")}
    ),
    "automated_checks has no command for step 2.3.1": lambda r: put(r["automated_checks"], "2.3.1", ""),
    "automated_checks has no command for step 2.2.1": lambda r: put(r["automated_checks"], "2.2.1", " true "),
    "automated_checks has no command for step 2.2.2": lambda r: put(r["automated_checks"], "2.2.2", True),
    "automated_checks has no command for step 2.3.3": lambda r: put(r["automated_checks"], "2.3.3", "/bin/true"),
    "automated_checks has no command for step 2.3.2": lambda r: put(r["automated_checks"], "2.3.2", "# later"),
    "layout_overrides cannot rename lib/": lambda r: put(r, "layout_overrides", {"lib/": "x/"}),
    "layout_overrides cannot rename ./*": lambda r: put(r, "layout_overrides", {"./*": "x/"}),
    "audit_logs/ inside governance/": lambda r: put(r, "layout_overrides", {"audit_logs/": "governance/audit/"}),
    "src/ at ., which is not a plain directory": lambda r: put(r, "layout_overrides", {"src/": "./"}),
    "src/ at ../x, which is not a plain directory": lambda r: put(r, "layout_overrides", {"src/": "../x"}),
    "src/ at *, which is not a plain directory": lambda r: put(r, "layout_overrides", {"src/": "./*"}),
    "tests/acceptance/ inside tests/unit/": lambda r: put(r, "layout_overrides", {"tests/unit/": "tests"}),
    "src/ inside governance/, which": lambda r: put(r, "layout_overrides", {"src/": "Governance/code/"}),
    "src/ inside governance/": lambda r: put(r, "layout_overrides", {"src/": "governance/code/"}),
    "src/ inside verification/": lambda r: put(r, "layout_overrides", {"src/": "verification"}),
    "other_machines entry 1 has no cost": lambda r: put(r, "other_machines", [{**MACHINE, "cost": ""}]),
    "other_machines entry 2 has no sent, or one that is not text": lambda r: put(r, "other_machines", [MACHINE, {**MACHINE, "sent": ["src/"]}]),
    "other_machines entry 1 has no machine": lambda r: put(r, "other_machines", [{**MACHINE, "machine": " "}]),
    "tailoring entry 1 has no target": lambda r: put(r, "tailoring", [{**CHANGE, "target": ""}]),
    "tailoring entry 2 has no target, or one that is not text": lambda r: put(r, "tailoring", [CHANGE, {**CHANGE, "target": 4.2}]),
    "tailoring entry 1 has no change": lambda r: put(r, "tailoring", [{**CHANGE, "change": ""}]),
    "tailoring entry 1 has no reason": lambda r: put(r, "tailoring", [{**CHANGE, "reason": ""}]),
    "tailoring entry 1 changes a core rule": lambda r: put(r, "tailoring", [{**CHANGE, "target": "core rule cr-03"}]),
    "tailoring entry 2 changes a core rule": lambda r: put(r, "tailoring", [CHANGE, {**CHANGE, "target": "adoption.core_rules"}]),
}


@pytest.mark.parametrize("expected", RECORD_FAULTS)
def test_record_fault_is_named(doc, record, expected):
    RECORD_FAULTS[expected](record)
    problems = list(v.check_adoption(doc, record))
    assert any(expected in problem for problem in problems), problems


def run(tmp_path, capsys, text, *more):
    path = tmp_path / "file.yaml"
    path.write_text(text)
    code = v.main([str(path) if part == "FILE" else str(part) for part in (more or ["FILE"])])
    return code, capsys.readouterr().out


def test_levels_without_a_place_are_not_called_the_same_place(doc, record):
    record["model_map"].update({name: {"model": "m", "use_for": "Proofs"} for name in ("XH", "XXH")})
    assert not any("above the same one" in problem for problem in v.check_adoption(doc, record))


@pytest.mark.parametrize("where, words", [
    (("artifact_templates", "qa_policy", "checks", "security"), "that the last settled commit on main"),
    (("backlog_policy", "urgent"), "After two of them in a row for the same problem, the next repair is a ticket of the next release instead. A problem that a HOTFIX caused counts as the same one."),
    (("improvement", "progress", "then"), "only Human_Operator decides for what backlog_policy.closing leaves to them, such as a fault that is still there, a CRITICAL requirement, or"),
    (("improvement", "shared_work"), "or say in the blueprint that nobody here can reach them"),
    (("adoption", "tools", "fresh_session"), "never goes into the repository, and without it the tool says so and does not pass"),
    (("adoption", "tools", "another_machine"), "If people outside can read that file, the entry has only general words"),
    (("system_prompts", "Verifier", "template"), "per SPEC-* with the method that was used"),
    (("backlog_policy", "urgent"), "security scans, none older than a day, of the last settled commit on main and of what is released"),
    (("routing_rubric", "model_selection", "handing_over"), "gets only what isolation there lists for its round"),
    (("flow_rules", "gate_decided_by"), "nobody can pass it that way"),
    (("flow_rules", "living_documents"), "Each decision of these steps, also a FAIL, goes into gate_log.yaml on main with content_hashes, before the change that has the new content"),
    (("backlog_policy", "urgent"), "Until they allow it, nothing about it is added in public except that it waits for them. That goes for alerts and tickets too."),
    (("adoption", "without_a_merge_bot", "limits"), "the reviewed commit, the CI run and the report, or that it touches records only"),
    (("adoption", "without_a_merge_bot", "limits"), "with the approval if the rules of that time ask a message to name it"),
    (("escalation_and_retry_policy", "failure_taxonomy", "Class_E_Broken_Main", "commit_without_merge_receipt"), "if an approval or a decision of 2.1.2, 2.1.3 or 2.2.3 is missing"),
    (("adoption", "without_a_merge_bot", "merge"), "the approval if it needed one, what is switched off"),
    (("escalation_and_retry_policy", "failure_taxonomy", "Class_E_Broken_Main", "commit_without_merge_receipt"), "Until a change to protected_paths is settled, agents go by the last settled version of those files. Human_Operator is told"),
    (("system_prompts", "Governance", "template"), "what needs_human_operator leaves out, with what that costs"),
])
def test_corrections_from_reviews_stay(where, words):
    text = LIFECYCLE
    for key in where:
        text = text[key]
    assert words in text


def test_corrections_from_reviews_stay_in_the_gates():
    merge = step(LIFECYCLE, "2.3.3")
    assert "after the last commit before this change that changed that file on main, and has not failed it since" in merge["exit_gate"]
    assert "tells Human_Operator if one refuses what a requested revert brings back. That change waits until that person drops it or has it changed." in merge["exit_gate"]
    assert any("only the approval or an answer of Human_Operator or a decision of 2.1.2, 2.1.3 or 2.2.3 is missing" in each["when"] and each["to"] == "2.3.3" for each in merge["transitions"])
    assert "with that branch in place of main where the age of a PASS counts" in step(LIFECYCLE, "2.4.1")["exit_gate"]
    assert "approved what differs there in signed files and, if 2.3.3 asks for that, in protected paths" in step(LIFECYCLE, "2.4.1")["exit_gate"]
    assert "where outsiders can read the alert only once Human_Operator allows it" in step(LIFECYCLE, "3.2.1")["exit_gate"]
    assert "what is new or changed in the blueprint follows improvement.alternatives" in step(LIFECYCLE, "2.2.3")["exit_gate"]
    assert "as spec_id and method in vnv_report.yaml show" in step(LIFECYCLE, "2.4.1")["exit_gate"]


def test_a_check_names_its_contract_and_method_and_older_reports_may_lack_both():
    assert {"spec_id", "method"} <= set(LIFECYCLE["artifact_templates"]["vnv_report"]["checks"][0])
    assert LIFECYCLE["flow_rules"]["optional_keys"]["vnv_report.yaml"] == ["checks.spec_id", "checks.method"]


def test_the_steps_that_count_repeats_may_read_what_they_count():
    assert "gate_log.yaml" in step(LIFECYCLE, "1.2.3")["optional_inputs"]
    assert "maintenance_tickets.yaml" in step(LIFECYCLE, "2.1.1")["optional_inputs"]


def test_the_trigger_covers_stalled_work_that_only_a_person_may_end():
    assert any("only this person knows the answer or may end it" in each for each in LIFECYCLE["escalation_and_retry_policy"]["human_in_the_loop_triggers"])


def test_command_passes_on_the_real_file_and_a_filled_record(tmp_path, capsys, record):
    code, out = run(tmp_path, capsys, yaml.safe_dump(record), ROOT / "lifecycle.yaml", "--adoption", "FILE")
    assert (code, out.count("OK")) == (0, 1)


def test_command_fails_on_an_unfilled_record(tmp_path, capsys):
    code, out = run(tmp_path, capsys, yaml.safe_dump(TEMPLATE), ROOT / "lifecycle.yaml", "--adoption", "FILE")
    assert code == 1 and "project.name is empty" in out


def test_command_fails_on_a_broken_lifecycle(tmp_path, capsys, doc):
    step(doc, "2.2.2").pop("exit_gate")
    code, out = run(tmp_path, capsys, yaml.safe_dump(doc))
    assert code == 1 and "2.2.2: has no exit gate" in out


@pytest.mark.parametrize("text", ["", "a: 1\na: 2\n", "a: [", "version: 1.0.0\n"])
def test_command_reports_unreadable_files(tmp_path, capsys, text):
    code, out = run(tmp_path, capsys, text)
    assert code == 1 and "file.yaml" in out


@pytest.mark.parametrize("key", ["[a, b]", "{a: b}", "!!set {a}"])
def test_command_says_where_a_key_cannot_be_used(tmp_path, capsys, key):
    code, out = run(tmp_path, capsys, f"a: 1\n? {key}\n: 1\n")
    assert code == 1 and "unhashable key" in out and "line 2" in out


def test_command_never_runs_what_a_file_asks_for(tmp_path, capsys):
    code, out = run(tmp_path, capsys, f"a: !!python/object/apply:os.mkdir ['{tmp_path / 'made'}']\n")
    assert code == 1 and "file.yaml" in out and not (tmp_path / "made").exists()


def test_command_reports_a_missing_file(tmp_path, capsys):
    assert v.main([str(tmp_path / "absent.yaml")]) == 1


def test_an_empty_adoption_argument_is_not_ignored(capsys):
    assert v.main([str(ROOT / "lifecycle.yaml"), "--adoption", ""]) == 1


def test_command_reports_a_badly_laid_out_record(tmp_path, capsys, record):
    record["tailoring"] = ["skip it"]
    code, out = run(tmp_path, capsys, yaml.safe_dump(record), ROOT / "lifecycle.yaml", "--adoption", "FILE")
    assert code == 1 and "not laid out as expected" in out


def test_a_record_may_name_other_machines_or_leave_them_out(record):
    record["other_machines"] = [MACHINE]
    assert not list(v.check_adoption(LIFECYCLE, record))
    del record["other_machines"]
    assert not list(v.check_adoption(LIFECYCLE, record))


def test_command_reports_an_empty_list_that_needs_an_entry(tmp_path, capsys, doc):
    doc["artifact_templates"]["review_report"]["findings"] = []
    code, out = run(tmp_path, capsys, yaml.safe_dump(doc))
    assert code == 1 and "not laid out as expected (IndexError" in out
