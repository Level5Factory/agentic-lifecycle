#!/usr/bin/env python3
"""Say which model and effort a step of the lifecycle needs, or write an agent file for each level.

    route.py --stage 2.3.1 --role Builder --task TKT-014
    route.py --stage 2.2.1 --role Planner --levels H,M --levels L,L     # comprehension and action, as two issues show them
    route.py --stage 2.3.1 --role Builder --task TKT-014 --situation Class_B_Gate_Failure.attempt_2 --failed action
    route.py --stage 2.3.3 --role Governance --decides                  # merges without a merge bot
    route.py --claude-code .claude/agents                               # agent files for Claude Code
    route.py --claude-code .claude/agents --check                       # exit 1 if they are out of date

It names one conversation, or two for a ticket if working out what to do needs a higher level than doing it. It reads
lifecycle.yaml and lifecycle-adoption.yaml in governance/, and tickets in dev_backlog.yaml. The levels and their models are settings
there, and no vendor is assumed. It names a model, and does not say whether work may go on after a failure: that is in
escalation_and_retry_policy. It asks no model, and changes nothing but agent files that it wrote itself. The same
question always gets the same answer. If nothing is to be started, it says what to do instead. If the question or a file
is wrong, it says so and exits with 2. Needs Python 3.10+ and PyYAML.
"""

import argparse
import io
import json
import sys
from pathlib import Path

import yaml

THINK, DO = "comprehension", "action"
BOTH = f"{THINK} and {DO}"
NOT_AGENTS = {"Human_Operator", "automated_check"}
ACTS_AS = {("2.3.2", "Independent_Review"): "Verifier"}  # the name that contexts has for the session that reviews
OWN_FILES = ("2.3.1", "2.3.3")  # where any role does what is asked of the Builder, for its own files (flow_rules.reaching_main)
MARK = "<!-- Written by route.py. Change model_map in lifecycle-adoption.yaml instead. -->"
AGENT = """---
name: {agent}
description: Does one step of governance/lifecycle.yaml at level {level}. Start it when route.py names it. Its task needs the step, the role, the files to read, every rule that applies, and what to return.
{settings}
---
{mark}

You do one step of the lifecycle in one role, or one part of a step, and your task names both.

- Follow the rules in your task. If the step, your role, a file or a rule that you need is missing, stop and say which.
- If your task has a plan, follow it. If it cannot work, stop and say why instead of making another one.
- Keep to that role: write only where it may write, and never decide the gate of a step that you lead.
- Before you say that it is done, check it against the exit gate in your task, and say what you ran and what came out.
- Answer in a few lines: what you did, how you checked it, and what is open. Name files and lines instead of copying them.
"""


class NoAnswer(Exception):
    """What is wrong with the question or with a file."""


class NothingToStart(Exception):
    """What to do instead."""


def load(path):
    try:
        found = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError) as error:
        raise NoAnswer(f"{path}: {error}") from error
    if not isinstance(found, dict):
        raise NoAnswer(f"{path} is empty or not laid out as expected")
    return found


def find_step(doc, stage):
    for phase in doc["lifecycle"]:
        for group in [phase, *phase.get("sub_phases", [])]:
            for step in group.get("steps", []):
                if step["id"] == stage:
                    return step
    raise NoAnswer(f"{stage} is not a step of the lifecycle. A phase has no level of its own, so name one of its steps")


def ticket_levels(backlog, task):
    """The two levels of a ticket, comprehension first."""
    for ticket in load(backlog).get("tickets") or []:
        if isinstance(ticket, dict) and ticket.get("ticket_id") == task:
            estimates = ticket.get("estimates") or {}
            return [estimates.get(THINK), estimates.get(DO)]
    raise NoAnswer(f"{backlog} has no ticket {task}. For an issue, give the two levels that it shows with --levels")


def all_levels(doc, models):
    """From the lowest to the highest: those of the lifecycle, and each one of the project's own after the one it is above."""
    if not isinstance(models, dict):
        raise NoAnswer("lifecycle-adoption.yaml has no model_map with a model for each level")
    of_the_lifecycle, order = list(doc["routing_rubric"]["tiers"]), []
    for level in of_the_lifecycle:
        order += [level, *(own for own in models if own not in of_the_lifecycle and (models[own] or {}).get("above") == level)]
    if unknown := sorted(set(models) - set(order)):
        raise NoAnswer(f"model_map in lifecycle-adoption.yaml has {', '.join(unknown)}, which is not one of {', '.join(of_the_lifecycle)} and not above one")
    above = [models[own]["above"] for own in order if own not in of_the_lifecycle]
    if len({*above, of_the_lifecycle[-1]}) <= len(above) or len({level.lower() for level in order}) < len(order):
        raise NoAnswer(f"model_map in lifecycle-adoption.yaml has a level above {of_the_lifecycle[-1]}, two above the same one, or two names that differ only in capitals")
    return order


