# What the tool that picks a model has to do

It is for any project that follows the public [agentic lifecycle](https://github.com/Level5Factory/agentic-lifecycle), whose `lifecycle.yaml` defines all steps, roles, failures and keys named here.

`route.py` and `test_route.py` beside this file are a working draft: take them over, change them, or write your own. They need PyYAML, and the tests also pytest and the lifecycle.yaml of commit ccb7ca12edca4489ed1a14f31ecfc701bb563340:

```sh
LIFECYCLE=/path/to/that/lifecycle.yaml python3 -m pytest test_route.py
```

## What it is for

The lifecycle says how hard each piece of work is, in two levels: `comprehension` for working out what to do, and `action` for doing it. Steps, issues and tickets all have both. A project's adoption record says which model and effort each level means. The tool answers one question: **which model and effort should do this step, for this role, these issues or tickets, and this failure?**

The rules are in lifecycle.yaml, version 4.0.0 or later. This file names the keys and does not repeat them, so if the two seem to differ, lifecycle.yaml is right.

| Key in lifecycle.yaml | What the tool takes from it |
| --- | --- |
| `routing_rubric.tiers` | The levels and their order |
| `routing_rubric.model_selection` | `models`, `effective_estimates`, `raised_by_task`, `one_conversation`, `two_conversations`, `deciders_at_least`, `deciders` |
| `lifecycle` | Each step's `roles`, `gate_decided_by` and `estimates` |
| `escalation_and_retry_policy.failure_taxonomy` | The names of the failures, `recovery_ladder` and `escalate_to` |
| `flow_rules.reaching_main` | At 2.3.1 and 2.3.3, whoever owns the changed files does the Builder's part |
| `contexts` | The names for stage, role, task and situation, and that a tool passes over a situation that it does not know, and says so |

From the project it reads `model_map`, `layout_overrides` and `tailoring` in `governance/lifecycle-adoption.yaml`, and the `estimates` of a ticket in `planning/dev_backlog.yaml`.

## Arguments

| Argument | What it is |
| --- | --- |
| `--stage`, `--role` | The step and the role. Both are needed |
| `--task` | A ticket that the step works on. Can be repeated: the highest of each part counts |
| `--levels C,A` | The same for an issue that has no ticket yet: the two levels that it shows, such as `H,M`. Can be repeated, also together with `--task` |
| `--situation` | The failure and the attempt, such as `Class_B_Gate_Failure.attempt_2` |
| `--failed` | `comprehension` or `action`. Needed only at `attempt_2` of a ticket that has two conversations |
| `--decides` | This agent decides something that `deciders` names and that the step does not show, such as what follows a failure, or it merges without a merge bot |
| `--json` | The answer for a program |
| `--claude-code FOLDER` | Write the agent files for Claude Code there. With `--check`, only say which ones are out of date |
| `--governance FOLDER` | Where the two files are, if not in `governance/` |

## Answers

There are three outcomes:

1. **Exit 0 with one or two conversations.** Two mean a plan first, and then a new conversation that carries it out.
2. **Exit 0 without a conversation.** Nothing is to be started, and `why` says what to do instead, for example go on to `tier_3_exhausted` because no model is above this one.
3. **Exit 2.** The question or a file is wrong, and the reason is on standard error. It never guesses a model. With `--check`, exit 1 means that agent files are out of date.

```
$ route.py --stage 2.3.1 --role Builder --levels H,L --json
{"conversations": [{"for": "comprehension", "level": "H", "model": "large", "effort": "high", "agent": "level-h"}, {"for": "action", "level": "L", "model": "small", "effort": "low", "agent": "level-l"}], "why": "these are the levels of the ticket; a plan first, and then a new conversation that carries it out"}
```

`for` is `comprehension`, `action` or `comprehension and action`. `effort` is null if the model has none. `agent` is the name of the agent file for that level.

It names a model, and does not say whether work may go on after a failure. That stays with `escalation_and_retry_policy`.

## What must hold

- **No vendor, no code host and no number of models is assumed.** The names of the levels, and the model and effort of each, come from the project's files. A project can add levels of its own, each with `above` and `use_for`.
- **Agent files for Claude Code are one output among possible others.** One file for each level in `model_map`, with `model` and `effort` in its header. The tool overwrites only files that it wrote itself.
- **The same question always gets the same answer,** in the same order and in a few lines, so that prompt caching keeps working. No times, no counters.
- **It asks no model and no network.** Python 3.10 and PyYAML are enough.
- **It says what it did not take into account,** such as an entry under `tailoring` that may change the level.
- A project uses it at a fixed version.

## Around it

- **A tool that hands issues to agents** shows the two levels of an issue when an agent takes it, and says so if one is missing. `backlog_policy.levels` says where they are: as labels, or in whatever way the platform has.
- **A review that starts by itself** gets the model and effort that this tool names for step 2.3.2 and the ticket.
- **Measuring:** what the runtime reports about a conversation goes into `run_with`, as `model_selection.measuring` says.
