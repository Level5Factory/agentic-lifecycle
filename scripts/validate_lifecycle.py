#!/usr/bin/env python3
"""Check that lifecycle.yaml is consistent, and that a project's adoption record fits it.

    python scripts/validate_lifecycle.py lifecycle.yaml
    python scripts/validate_lifecycle.py lifecycle.yaml --adoption lifecycle-adoption.yaml

Exits with 1 and lists every problem found. Needs Python 3.9+ and PyYAML.
"""

import argparse
import re
import sys

import yaml

AUTOMATED = "automated_check"
GATE_PARTICIPATION = {"reviewer", "approver", "validator", "monitor"}
REQUIRED_PHASES = {"0", "4"}
STEP_REFERENCE = re.compile(r"(?<![\w.])\d\.\d(?:\.\d){0,2}(?![\w.]*\d)")


def all_steps(lifecycle):
    steps = {}
    for phase in lifecycle["lifecycle"]:
        groups = [phase] + phase.get("sub_phases", [])
        for group in groups:
            for step in group.get("steps", []):
                if step["id"] in steps:
                    raise ValueError(f"step {step['id']} is defined twice")
                steps[step["id"]] = step
    return steps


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
    roles, kinds = set(doc["roles"]), set(doc["participation_types"])
    tiers = set(doc["routing_rubric"]["tiers"])
    for step_id, step in steps.items():
        taking_part = participants(step)
        for kind in set(step["roles"]) - kinds:
            yield f"{step_id}: unknown participation type '{kind}'"
        for name in set(taking_part) - roles:
            yield f"{step_id}: unknown role '{name}'"

        lead = step["roles"].get("lead")
        if not isinstance(lead, str):
            yield f"{step_id}: needs exactly one lead"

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


def check_flow(doc, steps):
    end = doc["flow_rules"]["end"]
    for step_id, step in steps.items():
        if not step.get("transitions"):
            yield f"{step_id}: has no transitions"
        for transition in step.get("transitions", []):
            if transition["to"] != end and transition["to"] not in steps:
                yield f"{step_id}: transition to unknown step {transition['to']}"

    known_phases = {phase["phase_id"] for phase in doc["lifecycle"]}
    produced_in = {name: set(known_phases) for name in doc["flow_rules"]["written_at_every_step"]}
    for step_id, step in steps.items():
        for name in step["outputs"] + step.get("optional_outputs", []):
            produced_in.setdefault(name, set()).add(phase_of(step_id))

    for name, profile in doc["adoption"]["profiles"].items():
        phases = set(profile["phases"])
        if phases - known_phases:
            yield f"profile {name}: unknown phases {sorted(phases - known_phases)}"
        if not REQUIRED_PHASES <= phases:
            yield f"profile {name}: must include phases {sorted(REQUIRED_PHASES)}"
        inside = {s: step for s, step in steps.items() if phase_of(s) in phases}
        edges = {
            s: [t["to"] for t in step.get("transitions", []) if t["to"] == end or t["to"] in inside]
            for s, step in inside.items()
        }
        seen = reachable(doc["flow_rules"]["start"], edges)
        for step_id in sorted(set(inside) - seen):
            yield f"profile {name}: step {step_id} can never be reached"
        for step_id in sorted(inside):
            if end not in reachable(step_id, edges):
                yield f"profile {name}: step {step_id} can never lead to {end}"

        replaced = profile.get("replaces_inputs", {})
        for step_id, step in inside.items():
            for item in step["inputs"]:
                item = replaced.get(item, item)
                if item in produced_in and not produced_in[item] & phases:
                    yield f"profile {name}: {step_id} needs {item}, which no included phase produces"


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
        if "cycle_id" not in template:
            yield f"template {name} has no cycle_id"
    for path in true_flags_in(doc["artifact_templates"]):
        yield f"template {path} starts as true, so a copy would claim something that has not happened"


def check_permissions(doc):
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


def check_references(doc, steps):
    known = set(steps)
    for phase in doc["lifecycle"]:
        known.update(sub["sub_phase_id"] for sub in phase.get("sub_phases", []))
    for step in steps.values():
        known.update(sub["id"] for sub in step.get("sub_steps", []))
    for section in ("roles", "escalation_and_retry_policy", "flow_rules", "adoption", "lifecycle", "system_prompts"):
        for path, text in strings_in(doc[section], section):
            for reference in STEP_REFERENCE.findall(text):
                if reference not in known:
                    yield f"{path} mentions step {reference}, which does not exist"
    for role in set(doc["roles"]) - {"Human_Operator"}:
        if role not in doc["system_prompts"]:
            yield f"role {role} has no system prompt"


def check_lifecycle(doc):
    steps = all_steps(doc)
    problems = []
    for found in (
        check_steps(doc, steps),
        check_flow(doc, steps),
        check_artifacts(doc, steps),
        check_permissions(doc),
        check_policy(doc, steps),
        check_references(doc, steps),
    ):
        problems.extend(found)
    return problems


def check_adoption(doc, record):
    source, project = record.get("lifecycle") or {}, record.get("project") or {}
    if source.get("version") != doc["version"]:
        yield f"adoption record is for version {source.get('version')}, but this lifecycle is {doc['version']}"
    if not source.get("ref"):
        yield "lifecycle.ref is empty: name the tag or commit you copied"
    for key in ("name", "human_operator"):
        if not project.get(key):
            yield f"project.{key} is empty"
    if record.get("profile") not in doc["adoption"]["profiles"]:
        yield f"profile '{record.get('profile')}' is not one of {sorted(doc['adoption']['profiles'])}"

    models = record.get("model_map") or {}
    for tier in sorted({t["model_tier"] for t in doc["routing_rubric"]["tiers"].values()}):
        if not models.get(tier):
            yield f"model_map has no model for '{tier}'"

    for directory in record.get("layout_overrides") or {}:
        if directory not in doc["artifact_layout"]:
            yield f"layout_overrides renames {directory}, which is not in artifact_layout"
    final = [(record.get("layout_overrides") or {}).get(d, d) for d in doc["artifact_layout"]]
    for directory in sorted({d for d in final if final.count(d) > 1}):
        yield f"layout_overrides gives {directory} to more than one owner's directory"

    for number, change in enumerate(record.get("tailoring") or [], start=1):
        for key in ("target", "change", "reason"):
            if not change.get(key):
                yield f"tailoring entry {number} has no {key}"
        if change.get("target") in doc["adoption"]["core_rules"]:
            yield f"tailoring entry {number} changes {change['target']}, a core rule that every project keeps"


def load(path):
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lifecycle", nargs="?", default="lifecycle.yaml")
    parser.add_argument("--adoption", help="a project's lifecycle-adoption.yaml")
    args = parser.parse_args(argv)

    doc = load(args.lifecycle)
    try:
        problems = check_lifecycle(doc)
    except KeyError as missing:
        sys.exit(f"{args.lifecycle}: {missing} is missing. This script checks lifecycle files from version 2.0.0 on.")
    if args.adoption:
        problems.extend(check_adoption(doc, load(args.adoption) or {}))

    for problem in problems:
        print(f"- {problem}")
    checked = args.lifecycle + (f" and {args.adoption}" if args.adoption else "")
    print(f"{checked}: {len(problems)} problem(s)" if problems else f"{checked}: OK (version {doc['version']})")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
