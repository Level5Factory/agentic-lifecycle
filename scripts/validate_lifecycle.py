#!/usr/bin/env python3
"""Check that lifecycle.yaml is consistent, and that a project's adoption record fits it.

    python scripts/validate_lifecycle.py lifecycle.yaml
    python scripts/validate_lifecycle.py lifecycle.yaml --adoption lifecycle-adoption.yaml

Exits with 1 and lists every problem found. Needs Python 3.10+ and PyYAML.

It checks structure. It cannot tell whether a rule or a tailoring reason is sensible, or
whether a copy of lifecycle.yaml was edited: compare the copy with its source for that.
"""

import argparse
import difflib
import posixpath
import re
import sys
import unicodedata
from collections.abc import Hashable

import yaml

try:  # ten times as fast, where PyYAML brings it along
    from yaml import CSafeLoader as SafeLoader
except ImportError:
    from yaml import SafeLoader  # type: ignore[assignment]

AUTOMATED = "automated_check"
HUMAN = "Human_Operator"
RELEASE_TOOLS = {"deploy_production", "publish_release", "retire_service"}
GATE_PARTICIPATION = {"reviewer", "approver", "validator", "monitor"}
REQUIRED_PHASES = {"0", "4"}
ROLLBACK = ("3.1.2", "3.2.2")  # the one failed gate that leads forward: a rolled-back release
CORE_RULES = {f"CR-{number:02}" for number in range(1, 13)}
CLOSE_REASONS = {"done", "duplicate", "obsolete", "not_wanted"}
BACKLOG_RULES = {"new_work", "next_piece", "claim", "keep_going", "urgent", "scope", "triage", "levels", "closing", "keep_open", "tickets", "reopen", "measure"}
ISSUE_STEPS = {"1.1.1", "2.1.1", "2.4.2", "3.2.1", "3.2.2", "4.2"}
LEAK_RULES = {"covers", "passed", "private", "programs", "already_out"}
MERGE_STEPS = {"2.3.2", "2.3.3"}  # every change to main needs these, whatever the profile
# Steps that nothing may go around: the step, what lies behind it, and the core rule.
BARRIERS = [
    ("2.3.2", {"2.3.3"}, "CR-10"),
    ("2.3.3", {"2.4.1"}, "CR-09"),
    ("2.4.1", {"2.4.2", "3.1.1", "3.1.2"}, "CR-03"),
]
# Two-part ids such as 4.2 look like ordinary numbers in prose, so only longer ones are checked.
STEP_REFERENCE = re.compile(r"(?<![\w.])[0-4](?:\.[1-9]){2,3}(?!\w|\.\d)")
COMMIT = re.compile(r"[0-9a-fA-F]{7,40}")
# A name such as flow_rules.reaching_main, but not a file such as qa_policy.yaml.
DOTTED_NAME = re.compile(r"(?<![\w./{])[A-Za-z]\w*(?:\.[a-z]\w*)+(?![\w/])")
FILE_TYPES = {"yaml", "yml", "md", "json"}
PLAIN_NAME = re.compile(r"\.?[\w@+](?:[\w@+.-]*[\w@+-])?")
BROKEN_MAIN_RULES = {"triggers", "settled", "order", "confirm", "restore", "request_to_restore", "leaked_secret", "rework", "commit_without_merge_receipt", "requested_revert", "circuit_breaker"}
AGENT_FILES = {"AGENTS.md", "AGENTS.override.md", "CLAUDE.md", "CLAUDE.local.md", "GEMINI.md", ".agents/", ".agent/", ".claude/", ".codex/", ".gemini/", ".opencode/", "opencode.json", "opencode.jsonc", ".cursor/", ".cursorrules", ".mcp.json"}  # of several labs
PROTECTED = {"/governance/*", ".github/", *AGENT_FILES}
UNPROTECTED = {"!/governance/control_actions.yaml", "!/governance/alignment_audit_report.md"}
QA_KEYS = {
    "checks": {"build_and_types", "tests", "lint_and_format", "secrets", "security", "diff_coverage", "test_audit"},
    "test_audit": {"max_mutants", "min_killed"},
    "change_size": {"max_changed_lines", "max_test_lines"},
    "circuit_breaker": {"max_reverts_per_ticket", "max_reverts_per_hour"},
}
NEEDS_A_PERSON = {"protected_paths", "change_size", "removed_tests"}
QA_VALUES = {"min_diff_coverage", "code_paths", "test_paths", "lockfile_paths", "record_paths", "append_only_paths", "merge_bot_public_key", "human_approvers", "bypass_grace_minutes"}
SPECIFICATION = {"functional_reqs.yaml": "2.1.2", "tech_spec.yaml": "2.1.3", "architecture_blueprint.md": "2.2.3"}
BRANCH_RULES = {"delete", "keep", "others", "how", "who"}
REVIEW_RULES = {"conduct", "areas", "severity", "reviewer", "follow_up", "evaluation", "changes"}
REVIEW_AREAS = {"correctness", "corner_cases", "tests", "quality", "performance", "security", "secrecy", "governance", "improvements"}
IMPROVEMENT_RULES = {
    "statements": ("FACT", "INFERENCE", "ASSUMPTION", "OPINION", "at_a_gate"), "alternatives": (), "shared_work": (),
    "verification_methods": ("everything_else", "counts_only_if"), "progress": ("before", "stalled", "then"),
    "measures": ("effectiveness", "output", "efficiency", "process", "tools", "use"), "retrospective": ("look_back", "look_outside", "look_further", "changes"),
}  # fmt: skip
DOCUMENT_RULES = {"starts", "kinds", "plan", "write", "check", "publish", "keep_true", "correct", "withdraw", "measures"}
GATES = {  # what the gate of a step has to name
    "1.1.1": ["improvement.progress.before"],
    "1.2.3": ["improvement.progress"],
    "2.1.3": ["improvement.verification_methods"],
    "2.2.3": ["improvement.alternatives", "improvement.shared_work", "improvement.statements", "improvement.verification_methods"],
    "2.3.2": ["every area of review_standard", "document_lifecycle.check", "document_lifecycle.keep_true"],
    "2.3.5": ["improvement.progress"],
    "2.4.1": ["improvement.verification_methods"],
    "4.1": ["review_standard.evaluation", "improvement.measures", "document_lifecycle.measures"],
    "4.2": ["backlog_policy.triage", "branch_cleanup.others", "review_standard.follow_up", "review_standard.changes", "improvement.retrospective", "document_lifecycle.keep_true"],
}
ASKED = ("document_lifecycle.publish", "document_lifecycle.withdraw", "adoption.tools.another_machine")  # rules that ask Human_Operator, and which only a trigger lets an agent ask
LOOP_ENDS = {"person", "wait", "cap", "list", "service"}
CONTEXTS = ("stage", "role", "task", "situation")
CONTEXT_RULES = {"below", "giving_them", "prompt_lines", "changes"}
NO_CHECK = {"", ":", "true", "/bin/true", "exit 0"}
ROOT_FILES = "./*"


