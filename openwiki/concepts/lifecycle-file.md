---
id: concepts-lifecycle-file
type: concept
title: The lifecycle file
description: How lifecycle.yaml is built, and how its steps, roles, gates, profiles and failure classes fit together.
tags: [lifecycle, steps, roles, gates]
verified:
  - by: openwiki/0.11.0
    at: 2026-12-27T18:30:04.710Z
sources:
  - id: openwiki-source-cfac8d9a1ab0ff13d5f9057b
    resource: repo://lifecycle.yaml
generated: { by: "coding-agent/openwiki-0.11.0", at: "2026-12-27T15:55:12.457Z" }
---

# The lifecycle file

[`lifecycle.yaml`](../../lifecycle.yaml) is the product of this repository. It says how AI agents and one accountable person take a piece of work from an idea to a running service: who does what, what has to be true before the next step, and what happens if something fails. A project copies the file as it is and says in a record of its own what it does differently.

## The parts of the file

The headings in the file number them from 1 to 11:

| Part | What it answers |
| --- | --- |
| `roles`, `participation_types` | Who there is, and in which ways a role can take part in a step |
| `routing_rubric` | How hard the work is, in two levels, and which work needs a stronger model |
| `escalation_and_retry_policy` | What to do when something fails |
| `flow_rules`, `external_inputs`, `backlog_policy`, `branch_cleanup` | How to read the steps, what comes from outside, and what is worked on next |
| `adoption`, `review_standard`, `improvement` | What a project chooses and what it has to keep, how a review is done, and how decisions rest on evidence and the work gets better |
| `document_lifecycle` | How documents and reports are planned, checked, kept true and withdrawn. It applies once the adoption record names a file under `project.writing_standard` |
| `lifecycle` | The steps themselves |
| `artifact_layout` | Which folder belongs to which role |
| `artifact_templates`, `document_templates`, `folder_templates` | The form of each file that a step writes |
| `contexts` | The four lines that say where an agent is |
| `system_prompts` | What each role is told |

## Steps and gates

A step has an id such as `2.3.1`. The first digit is the phase: 0 for governance, 1 for research, 2 for development, 3 for operations and 4 for the retrospective.

Each step names exactly one **lead**, who does the work. It lists the files that go in and come out, two levels for how hard it is, an **exit gate** and the possible next steps. `gate_decided_by` says who decides the gate, and that is never the lead. Three kinds of decision exist:

- **Another role** reads the result and accepts or returns it.
- **A command** decides, written as `automated_check`. The project names the command in its adoption record, and no agent can turn its failure into a pass.
- **The person**, `Human_Operator`, decides at 0.3 alone. Elsewhere they are asked only for what `human_in_the_loop_triggers` lists.

The next steps are read from top to bottom, and the first that applies is taken. One marked `gate: failed` applies only after a failure, and one marked `gate: any` at once. Those that lead out of the project's profile are skipped, except between 2.3.1 and 2.3.3. One that leads back either uses up an attempt or says in `ends_by` what ends it, so that no work goes round for ever.

## Profiles

A project chooses one of five profiles, from `research` to `full`. All but `full` leave out whole phases, but none leaves out 0 or 4. Whatever the profile, a change to the main branch goes through 2.3.1 to 2.3.3. [How a change reaches main](../processes/change-to-main.md) has the two exceptions: records, and a commit that restores main.

A project can change a lot under `may_tailor`, such as budgets, models and folder names. It has to keep twelve core rules, `CR-01` to `CR-12`. The most important ones are that no lead decides its own gate, that the person signs the files that bind the agents, and that only fixed checks allow a merge.

## Signed files

Six files bind everybody: the goals, the guardrails, the limits for changes, the permissions, the adoption record and `lifecycle.yaml` itself. They change only through steps 0.1 to 0.3, where the person signs. Until that is done, the last signed version applies.

## When something fails

| Class | What happened | What follows |
| --- | --- | --- |
| A | A fault that goes away by itself, such as a lost connection | Up to three more tries, with a pause before each |
| B | A gate was not passed | Two more attempts, the second at a higher level. Then another role takes over. A failed rollout is rolled back instead |
| C | A budget is used up | The work is stopped. Depending on the step, it is made smaller, closed with its gaps stated, or given more budget. The checks before a release are never cut short |
| D | A hard guardrail was broken | All work stops until the person allows it to go on, except the monitoring, rollbacks and the restoring of main |
| E | The main branch is broken, or something private may be public | For a bad commit, the last good state is restored first and the fault is fixed afterwards. For a leak, the person is told at once, and nothing about it is written in public |

The classes B and C have a route for each step. The longest matching id wins, so a route for `2.3` holds for `2.3.1` as long as none names that step.

## Any agent can follow it

The file assumes no lab, no agent program and no code host. An agent has to read and write files and to run commands. A name of one program in the file is an example or a protected path. [Agent programs and models](../../docs/agent-programs.md) says what that means for four programs.

[The validator](../components/validator.md) checks that all of this fits together.
