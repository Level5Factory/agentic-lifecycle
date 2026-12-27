---
id: components-validator
type: component
title: The validator
description: What scripts/validate_lifecycle.py checks in the lifecycle and in a project's adoption record, how it is built, and what it cannot tell.
tags: [validator, checks]
links:
  - rel: depends-on
    to: concepts-lifecycle-file
verified:
  - by: openwiki/0.11.0
    at: 2026-12-27T18:03:12.398Z
sources:
  - id: openwiki-source-ed7f7179a13ceb9b0f408e1d
    resource: repo://scripts/validate_lifecycle.py
  - id: openwiki-source-4fc1a28c4ddca8f7590d63a1
    resource: repo://tests/test_validate_lifecycle.py
generated: { by: "coding-agent/openwiki-0.11.0", at: "2026-12-27T15:55:12.457Z" }
---

# The validator

[`scripts/validate_lifecycle.py`](../../scripts/validate_lifecycle.py) finds contradictions in [the lifecycle file](../concepts/lifecycle-file.md) that nobody would notice while reading. It has two uses:

```sh
python scripts/validate_lifecycle.py lifecycle.yaml
python scripts/validate_lifecycle.py lifecycle.yaml --adoption lifecycle-adoption.yaml
```

The first is for this repository. The second also checks the record of a project that follows the lifecycle, and runs as a part of [step 3 of the README](../../README.md#follow-it-in-your-project). The script lists every problem it finds, not only the first, and exits with 1 if there is one. It looks at the adoption record only once the lifecycle itself is sound.

## What it checks in the lifecycle

`check_lifecycle()` collects the problems of thirteen functions:

| Function | What it is about |
| --- | --- |
| `check_steps` | Each step has one lead, an exit gate, levels that exist, and somebody else than the lead who decides the gate |
| `check_flow` | In every profile, each step can be reached and can lead to the end, each input that a step produces was produced before, a failed gate leads back, except from 3.1.2 after a rollback, and each way back says what ends it |
| `check_core_rules` | The core rules that show in the structure, such as that nothing reaches a release without passing 2.4.1 |
| `check_artifacts` | Each file has a producer, a user, one folder, one owner and a template |
| `check_permissions` | Only the owner of a folder can write there, and only those who decide gates can record a decision |
| `check_policy` | Each step has a way out after repeated failures and after a budget is used up |
| `check_references` | Each step that a section with rules names with three numbers, such as 2.3.1, exists, and so does each dotted name in the file that begins like a section. The gate of a step names the rules that `GATES` lists for it, and a trigger for Human_Operator those in `ASKED` |
| `check_backlog`, `check_branch_cleanup`, `check_review_standard`, `check_improvement`, `check_documents`, `check_prompts` | Their sections are whole and fit the forms, prompts and permissions that belong to them, as far as a program can see that |

**Core rules** get the most attention. `BARRIERS` names three steps that nothing may go around. For each, the script takes the step out and looks whether what lies behind it can still be reached, in the whole flow and in each profile.

**Names in texts** are checked too. A name such as `flow_rules.reaching_main` has to lead to something. The script also notices one whose first part is slightly misspelled.

## What it checks in an adoption record

- The version is that of the lifecycle, and `ref` is a commit or the tag of that version. A branch is refused.
- A person is named, and not a role.
- The profile exists, `MAX` has a model, and every automated gate of the profile has a command. An empty one, a comment, `true`, `:` and `exit 0` do not count. Other commands that always succeed are not noticed. 2.3.1 to 2.3.3 need one in every profile.
- A renamed folder stays inside the project and does not end up in the folder of another role.
- Each entry under `other_machines` names the machine, what it may cost and what may be sent there.
- Each entry under `tailoring` has a target, a change and a reason, and none has a core rule as its target.

## What it cannot tell

It checks the structure. Whether a rule is a good one, or a reason under `tailoring` makes sense, only a person or [a review](../processes/change-to-main.md) can say. An entry under `tailoring` that breaks a core rule without naming it is not noticed either, so a person has to read them all. It also does not notice that somebody edited a copy of `lifecycle.yaml`. The commands in the README compare the copy with this repository for that.

## When you change something

- Write each new check as a generator that yields one sentence for each problem, and add it to `check_lifecycle()`.
- A file that cannot be read or is laid out in another way becomes a problem in the list, not a crash. A key that stands twice is refused, because YAML would silently keep the last one.
- [`tests/test_validate_lifecycle.py`](../../tests/test_validate_lifecycle.py) breaks one thing in the real `lifecycle.yaml` for each case, and expects the message for it. [`tests/test_adoption_check.py`](../../tests/test_adoption_check.py) runs the commands of the README on local repositories, with honest and dishonest records.
- [The guide](guide.md) uses functions from this file.