def steps_in_order(doc):
    for phase in doc["lifecycle"]:
        for group in [phase] + phase.get("sub_phases", []):
            yield from group.get("steps", [])


def all_steps(doc):
    return {step["id"]: step for step in steps_in_order(doc)}


def phase_of(step_id):
    return step_id.split(".")[0]


def participants(step):
    """Map each participating role to the ways it takes part."""
    found = {}
    for kind, names in step["roles"].items():
        for name in [names] if isinstance(names, str) else names:
            found.setdefault(name, set()).add(kind)
    return found


def matching_prefix(step_id, routes):
    """Longest routing key that is a prefix of the step id, or None."""
    matches = [key for key in routes if step_id == key or step_id.startswith(key + ".")]
    return max(matches, key=len, default=None)


def strings_in(node, path=""):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from strings_in(value, f"{path}.{key}" if path else str(key))
    elif isinstance(node, list):
        for value in node:
            yield from strings_in(value, path)
    elif isinstance(node, str):
        yield path, node


def true_flags_in(node, path=""):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from true_flags_in(value, f"{path}.{key}" if path else str(key))
    elif isinstance(node, list):
        for value in node:
            yield from true_flags_in(value, path)
    elif node is True:
        yield path


def reachable(start, edges):
    seen, queue = set(), [start]
    while queue:
        node = queue.pop()
        if node not in seen:
            seen.add(node)
            queue.extend(edges.get(node, []))
    return seen


def check_steps(doc, steps):
    ids = [step["id"] for step in steps_in_order(doc)]
    for step_id in sorted({i for i in ids if ids.count(i) > 1}):
        yield f"step {step_id} is defined twice"

    roles, kinds = set(doc["roles"]), set(doc["participation_types"])
    tiers = set(doc["routing_rubric"]["tiers"])
    for step_id, step in steps.items():
        taking_part = participants(step)
        for kind in set(step["roles"]) - kinds:
            yield f"{step_id}: unknown participation type '{kind}'"
        for name in set(taking_part) - roles:
            yield f"{step_id}: unknown role '{name}'"
        for name in sorted(name for name, ways in taking_part.items() if len(ways) > 1):
            yield f"{step_id}: {name} takes part in more than one way"

        lead = step["roles"].get("lead")
        if not isinstance(lead, str):
            yield f"{step_id}: needs exactly one lead"

        if not step.get("exit_gate"):
            yield f"{step_id}: has no exit gate"
        deciders = step.get("gate_decided_by") or []
        if not deciders:
            yield f"{step_id}: nobody decides the gate"
        for decider in deciders:
            if decider == lead:
                yield f"{step_id}: lead {lead} decides its own gate (CR-01)"
            elif decider != AUTOMATED and not taking_part.get(decider, set()) & GATE_PARTICIPATION:
                yield f"{step_id}: {decider} decides the gate but is not a reviewer, approver, validator or monitor"

        for dimension in ("comprehension", "action"):
            if step["estimates"].get(dimension) not in tiers:
                yield f"{step_id}: {dimension} estimate '{step['estimates'].get(dimension)}' is not a tier"

        if "runs_from" in step and step["runs_from"] not in steps:
            yield f"{step_id}: runs_from names unknown step {step['runs_from']}"

    rules = doc["routing_rubric"]["model_selection"]
    for name, level in {"deciders_at_least": rules["deciders_at_least"], **{f"leak_check.{part}": rules["leak_check"].get(part) for part in ("comprehension", "action")}}.items():
        if level not in tiers:
            yield f"{name} names the level {level}, which is not a tier"
    raised = rules["raised_by_task"]
    if set(raised) != {"by_comprehension", "by_either_level"} or not all(raised.values()):
        yield "raised_by_task needs steps under by_comprehension and by_either_level, and nothing else"
    for step_id in sorted({step_id for named in raised.values() for step_id in named} - set(steps)):
        yield f"raised_by_task names unknown step {step_id}"


