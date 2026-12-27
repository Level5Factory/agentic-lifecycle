---
id: components-guide
type: component
title: The guide in parts
description: How scripts/guide.py cuts lifecycle.yaml into parts, so that an agent gets only what its step, role and situation need.
tags: [guide, prompts, tokens]
links:
  - rel: depends-on
    to: concepts-lifecycle-file
  - rel: depends-on
    to: components-validator
verified:
  - by: openwiki/0.11.0
    at: 2026-12-27T18:04:04.264Z
sources:
  - id: openwiki-source-cc803c8036cd043e351c012e
    resource: repo://scripts/guide.py
  - id: openwiki-source-89ad49c12b7392d75f7efe80
    resource: repo://tests/test_guide.py
generated: { by: "coding-agent/openwiki-0.11.0", at: "2026-12-27T15:55:12.457Z" }
---

# The guide in parts

An agent at one step needs only a small part of [the lifecycle file](../concepts/lifecycle-file.md). [`scripts/guide.py`](../../scripts/guide.py) writes nearly all of the file once more as Markdown, in parts. Above each part stands a comment that says for whom it is, such as `<!-- prompt: stage=2.3.1 role=Builder -->`. Another tool, prompteng, reads these comments and puts the parts for an agent's place in front of its message. Using it is optional. The [README](../../README.md#only-what-a-step-needs) has the commands.

The script changes no rule. `lifecycle.yaml` stays the source, and the guide is made anew from it, with what a project hands in through the options below.

## Who gets which part

`write()` calls six functions, and each adds parts of one kind:

| Function | What it adds | Who gets it |
| --- | --- | --- |
| `everybody` | How to start, the rules for every agent, how to read a step, what holds before anything becomes public, and the list of failure classes | Every agent. Only the isolated reviewer does not get how to start |
| `roles` | The prompt of the role with its permissions, and apart from it the lines of its protocol for certain steps | The role: the prompt at every step, those lines only at theirs |
| `steps` | The step as it stands in the file, apart from `ends_by`, with who takes part, where its files go and which inputs are untrusted. Apart from it, what a role writes in `gate_log.yaml` there | Everybody at that step, and the last only the roles that write there |
| `rules` | Each rule that a step names, and those that apply there without being named | The steps in question |
| `failures` | What to do in each class of failure, and the route for the step | Whoever is in that situation |
| `forms` | The form of each file | Those who write it or decide on it |

The tables at the top hold what the script cannot work out by itself:

- `EVERYBODY` lists the flow rules that every agent gets.
- `ALSO` lists the steps where a rule applies although the step does not name it.
- `WORDS` has the word in a message that brings the rules of a section which nobody placed. So a new rule is not lost before somebody adds it to `ALSO`.
- `GATE_LOG` says who writes in `gate_log.yaml` besides those who decide the gate.
- `SESSIONS` says at which step a session with a prompt of its own works.

## What it takes over from a project

- `--adoption` puts the profile, the renamed folders and the changed rules of a project into the part for everybody. They go before all other rules, except the core rules.
- `--permissions` replaces the example permissions of `lifecycle.yaml` with those of the project's own `autonomy_matrix.yaml`.
- `--private` is for a project that nobody outside can read. The rule against leaks then comes only to the steps that need it and with words such as "publish".
- `--check` writes nothing, and exits with 1 if the guide no longer fits. A project runs it in CI with the same options as before.

The script stops with a message if one of the two files does not look like what it should be.

## When you change something

- `guide.py` imports from [the validator](validator.md), so both files have to be in the same folder.
- [`tests/test_guide.py`](../../tests/test_guide.py) runs on the real `lifecycle.yaml`. It goes through every step with every role there, and looks for text that got lost, that comes twice, or that a step names and does not get.
- [`templates/prompteng.toml`](../../templates/prompteng.toml) has the names of the four lines that say where an agent is, and the largest size of what it gets. A test holds both against the lifecycle.