def model_for(models, order, level):
    """The model and effort of a level, or of the next higher one if the project left it out."""
    source = next((name for name in order[order.index(level):] if name in models), level)
    found = models.get(source)
    model, effort = (found.get("model"), found.get("effort", "none")) if isinstance(found, dict) else (None, None)
    if not isinstance(model, str) or type(effort) not in (str, int, float) or not model.strip() or not str(effort).strip():
        raise NoAnswer(f"model_map in lifecycle-adoption.yaml has no model for level {source}, or an effort that is not a word or a number")
    return {"model": model, "effort": found.get("effort"), "agent": f"level-{source.lower()}"}


def same(models, order, one, other):
    """Whether two levels have the same model and effort, and so count as one."""
    one, other = model_for(models, order, one), model_for(models, order, other)
    return (one["model"], one["effort"]) == (other["model"], other["effort"])


def raised(models, order, level):
    for higher in order[order.index(level) + 1:]:
        if not same(models, order, higher, level):
            return higher
    raise NothingToStart(f"Nothing in model_map is above level {level}. Skip attempt_2 and go to tier_3_exhausted")


def step_levels(doc, order, stage, tasks):
    """The two levels of a step as they stand for these issues or tickets, and the reasons."""
    own, raising = find_step(doc, stage)["estimates"], doc["routing_rubric"]["model_selection"]["raised_by_task"]
    levels = {THINK: own[THINK], DO: own[DO]}
    why = [f"{stage} is estimated at {own[THINK]} to work out and {own[DO]} to do"]
    counted = [THINK, DO] if stage in raising["by_either_level"] else [THINK] if stage in raising["by_comprehension"] else []
    for pair in tasks:
        if len(pair) != 2 or not set(pair) <= set(order):
            raise NoAnswer(f"An issue or ticket needs two levels, comprehension and action, each one of {', '.join(order)}")
    if not counted and not own.get("dynamic_per_ticket"):
        return levels, [*why, "the levels of issues and tickets do not count here"] if tasks else why
    if not tasks:
        return levels, [*why, "no issue or ticket was named, and a harder one can raise this"]
    highest = {part: max((pair[place] for pair in tasks), key=order.index) for place, part in enumerate((THINK, DO))}
    if own.get("dynamic_per_ticket"):
        return highest, ["these are the levels of the ticket"]
    levels[THINK] = max([own[THINK], *(highest[part] for part in counted)], key=order.index)
    if levels[THINK] != own[THINK]:
        why.append(f"what it works on takes {levels[THINK]}")
    return levels, why


def conversations(doc, models, stage, role, tasks=(), situation="", failed="", decides=False):
    """What to start for a step: one conversation or two, each with its level, model and effort, and the reasons.

    `tasks` has the two levels of each issue or ticket that the step works on, comprehension first."""
    step, order = find_step(doc, stage), all_levels(doc, models)
    if role in NOT_AGENTS:
        raise NothingToStart(f"{role} needs no model")
    role = ACTS_AS.get((stage, role), role)
    if role not in doc["roles"]:
        raise NoAnswer(f"{role} is not a role that the lifecycle has at {stage}. If your project added it, choose its level by the work")

    failure, _, rung = situation.partition(".")
    classes = doc["escalation_and_retry_policy"]["failure_taxonomy"]
    ladder = classes.get(failure, {}).get("recovery_ladder", {})
    known = not situation or (failure in classes and (rung in ladder or situation == failure))
    levels, why = step_levels(doc, order, stage, tasks)
    if not known:
        why.append(f"{situation} is not a situation of the lifecycle, so it was passed over")

    kinds = {name: kind for kind, names in step["roles"].items() for name in ([names] if isinstance(names, str) else names)}
    settles = known and (rung == "tier_3_exhausted" or role == classes.get(failure, {}).get("escalate_to"))
    if role not in kinds and not decides and not settles:
        if stage in OWN_FILES:
            kinds[role] = "lead"
        elif not situation or not known:
            raise NoAnswer(f"{role} takes no part in {stage}. If it decides about a failure there, add --decides")
    decides = decides or settles or role not in kinds or role in step["gate_decided_by"]
    promoted = known and ladder.get(rung, {}).get("promote_failed_dimension_by") and not decides

    highest, least = max(levels.values(), key=order.index), doc["routing_rubric"]["model_selection"]["deciders_at_least"]
    jobs = {BOTH: highest}
    if decides and order.index(highest) < order.index(least):
        jobs[BOTH] = least
        why.append(f"{role} decides something here, which takes at least {least}")
    split = step["estimates"].get("dynamic_per_ticket") and kinds.get(role) == "lead" and not decides and highest != levels[DO]
    if split and same(models, order, highest, levels[DO]):
        split = False
        why.append("one conversation, because model_map has the same for both levels")
    if split and promoted and not failed:
        raise NoAnswer("Say with --failed what was wrong: comprehension for the idea, action for carrying it out")
    if split:
        jobs = {DO: levels[DO]} if failed == DO else levels
        why.append("the plan stands" if failed == DO else "a plan first, and then a new conversation that carries it out")
    if promoted:
        what = failed if split else BOTH
        jobs[what] = raised(models, order, jobs[what])
        why.append(f"{rung} raises {what}")
    return [{"for": what, "level": level, **model_for(models, order, level)} for what, level in jobs.items()], "; ".join(why)