def next_steps(step, inside, end):
    """Where a step can lead within a profile. Nothing after a plain gate_passed can be taken."""
    targets = []
    for transition in step.get("transitions", []):
        if transition["to"] == end or transition["to"] in inside:
            targets.append(transition["to"])
            if transition["when"] == "gate_passed":
                break
    return targets


def check_flow(doc, steps):
    end, resume = doc["flow_rules"]["end"], doc["flow_rules"]["resume"]
    order = list(steps)
    for step_id, step in steps.items():
        if not step.get("transitions"):
            yield f"{step_id}: has no transitions"
        for transition in step.get("transitions", []):
            if transition["to"] not in {end, resume, *steps}:
                yield f"{step_id}: transition to unknown step {transition['to']}"
            gate = transition.get("gate")
            if gate not in {None, "failed", "any"}:
                yield f"{step_id}: a transition's gate can only be 'failed' or 'any'"
            if gate == "any" and "runs_until" not in step:
                yield f"{step_id}: only a step with runs_until may move on without its gate"
            back = order.index(transition["to"]) <= order.index(step_id) if transition["to"] in steps else False
            counted = gate == "failed" and re.search(r"(^|\band )attempts remain$", transition["when"])  # flow_rules.gate_failed
            if back and not counted and str(transition.get("ends_by")) not in LOOP_ENDS:
                yield f"{step_id}: nothing says what ends the way back to {transition['to']} (flow_rules.loops)"
            if gate == "failed" and not back and (step_id, transition["to"]) != ROLLBACK:
                yield f"{step_id}: a failed gate leads forward to {transition['to']}"
        if step.get("transitions") and all(t.get("gate") == "failed" for t in step["transitions"]):
            yield f"{step_id}: has no transition for a passed gate"

    known_phases = {phase["phase_id"] for phase in doc["lifecycle"]}
    start = doc["flow_rules"]["start"]
    producers = {name: set(steps) for name in doc["flow_rules"]["written_at_every_step"]}
    for step_id, step in steps.items():
        for name in step["outputs"] + step.get("optional_outputs", []):
            producers.setdefault(name, set()).add(step_id)

    for name, profile in doc["adoption"]["profiles"].items():
        phases = set(profile["phases"])
        if phases - known_phases:
            yield f"profile {name}: unknown phases {sorted(phases - known_phases)}"
        if not REQUIRED_PHASES <= phases:
            yield f"profile {name}: must include phases {sorted(REQUIRED_PHASES)}"
        inside = {s: step for s, step in steps.items() if phase_of(s) in phases}
        edges = {s: next_steps(step, inside, end) for s, step in inside.items()}
        seen = reachable(start, edges)
        for step_id in sorted(set(inside) - seen):
            yield f"profile {name}: step {step_id} can never be reached"
        for step_id in sorted(inside):
            if end not in reachable(step_id, edges):
                yield f"profile {name}: step {step_id} can never lead to {end}"
            before = reachable(start, {s: to for s, to in edges.items() if s != step_id}) - {step_id}
            for item in inside[step_id]["inputs"]:
                if item in producers and not producers[item] & before:
                    yield f"profile {name}: {step_id} needs {item}, which no earlier step produces"


def reachable_without(removed, doc, steps):
    left = {s: step for s, step in steps.items() if s != removed}
    edges = {s: next_steps(step, left, doc["flow_rules"]["end"]) for s, step in left.items()}
    return reachable(doc["flow_rules"]["start"], edges)


