---
id: processes-work-on-this-repository
type: process
title: Work on this repository
description: How the lifecycle itself is changed, tested, reviewed, recorded and released.
tags: [contributing, tests, records, versions]
links:
  - rel: depends-on
    to: components-validator
  - rel: depends-on
    to: processes-change-to-main
verified:
  - by: openwiki/0.11.0
    at: 2026-12-27T17:53:32.668Z
sources:
  - id: openwiki-source-cd9ba4e69e55e460553a85cc
    resource: repo://.github/workflows/checks.yml
  - id: openwiki-source-df6b122c1fbe7edcfc736971
    resource: repo://.github/workflows/code-scanning.yml
  - id: openwiki-source-4da3293eda4b985c138127a5
    resource: repo://.github/workflows/review-and-merge.yml
  - id: openwiki-source-a736b983c012f5103111ccde
    resource: repo://audit_logs/gate_log.yaml
  - id: openwiki-source-9c822946822325733cd4daf0
    resource: repo://improvement/README.md
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
  - id: openwiki-source-cc803c8036cd043e351c012e
    resource: repo://scripts/guide.py
  - id: openwiki-source-ed7f7179a13ceb9b0f408e1d
    resource: repo://scripts/validate_lifecycle.py
  - id: openwiki-source-351f4efd23d389187ba89f3d
    resource: repo://specs/issue-list.md
  - id: openwiki-source-15fc60937afc596b3a1efa26
    resource: repo://specs/merge-gate.md
  - id: openwiki-source-25ff928bd5b1e182c4ff36e7
    resource: repo://tests/test_any_agent.py
  - id: openwiki-source-137fef718732b81404391553
    resource: repo://tests/test_models_template.py
  - id: openwiki-source-a93a9a9625b372fe7efee960
    resource: repo://verification/reviews/4.0.0.yaml
  - id: openwiki-source-83ab7380103e2404b7182be8
    resource: repo://verification/reviews/4.1.0.yaml
generated: { by: "coding-agent/openwiki-0.11.0", at: "2026-12-27T15:55:12.457Z" }
---

# Work on this repository

`lifecycle.yaml` is the product here, and the rest helps to check it, to use it or to show how it came about. This page says what to look at for a change. The commands are in the [README](../../README.md#work-on-this-repository).

## Where things are

| Place | What it holds |
| --- | --- |
| [`lifecycle.yaml`](../../lifecycle.yaml) | The rules, see [The lifecycle file](../concepts/lifecycle-file.md) |
| [`README.md`](../../README.md) | How a project takes the lifecycle over |
| `scripts/` | [The validator](../components/validator.md) and [the guide in parts](../components/guide.md) |
| `templates/` | Files that a project copies and fills in |
| [`docs/agent-programs.md`](../../docs/agent-programs.md) | How four agent programs read the rules, and what was tried with them |
| [`docs/tool-costs.md`](../../docs/tool-costs.md) | What the scripts and tests cost, and how to measure it |
| `specs/` | Two tools that do not exist yet: the merge bot and a list of the issues to deal with |
| [`improvement/`](../../improvement/README.md) | How this repository looks regularly at its own work and at the state of the art, what is known, and which changes have to show that they help |
| `verification/reviews/`, `audit_logs/` | The records of past changes |

## Change a rule

1. State the rule once in `lifecycle.yaml`, and refer to it by name from other places. The validator finds names that lead nowhere.
2. Look for what belongs to it: the protocol of a role in `system_prompts`, the form of a file in `artifact_templates`, the README, a template, the specification of the merge gate, and the pages of this wiki that say something about it.
3. If the validator could have found the fault, add a check there and a case to its tests.
4. If the rule applies at steps that do not name it, add it to `ALSO` in `scripts/guide.py`.
5. Write into [`CHANGELOG.md`](../../CHANGELOG.md) what changes and what a project has to do when it upgrades.

## Tests

The tests run on the real files, not on small copies of them. So a change of a rule can break a test although no code changed. Then either the rule contradicts something, or the test names a sentence that is now different.

| File | What it protects |
| --- | --- |
| [`test_validate_lifecycle.py`](../../tests/test_validate_lifecycle.py) | Every check of the validator |
| [`test_adoption_check.py`](../../tests/test_adoption_check.py) | The commands with which a project checks its copy |
| [`test_guide.py`](../../tests/test_guide.py) | That each role gets what it needs at each step |
| [`test_models_template.py`](../../tests/test_models_template.py) | That `templates/models.toml` says the same as `lifecycle.yaml` |
| [`test_any_agent.py`](../../tests/test_any_agent.py) | That nothing a project copies names one of the known labs, programs or models, apart from the files in `protected_paths`, and that the text for agents of any lab is there |

## Review and merge

A pull request starts three workflows: the [checks](../../.github/workflows/checks.yml), a [code scan](../../.github/workflows/code-scanning.yml), and [review and merge](../../.github/workflows/review-and-merge.yml). They call workflows that the organization shares, so their steps are not in this repository. Every change needs a review that covers exactly its last commit, and green checks on that commit. The README has [the whole way](../../README.md#how-the-lifecycle-improves), also for the time when the workflow cannot merge.

The repository applies only a part of its own rules to itself. It has no adoption record and no phases. What it shares with [the way of a change in a project](change-to-main.md) are the isolated review, the fixed checks and the records.

Everything here is public. `flow_rules.going_public` asks for three checks before each push and each comment.

## Records

- `verification/reviews/` has a file for each version from 4.0.0 on. Each change to the lifecycle, the guide or the specification of the merge gate has a section there, with the verdicts of its rounds and what became of the findings. The files whose names begin with `pr-` are from before version 4.
- `audit_logs/gate_log.yaml` has the decisions on these changes. New ones go to the end, and none is edited. The last review of a change stands on its pull request, because an entry about it would alter the commit that the review covers. Its entry comes with a later change.

## This wiki

An agent writes the pages in `openwiki/` and corrects them, and nothing does that by itself. If you change something that a page describes, edit the page in the same change. The tool `wiki.py` then takes the page over with `wiki.py update`. It also remembers the lines that each statement rests on, and `wiki.py due` names the statements whose lines have changed. Run that after each change to a rule. Only the lines `title`, `description` and `license` at the top of `openwiki/index.md` are written by hand too. All other files in `openwiki/` come from the tool, and nobody edits them.

[Its guide](https://github.com/Level5Factory/common-agent-infrastructure-operations/blob/main/docs/documentation.md) and the tool itself are in `common-agent-infrastructure-operations`, which has the tools for all projects. The workflows above come from another repository, `agent-infrastructure-operations`.

## Versions

The version in `lifecycle.yaml` goes up by a major step if a project has to change its files or its way of working, by a minor step for additions it can ignore, and by a patch step for clearer words. While several changes are collected, the number ends in `-dev`. Projects use the version before until that is gone.
