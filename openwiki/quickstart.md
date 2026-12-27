---
id: quickstart
type: guide
title: Quickstart
description: What this repository is, and which page or file answers which question.
tags: [start, overview]
links:
  - rel: relates-to
    to: concepts-lifecycle-file
verified:
  - by: openwiki/0.11.0
    at: 2026-12-27T17:40:02.361Z
sources:
  - id: openwiki-source-cfac8d9a1ab0ff13d5f9057b
    resource: repo://lifecycle.yaml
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
generated: { by: "coding-agent/openwiki-0.11.0", at: "2026-12-27T15:55:12.457Z" }
---

# Quickstart

This repository holds one lifecycle for projects in which AI agents do research, development and operations, and one person answers for them. The lifecycle is a single file, [`lifecycle.yaml`](../lifecycle.yaml). Projects copy it at a fixed version and follow it, with agents of any lab.

There is nothing to build and no service to run. Beside the rules there are two Python scripts: one checks the rules, the other cuts them into parts for an agent.

## If you want to use the lifecycle

Follow the five steps in the [README](../README.md#follow-it-in-your-project). You need no page of this wiki for that. If the version here ends in `-dev`, it is still being changed. Then take the one before it, and follow the README of that version instead. The [changelog](../CHANGELOG.md) says which commit it is. [Agent programs and models](../docs/agent-programs.md) helps with the settings of your agent program.

## If you want to understand it

| Question | Page |
| --- | --- |
| How do steps, roles, gates and profiles fit together? | [The lifecycle file](concepts/lifecycle-file.md) |
| How does a change get merged without a person, and what if main breaks? | [How a change reaches main](processes/change-to-main.md) |
| How do I give an agent only the rules it needs? | [The guide in parts](components/guide.md) |

## If you want to change it

| Question | Page |
| --- | --- |
| Where does a rule belong, and what has to change with it? | [Work on this repository](processes/work-on-this-repository.md) |
| What do the checks find, and what not? | [The validator](components/validator.md) |

To check a change:

```sh
pip install pyyaml pytest
python scripts/validate_lifecycle.py lifecycle.yaml
python -m pytest -q
```

## What is not there yet

The rules ask for a bot that merges, and a tool that lists the open issues would help with `backlog_policy`. Both exist only as descriptions: [the merge gate](../specs/merge-gate.md) and [the list of issues](../specs/issue-list.md). Until there is a bot, a person merges, and from the commit on that they name, a separate session does it by hand.

These pages explain. Where one of them differs from `lifecycle.yaml`, the file applies.