def check_core_rules(doc, steps):
    """The core rules that show in the structure. CR-01 is in check_steps."""
    phase_0 = {name for step_id in ("0.1", "0.2", "0.3") for name in steps[step_id]["outputs"]}
    unsigned = (phase_0 | {"lifecycle.yaml", "lifecycle-adoption.yaml"}) - set(doc["flow_rules"]["signed_files"])
    if unsigned:
        yield f"signed_files leaves out {sorted(unsigned)} (CR-02)"
    if set(doc["adoption"]["core_rules"]) != CORE_RULES:
        yield f"core_rules must be exactly {sorted(CORE_RULES)}"
    if steps["0.3"].get("gate_decided_by") != [HUMAN]:
        yield f"0.3: only {HUMAN} may sign off the Phase 0 files (CR-02)"

    beyond = {s for s in steps if phase_of(s) != "0"}
    if beyond & reachable_without("0.3", doc, steps):
        yield "work can start without passing 0.3 (CR-02)"
    inside = [steps] + [{s: steps[s] for s in steps if phase_of(s) in p["phases"]} for p in doc["adoption"]["profiles"].values()]
    for barrier, behind, rule in BARRIERS:
        for step_id in sorted(behind & set().union(*(reachable_without(barrier, doc, part) for part in inside))):
            yield f"{step_id} can be reached without passing {barrier} ({rule})"
    for step_id in sorted(s for s in MERGE_STEPS if steps[s].get("gate_decided_by") != [AUTOMATED]):
        yield f"{step_id}: only deterministic checks may allow a merge (CR-09)"
    apart = steps["2.3.2"]["roles"].get("lead") != steps["2.3.1"]["roles"].get("lead")
    if not apart or not all((steps["2.3.2"].get("isolation") or {}).get(key) for key in ("sees", "never_sees")):
        yield "2.3.2: the review must be isolated and not led by the author's role (CR-10)"
    if "Independent_Review" not in doc["system_prompts"]:
        yield "system_prompts has no Independent_Review for 2.3.2 (CR-10)"
    qa_policy = doc["artifact_templates"].get("qa_policy", {})
    protected = set(qa_policy.get("protected_paths") or [])
    if not PROTECTED <= protected or {path for path in protected if path.startswith("!")} - UNPROTECTED:
        yield "qa_policy must protect governance/, .github/ and the files that instruct agents (CR-09)"
    for name, keys in QA_KEYS.items():
        if not keys <= {key for key, value in (qa_policy.get(name) or {}).items() if str(value or "").strip()}:
            yield f"qa_policy.{name} must have {sorted(keys)} (CR-09)"
    for name in sorted(name for name in QA_VALUES if not qa_policy.get(name)):
        yield f"qa_policy.{name} is empty (CR-09)"
    if set(qa_policy.get("needs_human_operator") or []) != NEEDS_A_PERSON or qa_policy.get("switched_off") != {}:
        yield f"qa_policy must start with needs_human_operator {sorted(NEEDS_A_PERSON)} and nothing in switched_off (CR-09)"
    ways_back = {t["to"] for t in steps["2.4.1"].get("transitions", []) if t.get("gate") == "failed"}
    if not {*SPECIFICATION.values(), "2.3.1"} <= ways_back:
        yield "2.4.1: needs a way back for each kind of fault (CR-03)"
    if not {*SPECIFICATION, "gate_log.yaml"} <= set(steps["2.4.1"]["inputs"]):
        yield "2.4.1: needs gate_log.yaml and what the release is measured against (CR-03)"
    for step_id in sorted(s for s in ("2.3.3", "2.4.1") if "content_hashes" not in steps[s].get("exit_gate", "")):
        yield f"{step_id}: the gate does not compare content_hashes (CR-03)"
    if not any(t["to"] == "2.1.3" and t.get("gate") == "failed" for t in steps["2.3.1"].get("transitions", [])):
        yield "2.3.1: has no way back to a wrong specification"

    if not any(t["to"] == "3.2.2" and t.get("gate") == "any" for t in steps["3.2.1"].get("transitions", [])):
        yield "3.2.1: an incident must not wait for the gate"

    policy = doc["escalation_and_retry_policy"]
    if not policy.get("before_anything_else", {}).get("3.1.2"):
        yield "3.1.2 has no rule to roll back before anything else (CR-04)"
    breach = policy["failure_taxonomy"]["Class_D_Guardrail_Breach"]
    if breach.get("resume_authorized_by") != HUMAN or breach.get("retryable") is not False:
        yield f"only {HUMAN} may allow work to resume after a Class D breach (CR-05)"
    broken_main = policy["failure_taxonomy"].get("Class_E_Broken_Main", {})
    for name in sorted(name for name in BROKEN_MAIN_RULES if not broken_main.get(name)):
        yield f"Class_E_Broken_Main has no {name} (CR-11)"
    leaks = doc["flow_rules"].get("going_public") or {}
    checks = leaks.get("checks")
    three = isinstance(checks, list) and len(checks) == 3 == len({str(check).strip() for check in checks} - {""})
    if not three or not all(leaks.get(key) for key in LEAK_RULES):
        yield f"going_public needs three different checks and {sorted(LEAK_RULES)} (CR-12)"
    texts = {
        "shared_runtime_header": doc["system_prompts"].get("shared_runtime_header"),
        "human_in_the_loop_triggers": policy.get("human_in_the_loop_triggers"),
        "leaked_secret": policy["failure_taxonomy"].get("Class_E_Broken_Main", {}).get("leaked_secret"),
    }
    for name in sorted(name for name, text in texts.items() if "flow_rules.going_public" not in str(text)):
        yield f"{name} does not point to flow_rules.going_public (CR-12)"
    for role, prompt in doc["system_prompts"].items():
        if role != "shared_runtime_header" and "{{shared_runtime_header}}" not in prompt["template"]:
            yield f"system_prompts.{role} leaves out the rules for every agent"