def tailored(record, stage):
    """What the project changed about these rules. It is only shown, because a program cannot tell what the words mean."""
    for one in record.get("tailoring") or []:
        target = str(one.get("target", ""))
        if target and (f"{stage}.".startswith(f"{target}.") or target.startswith((f"{stage}.", "routing_rubric", "escalation_and_retry_policy"))):
            yield f"; not taken into account, tailoring of {target}: {one.get('change')}"


def agent_files(doc, models, folder, check):
    """Write one agent file for each level, or say which ones differ."""
    wanted = {}
    order = all_levels(doc, models)
    for level in order:
        chosen = model_for(models, order, level)
        if level in models:
            settings = "\n".join(f"{key}: {json.dumps(chosen[key])}" for key in ("model", "effort") if chosen[key] is not None)
            wanted[folder / f"{chosen['agent']}.md"] = AGENT.format(agent=chosen["agent"], level=level, settings=settings, mark=MARK)
    present = {path: path.read_text(encoding="utf-8", errors="replace") if path.exists() else None for path in wanted}
    stale = [path for path in wanted if present[path] != wanted[path]]
    foreign = [str(path) for path in stale if present[path] is not None and MARK not in present[path]]
    if foreign:
        raise NoAnswer(f"somebody else wrote {', '.join(foreign)}. Move it first")
    for path in stale:
        if not check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(wanted[path], encoding="utf-8")
        print(f"{path}: {'out of date' if check else 'written'}")
    left = [path for path in sorted(folder.glob("level-*.md")) if path not in wanted and MARK in path.read_text(encoding="utf-8", errors="replace")]
    for path in left:
        print(f"{path}: its level has no model any more, so delete it")
    return 1 if check and (stale or left) else 0


def answer(args, doc, record):
    tasks = [pair.split(",") for pair in args.levels]
    folders = {"governance/": "governance/", "planning/": "planning/", **(record.get("layout_overrides") or {})}
    root = args.governance.resolve().parents[len(Path(folders["governance/"]).parts) - 1]
    own, raising = find_step(doc, args.stage)["estimates"], doc["routing_rubric"]["model_selection"]["raised_by_task"]
    if own.get("dynamic_per_ticket") or any(args.stage in named for named in raising.values()):
        tasks += [ticket_levels(root / folders["planning/"] / "dev_backlog.yaml", task) for task in args.task]
    try:
        found, why = conversations(doc, record.get("model_map"), args.stage, args.role, tasks, args.situation, args.failed, args.decides)
    except NothingToStart as instead:
        found, why = [], str(instead)
    return found, why + "".join(tailored(record, args.stage))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stage", help="the id of a step, such as 2.3.1")
    parser.add_argument("--role", help="a role of the lifecycle")
    parser.add_argument("--task", action="append", default=[], help="a ticket_id that the step works on; can be repeated")
    parser.add_argument("--levels", action="append", default=[], metavar="C,A", help="the comprehension and action that an issue shows, such as H,M; can be repeated")
    parser.add_argument("--situation", default="", help="what went wrong, such as Class_B_Gate_Failure.attempt_1")
    parser.add_argument("--failed", default="", choices=[THINK, DO], help="and whether the idea was wrong, or carrying it out")
    parser.add_argument("--decides", action="store_true", help="it decides something that model_selection.deciders names, such as what follows a failure")
    parser.add_argument("--json", action="store_true", help="answer in JSON, for a program")
    parser.add_argument("--claude-code", type=Path, metavar="FOLDER", help="write the agent files for Claude Code there")
    parser.add_argument("--check", action="store_true", help="with --claude-code: write nothing, and fail if they are out of date")
    parser.add_argument("--governance", type=Path, default=Path("governance"), help="the folder with the two files")
    args = parser.parse_args(argv)
    if not args.claude_code and not (args.stage and args.role):
        parser.error("name a --stage and a --role, or a folder for --claude-code")
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(errors="backslashreplace")  # the words of a tailoring entry may not fit the console
    try:
        doc, record = load(args.governance / "lifecycle.yaml"), load(args.governance / "lifecycle-adoption.yaml")
        if args.claude_code:
            return agent_files(doc, record.get("model_map"), args.claude_code, args.check)
        found, why = answer(args, doc, record)
    except NoAnswer as reason:
        print(reason, file=sys.stderr)
        return 2
    except OSError as error:
        print(error, file=sys.stderr)
        return 2
    except (AttributeError, KeyError, IndexError, TypeError, ValueError) as error:
        print(f"A file is not laid out as expected, or lifecycle.yaml is older than 4.0.0: {error!r}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"conversations": found, "why": why}))
        return 0
    for one in found:
        effort = f", effort {one['effort']}" if one["effort"] is not None else ""
        print(f"{one['for']}: {one['model']}{effort} (level {one['level']}, agent {one['agent']})")
    print(f"Why: {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
