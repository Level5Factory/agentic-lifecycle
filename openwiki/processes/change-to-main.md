---
id: processes-change-to-main
type: process
title: How a change reaches main
description: The way of a change through proof, isolated review, merge and a broken main, and which part of it exists today.
tags: [merge, review, main]
links:
  - rel: part-of
    to: concepts-lifecycle-file
verified:
  - by: openwiki/0.11.0
    at: 2026-12-27T18:30:04.710Z
sources:
  - id: openwiki-source-cfac8d9a1ab0ff13d5f9057b
    resource: repo://lifecycle.yaml
  - id: openwiki-source-15fc60937afc596b3a1efa26
    resource: repo://specs/merge-gate.md
generated: { by: "coding-agent/openwiki-0.11.0", at: "2026-12-27T15:55:12.457Z" }
---

# How a change reaches main

This is the part of [the lifecycle](../concepts/lifecycle-file.md) with the most rules, because agents write, review and merge here without a person. The idea: an agent can ask for a merge or block one, but only fixed checks allow it.

## The way of a change

1. **Implementation, 2.3.1.** The Builder writes the code and the tests. If the change has both, at least one test has to fail with the new code taken away. The tests also have to catch a share of small faults that a tool puts into the code.
2. **Independent review, 2.3.2.** A new session gets the change, the ticket, the specification and the rules, and in a project with `document_plan.yaml` also that file, what the documents concerned rest on, and the standard for writing. It never sees the author's reasoning. It covers the nine areas of `review_standard`, and only a finding with the severity `BLOCKING` holds up the change.
3. **Merge, 2.3.3.** Every check in `qa_policy.yaml` has to pass on the change as it would be on the current main. The file from the last settled commit counts, not the one in the change. Protected paths, too large a change and removed tests also need the person, unless the project has taken that out. A signed file, or one generated from it, always does.
4. **On main.** The checks run once more, except the two that need a change to look at. A commit about which nothing is open is **settled**, and only onto such a commit may the next change be merged.

A finding closes when a new review repeats its evidence on a changed commit and finds it gone, or when the person dismisses it. The author can dispute it, but not close it. One that says only that the change waits for the person is closed by nobody else.

**Records**, such as plans, logs and reports, need no ticket and no review, because the gate of the step that wrote them decides about them. They pass the checks of 2.3.3 like any other change. A file that is protected is never a record.

## When main breaks

`Class_E_Broken_Main` asks for the order: first restore, then repair. A restore is a new commit whose files are exactly those of the last settled one. It needs no review, no approval and no limit for its size. If it would take out a commit that somebody pushed around the gate, the person is told first and has time to answer. What went out with it is not lost. As a rule, each push is opened again as a change of its own and takes the usual way. `rework`, `leaked_secret` and `request_to_restore` name the exceptions, such as a secret in it.

A failed test counts only if it fails three times out of three and never on the last settled commit. If too much has to be restored, a limit in `qa_policy.yaml` stops all merging until the person allows it again. Only restores and changes to records go on.

## What exists today

The rules want a bot that checks and merges. **It is not built.** [`specs/merge-gate.md`](../../specs/merge-gate.md) describes it: eighteen checks, `MG-01` to `MG-18`, what it takes in and records, and examples that it has to get right. If the specification and `lifecycle.yaml` differ, `lifecycle.yaml` applies.

Until there is such a bot, `adoption.without_a_merge_bot` stands in for it. A session that neither wrote nor reviewed the change looks up each condition and merges only if all hold. CI runs the checks. Nothing enforces this, so an agent with write access could still go around it.

This starts with a commit that the person names, `merge_gate_start`. Before that, the person merges.

[Work on this repository](work-on-this-repository.md) says how changes are merged here.