def check_artifacts(doc, steps):
    always = set(doc["flow_rules"]["written_at_every_step"])
    external = set(doc["external_inputs"])
    produced, consumed = {}, set()
    for step_id, step in steps.items():
        for name in step["outputs"] + step.get("optional_outputs", []):
            produced.setdefault(name, []).append(step_id)
        consumed.update(step["inputs"] + step.get("optional_inputs", []))

    known = set(produced) | always
    for name in sorted(consumed - known - external):
        yield f"input {name} is neither produced by a step nor listed in external_inputs"
    for name in sorted(external - consumed):
        yield f"external input {name} is never used"
    for name in sorted(external & known):
        yield f"{name} is both an external input and an output"
    for name in sorted(known - consumed):
        yield f"output {name} is never used by any step"

    owners = {}
    for directory, entry in doc["artifact_layout"].items():
        for name in entry["holds"]:
            if name in owners:
                yield f"{name} is in more than one directory of artifact_layout"
            owners[name] = entry["owner"]
    for name in sorted(known - set(owners)):
        yield f"{name} has no directory in artifact_layout"
    for name in sorted(set(owners) - known):
        yield f"artifact_layout holds {name}, which no step produces"
    for name, step_ids in produced.items():
        for step_id in step_ids:
            if name in owners and owners[name] not in participants(steps[step_id]):
                yield f"{step_id}: produces {name}, but its owner {owners[name]} takes no part"

    described = {t["file"]: t["owner"] for t in doc["artifact_templates"].values()}
    for section in ("document_templates", "folder_templates"):
        described.update({name: entry["owner"] for name, entry in doc[section].items()})
    for name in sorted(known):
        if name.endswith((".yaml", ".md", "/")) and name not in described:
            yield f"{name} has no template"
    for name, owner in described.items():
        if name not in known:
            yield f"template {name} is for something no step produces"
        elif owners.get(name, owner) != owner:
            yield f"{name}: template owner {owner} differs from artifact_layout owner {owners[name]}"
    for name, template in doc["artifact_templates"].items():
        rows = [row for value in template.values() if isinstance(value, list) for row in value]
        if "cycle_id" not in template and not any("cycle_id" in row for row in rows if isinstance(row, dict)):
            yield f"template {name} has no cycle_id"
    for path in true_flags_in(doc["artifact_templates"]):
        yield f"template {path} starts as true, so a copy would claim something that has not happened"


def check_permissions(doc, steps):
    matrix = doc["artifact_templates"]["autonomy_matrix"]
    permissions = matrix["role_permissions"]
    agents = set(doc["roles"]) - {"Human_Operator"}
    if set(permissions) != agents:
        yield f"role_permissions covers {sorted(permissions)}, expected {sorted(agents)}"
    for directory, entry in doc["artifact_layout"].items():
        writers = {role for role, p in permissions.items() if directory in p["write_paths"]}
        expected = set() if entry.get("append_only") else {entry["owner"]}
        if writers != expected:
            yield f"{directory} should be writable by {sorted(expected)}, not {sorted(writers)}"
    for role, permission in permissions.items():
        for path in permission["write_paths"] + permission["append_paths"]:
            if path not in doc["artifact_layout"]:
                yield f"{role} may write to {path}, which is not in artifact_layout"
    deciders = {role for step in steps.values() for role in step.get("gate_decided_by") or []}
    for role, permission in permissions.items():
        can_record = "audit_logs/" in permission["append_paths"], "sign_gate" in permission["allowed_tools"]
        if role in deciders and not all(can_record):
            yield f"{role} decides gates but cannot record them"
        if role not in deciders and any(can_record):
            yield f"{role} decides no gate but could record one"
        for tool in sorted(RELEASE_TOOLS & set(permission["allowed_tools"])):
            if tool not in permission.get("needs_gate_log_approval", []):
                yield f"{role} may use {tool} without an approval"
    total = sum(p["budget_share"] for p in permissions.values())
    total += matrix["global_budget"]["contingency_reserve"]
    if total > 1 + 1e-9:
        yield f"budget shares and reserve add up to {total:.3f}, more than 1"


def check_policy(doc, steps):
    taxonomy = doc["escalation_and_retry_policy"]["failure_taxonomy"]
    ladder = taxonomy["Class_B_Gate_Failure"]["recovery_ladder"]
    routes = {
        "Class B routing": ladder["tier_3_exhausted"]["routing"],
        "Class C routing_on_cutoff": taxonomy["Class_C_Budget_Overrun"]["routing_on_cutoff"],
    }
    for name, table in routes.items():
        for step_id in steps:
            if matching_prefix(step_id, table) is None:
                yield f"{name} has no route for step {step_id}"
        for key in table:
            if not any(step_id == key or step_id.startswith(key + ".") for step_id in steps):
                yield f"{name} has a route for {key}, which matches no step"
    transient = taxonomy["Class_A_Transient"]
    if len(transient["backoff_seconds"]) != transient["max_retries"]:
        yield "Class A needs one backoff time per retry"
    if not taxonomy["Class_C_Budget_Overrun"].get("on_repeated_overrun"):
        yield "Class C has no end for a repeated overrun"


def named_sections(doc):
    """What the first part of a dotted name can stand for."""
    classes = doc["escalation_and_retry_policy"]["failure_taxonomy"]
    gate_failure = classes["Class_B_Gate_Failure"]
    attempts = {"Class_B_Gate_Failure": {**gate_failure, **gate_failure["recovery_ladder"]}}
    sections = {**classes, **attempts, **doc["artifact_templates"], **doc, "isolation": all_steps(doc)["2.3.2"].get("isolation")}
    return {name: section for name, section in sections.items() if isinstance(section, dict)}


def missing_names(sections, text):
    """Dotted names in a text that lead nowhere, also when only their first part is misspelled."""
    for name in DOTTED_NAME.findall(text):
        first, *rest = name.split(".")
        if rest[-1] in FILE_TYPES:
            continue
        place = sections.get(first)
        if place is None:
            meant = difflib.get_close_matches(first, sections, 1, 0.8)
            if not meant or rest[0] not in sections[meant[0]]:
                continue
        for part in rest:
            place = place.get(part) if isinstance(place, dict) else None
        if place is None:
            yield name


def check_references(doc, steps):
    known = set(steps)
    for phase in doc["lifecycle"]:
        known.update(sub["sub_phase_id"] for sub in phase.get("sub_phases", []))
    for step in steps.values():
        known.update(sub["id"] for sub in step.get("sub_steps", []))
    for section in ("roles", "routing_rubric", "escalation_and_retry_policy", "flow_rules", "backlog_policy", "branch_cleanup", "adoption", "review_standard", "improvement", "document_lifecycle", "lifecycle", "contexts", "system_prompts"):
        for path, text in strings_in(doc[section], section):
            for reference in STEP_REFERENCE.findall(text):
                if reference not in known:
                    yield f"{path} mentions step {reference}, which does not exist"
    sections = named_sections(doc)
    for path, text in strings_in(doc):
        for name in missing_names(sections, text):
            yield f"{path} mentions {name}, which does not exist"
    for step_id, names in GATES.items():
        gate = steps.get(step_id, {}).get("exit_gate", "")
        yield from (f"{step_id}: the gate does not ask for {name}" for name in names if name not in gate)
    triggers = " ".join(doc["escalation_and_retry_policy"]["human_in_the_loop_triggers"])
    yield from (f"human_in_the_loop_triggers does not name {name}" for name in ASKED if name not in triggers)
    templates = {template["file"]: template for template in doc["artifact_templates"].values()}
    for table in ("optional_keys", "open_maps", "may_be_null"):
        for file, keys in doc["flow_rules"][table].items():
            for key in keys:
                place = templates.get(file)
                for part in key.split("."):
                    place = place[0] if isinstance(place, list) and place else place
                    place = place.get(part) if isinstance(place, dict) else None
                if place is None:
                    yield f"flow_rules.{table} names {key}, which {file} does not have"
    for role in set(doc["roles"]) - {"Human_Operator"}:
        if role not in doc["system_prompts"]:
            yield f"role {role} has no system prompt"


def check_backlog(doc, steps):
    policy = doc["backlog_policy"]
    if set(policy.get("close") or {}) != CLOSE_REASONS:
        yield f"backlog_policy.close must have exactly {sorted(CLOSE_REASONS)}"
    for name in sorted(BACKLOG_RULES - {name for name, text in policy.items() if text}):
        yield f"backlog_policy has no {name}"
    for name in sorted(name for name, text in (policy.get("close") or {}).items() if not text):
        yield f"backlog_policy.close.{name} is empty"
    if doc["external_inputs"].get("open_issues", {}).get("trusted") is not False:
        yield "open_issues must not be trusted, because anybody can write one (CR-08)"
    for step_id in sorted(s for s in ISSUE_STEPS & set(steps) if "open_issues" not in steps[s].get("optional_inputs", [])):
        yield f"{step_id}: backlog_policy needs open_issues here"
    permissions = doc["artifact_templates"]["autonomy_matrix"]["role_permissions"]
    if {role for role, may in permissions.items() if "update_issues" in may["allowed_tools"]} != {"Planner"}:
        yield "only the Planner closes and opens issues, so only it has update_issues"


def check_branch_cleanup(doc, steps):
    for name in sorted(BRANCH_RULES - {name for name, rule in doc["branch_cleanup"].items() if rule}):
        yield f"branch_cleanup has no {name}"


def check_review_standard(doc, steps):
    standard = doc["review_standard"]
    for name in sorted(REVIEW_RULES - {name for name, rule in standard.items() if rule}):
        yield f"review_standard has no {name}"
    for name in sorted(REVIEW_AREAS - {name for name, text in (standard.get("areas") or {}).items() if text}):
        yield f"review_standard.areas has no {name}"
    finding = doc["artifact_templates"]["review_report"]["findings"][0]
    if set(finding["severity"].split(" | ")) != set(standard.get("severity") or {}):
        yield "review_report and review_standard.severity name different severities"
    if not {"guardrail_policy.yaml", "qa_policy.yaml"} <= set(steps["2.3.2"]["inputs"]):
        yield "2.3.2: the reviewer is not given guardrail_policy.yaml and qa_policy.yaml"
    prompt = doc["system_prompts"].get("Independent_Review", {}).get("template", "")
    for name in ("conduct", "areas", "severity"):
        if f"{{{{review_standard.{name}}}}}" not in prompt:
            yield f"system_prompts.Independent_Review is not given review_standard.{name}"


def check_improvement(doc, steps):
    rules = doc["improvement"]
    for name, parts in IMPROVEMENT_RULES.items():
        yield from (f"improvement.{name} has no {part}" for part in parts if rules.get(name) and not rules[name].get(part))
        if not rules.get(name):
            yield f"improvement has no {name}"
    contracts = doc["artifact_templates"]["tech_spec"]["contracts"] or [{}]
    method = contracts[0].get("verification_method") or ""
    if set(method.split(" | ")) != set(rules.get("verification_methods") or {}) - {"counts_only_if"}:
        yield "tech_spec and improvement.verification_methods name different methods"


def check_documents(doc, steps):
    rules, entry = doc["document_lifecycle"], doc["artifact_templates"]["document_plan"]["documents"][0]
    for name in sorted(DOCUMENT_RULES - {name for name, rule in rules.items() if rule}):
        yield f"document_lifecycle has no {name}"
    if set(entry["kind"].split(" | ")) != set(rules.get("kinds") or {}):
        yield "document_plan and document_lifecycle.kinds name different kinds"
    for key in ("reader_test", "ticket", "rests_on", "checked_at", "look_again_at"):
        if key not in entry or not any(key in text for _, text in strings_in(rules)):
            yield f"document_plan and document_lifecycle do not both have {key}"


def check_prompts(doc, steps):
    contexts, prompts = doc["contexts"], doc["system_prompts"]
    for name in sorted(CONTEXT_RULES - {name for name, text in contexts.items() if text}):
        yield f"contexts has no {name}"
    for name in CONTEXTS:
        if not contexts.get(name, {}).get("values"):
            yield f"contexts.{name} does not say which values there are"
    if [line.partition(": ")[0] for line in prompts["shared_runtime_header"].splitlines()[:len(CONTEXTS)]] != [
        contexts.get(name, {}).get("line") for name in CONTEXTS
    ]:
        yield f"the runtime's header must begin with the lines of contexts, in this order: {', '.join(CONTEXTS)}"
    if set(re.findall(r"role_permissions\[([^]]*)\]", str(prompts["shared_runtime_header"]))) != {"role.role_id"}:
        yield "the runtime's header must look up permissions by role.role_id, because Independent_Review has those of the Verifier"
    for role in sorted(set(prompts) - {"shared_runtime_header", "Independent_Review"}):
        protocol = prompts[role]["template"].partition("EXECUTION PROTOCOL:\n")[2].partition("\nREQUIRED OUTPUTS")[0].strip()
        if not protocol:
            yield f"system_prompts.{role} has no EXECUTION PROTOCOL"
        for line in filter(str.strip, protocol.splitlines()):
            opening, colon, _ = line.partition(": ")
            brackets = [text for text in re.findall(r"\(([^)]*)\)", opening) if re.search(r"\d\.\d", text)]
            if (line[:1].strip() and not colon and not line.endswith(":")) or not {step for text in brackets for step in text.split(", ")} <= set(steps):
                yield f"system_prompts.{role} must say where this applies, with a colon after it and ids of steps in brackets: {line[:60]}"


def check_lifecycle(doc):
    steps = all_steps(doc)
    problems = []
    for found in (
        check_steps(doc, steps),
        check_flow(doc, steps),
        check_core_rules(doc, steps),
        check_artifacts(doc, steps),
        check_permissions(doc, steps),
        check_policy(doc, steps),
        check_backlog(doc, steps),
        check_references(doc, steps),
        check_branch_cleanup(doc, steps),
        check_review_standard(doc, steps),
        check_improvement(doc, steps),
        check_documents(doc, steps),
        check_prompts(doc, steps),
    ):
        problems.extend(found)
    return problems


def check_layout(doc, overrides):
    layout = doc["artifact_layout"]
    for directory in overrides:
        if directory not in layout or directory == ROOT_FILES:
            yield f"layout_overrides cannot rename {directory}"
    final = {d: unicodedata.normalize("NFC", posixpath.normpath(overrides.get(d, d))) for d in layout if d != ROOT_FILES}
    for directory, path in final.items():
        parts = "".join(char for char in path.lower() if unicodedata.category(char)[0] != "M").split("/")
        if ".git" in parts or not all(PLAIN_NAME.fullmatch(part) for part in parts):
            yield f"layout_overrides puts {directory} at {path}, which is not a plain directory inside the project"
        for other, other_path in final.items():
            inside = f"{path}/".lower().startswith(f"{other_path}/".lower())  # some file systems ignore case
            separate = {layout[directory].get("append_only"), layout[other].get("append_only")} == {True, None}
            if inside and (separate or layout[directory]["owner"] != layout[other]["owner"]):
                yield f"layout_overrides puts {directory} inside {other}, which {layout[other]['owner']} owns"


def text_in(section, key):
    value = (section or {}).get(key)
    return value.strip() if isinstance(value, str) else ""


def check_adoption(doc, record):
    known = {"lifecycle", "project", "profile", "model_map", "automated_checks", "other_machines", "layout_overrides", "tailoring"}
    for key in sorted(set(record) - known):
        yield f"unknown key {key}"

    source, version = record.get("lifecycle"), doc["version"]
    if text_in(source, "version") != version:
        yield f"adoption record is for version {text_in(source, 'version')}, but this lifecycle is {version}"
    ref = text_in(source, "ref")
    if not COMMIT.fullmatch(ref) and ref not in {version, f"v{version}"}:
        yield f"lifecycle.ref must be the commit you copied, or the tag v{version}"
    for key in ("name", "human_operator"):
        if not text_in(record.get("project"), key):
            yield f"project.{key} is empty"
    if text_in(record.get("project"), "human_operator").lower() in {role.lower() for role in doc["roles"]}:
        yield "project.human_operator must name a person, not a role"

    levels, models = list(doc["routing_rubric"]["tiers"]), record.get("model_map")
    models = models if isinstance(models, dict) else {}
    if levels[-1] not in models:
        yield f"model_map needs a model for level {levels[-1]}"
    for level, chosen in models.items():
        effort = chosen.get("effort", "none") if isinstance(chosen, dict) else None
        if type(effort) not in (str, int, float) or not str(effort).strip() or not text_in(chosen, "model"):
            yield f"model_map has no model for level {level}, or an effort that is not a word or a number"
            continue
        if not (isinstance(level, str) and re.fullmatch(r"[A-Za-z0-9_-]+", level)) or [str(other).upper() for other in {*levels, *models}].count(level.upper()) > 1:
            yield f"model_map has a level '{level}' that is not one word of A-Z, a-z, 0-9, _ and - in quotes, or that differs from another only in upper and lower case"
        if "vendor" in chosen and not text_in(chosen, "vendor"):
            yield f"model_map has a vendor without a name in level {level}"
        for key in sorted(set(chosen) - {"model", "effort", "vendor", "above", "use_for"}):
            yield f"model_map has an unknown key {key} in level {level}"
        if level not in levels and (text_in(chosen, "above") not in levels[:-1] or not text_in(chosen, "use_for")):
            yield f"model_map has '{level}', which is not one of {', '.join(levels)}, without use_for or the one below {levels[-1]} that it is above"
    places = [text_in(models[level], "above") for level in models if level not in levels and isinstance(models[level], dict)]
    if any(place and places.count(place) > 1 for place in places):
        yield "model_map has two levels of its own above the same one"

    profile = doc["adoption"]["profiles"].get(str(record.get("profile")))
    if profile is None:
        yield f"profile '{record.get('profile')}' is not one of {sorted(doc['adoption']['profiles'])}"
    for step_id, step in all_steps(doc).items():
        needed = profile and (phase_of(step_id) in profile["phases"] or step_id in MERGE_STEPS | {"2.3.1"}) and AUTOMATED in step["gate_decided_by"]
        command = text_in(record.get("automated_checks"), step_id)
        if needed and (command in NO_CHECK or command.startswith("#")):
            yield f"automated_checks has no command for step {step_id}"

    yield from check_layout(doc, record.get("layout_overrides") or {})

    for number, machine in enumerate(record.get("other_machines") or [], start=1):
        for key in ("machine", "cost", "sent"):
            if not text_in(machine, key):
                yield f"other_machines entry {number} has no {key}, or one that is not text"

    for number, change in enumerate(record.get("tailoring") or [], start=1):
        for key in ("target", "change", "reason"):
            if not text_in(change, key):
                yield f"tailoring entry {number} has no {key}, or one that is not text"
        named = re.findall(r"cr-\d+", str(change.get("target")).lower())
        if named or "core_rules" in str(change.get("target")):
            yield f"tailoring entry {number} changes a core rule, which every project keeps"


class UniqueKeyLoader(SafeLoader):
    """YAML silently keeps the last of two equal keys. Refuse them instead."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=True)
            if not isinstance(key, Hashable):
                raise yaml.YAMLError(f"found unhashable key{key_node.start_mark}")
            if key in seen:
                raise yaml.YAMLError(f"key '{key}' appears twice{node.start_mark}")
            seen.add(key)
        return super().construct_mapping(node, deep)


def load(path):
    with open(path, encoding="utf-8") as handle:
        loader = UniqueKeyLoader(handle)
        try:
            return loader.get_single_data()
        finally:
            loader.dispose()


def problems_from(path, check):
    """Run a check on a file, and report a file that cannot be read as one more problem."""
    try:
        return list(check(load(path)))
    except (OSError, yaml.YAMLError) as error:
        return [f"{path}: {error}"]
    except (AttributeError, LookupError, TypeError, ValueError) as error:
        return [f"{path}: not laid out as expected ({type(error).__name__}: {error})"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lifecycle", nargs="?", default="lifecycle.yaml")
    parser.add_argument("--adoption", help="a project's lifecycle-adoption.yaml")
    args = parser.parse_args(argv)

    problems = problems_from(args.lifecycle, check_lifecycle)
    if args.adoption is not None and not problems:
        doc = load(args.lifecycle)
        problems = problems_from(args.adoption, lambda record: check_adoption(doc, record))

    for problem in problems:
        print(f"- {problem}")
    checked = args.lifecycle + (f" and {args.adoption}" if args.adoption is not None else "")
    print(f"{checked}: {len(problems)} problem(s)" if problems else f"{checked}: OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
