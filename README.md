# Unified Agentic Lifecycle

[`lifecycle.yaml`](lifecycle.yaml) is one lifecycle for projects where AI agents do the research, the development and the project management. It defines who does each step, what goes in and comes out, who decides whether the step is finished, and what happens when it fails. Projects copy it at a fixed version and follow it.

```mermaid
flowchart LR
    P0["0 Governance<br/>goals, guardrails, budget"] --> P1["1 Research"]
    P0 --> P2["2 Development"]
    P1 -- "Go" --> P2
    P1 -- "No-Go" --> P4["4 Retrospective"]
    P2 --> P3["3 Operations"]
    P2 -- "not operated" --> P4
    P3 -- "fix or change" --> P2
    P3 -- "review due" --> P4
    P4 -- "next cycle" --> P0
    P0 -- "nothing new to build" --> P3
```

Five agent roles do the work: Governance, Planner, Researcher, Builder and Verifier. One person, the Human Operator, signs off the goals, guardrails, budget and the rules themselves, and answers the escalations that agents may not settle.

## Follow it in your project

Any agent can do this, whichever lab made its model and whichever program runs it, and one project can mix them. It needs to read and write files and to run commands, Git among them. Where the lifecycle asks for a new session, that is a conversation that knows nothing of the others. If your program cannot start one, you or a script do. [Agent programs and models](docs/agent-programs.md) says where Claude Code, Codex, Gemini CLI and OpenCode look for what this page asks for, and what we tried with agents of more than one lab.

1. **Copy the files** into `governance/` in your project. Set `REF` to a commit or version tag of this repository, so that later changes here never reach you by surprise. A version that ends in `-dev` is unfinished and still changes: take the one before it, and follow its README.

   ```sh
   mkdir -p governance && cd governance
   REF=<a commit on main, or a version tag>
   BASE=https://raw.githubusercontent.com/Level5Factory/agentic-lifecycle/$REF
   curl -fsSLO "$BASE/lifecycle.yaml"
   for f in lifecycle-adoption.yaml models.toml agent.md; do [ -e "$f" ] || curl -fsSLO "$BASE/templates/$f"; done
   curl -fsSLO https://raw.githubusercontent.com/Level5Factory/common-agent-infrastructure-operations/111bb05b59d04dca31cad6526502ed8442172b4c/tools/models.py
   ```

2. **Fill in `lifecycle-adoption.yaml`**: the version you copied, the person who signs off, your profile, the real model and effort behind each level ([values to start with, and how agents get their model](#which-model-does-what)), and the command that decides each automated gate.

   | Profile | Use it for | Phases |
   | --- | --- | --- |
   | `full` | A question to research, a system to build, and a service to run | 0, 1, 2, 3, 4 |
   | `research` | A study or feasibility question with no build | 0, 1, 4 |
   | `research_and_development` | A library, tool or paper with code that is released but not operated | 0, 1, 2, 4 |
   | `development` | A known problem to build, released but not operated | 0, 2, 4 |
   | `development_and_operations` | A known problem to build and run as a service | 0, 2, 3, 4 |

3. **Check it**, from the root of your project, now and in CI, or in whatever else runs your checks. This needs Git, Python 3.10 or later and PyYAML. It finds a copy that someone edited or that never was on `main` here, an inconsistent lifecycle, and an incomplete record. It runs the validator from this repository, not from yours. If it fails without a message, `ref` is not on `main`.

   ```bash
   SRC=$(mktemp -d)
   REF=$(sed -n "/^lifecycle:/,/^[^ #[:space:]]/s/^  ref: *[\"']\{0,1\}\([0-9A-Za-z][0-9A-Za-z.-]*\).*/\1/p" governance/lifecycle-adoption.yaml)
   git clone -q https://github.com/Level5Factory/agentic-lifecycle "$SRC" &&
     git -C "$SRC" merge-base --is-ancestor "$REF" origin/main &&
     git -C "$SRC" checkout -q --detach "$REF" &&
     diff -q --strip-trailing-cr "$SRC/lifecycle.yaml" governance/lifecycle.yaml &&
     python "$SRC/scripts/validate_lifecycle.py" governance/lifecycle.yaml --adoption governance/lifecycle-adoption.yaml
   ```

   It cannot tell whether a reason under `tailoring` is a good one. A person has to read those.

4. **Tell your agents.** Put this in `AGENTS.md`, which the programs of many labs read at the start of a session. If yours reads [another file](docs/agent-programs.md), let that one point to it. For Claude Code, also write a `CLAUDE.md` with the line `@AGENTS.md`. If it reads none, start each session with this text:

   ```markdown
   This project follows governance/lifecycle.yaml with the profile in
   governance/lifecycle-adoption.yaml, which also lists tailored rules and renamed directories.
   Read `flow_rules`, `adoption.core_rules`, `contexts`, and `shared_runtime_header` and your role's entry
   in `system_prompts`. As `flow_rules.starting_work` says, check governance/control_actions.yaml
   for unresolved events, and then find the current step. It is 0.1 if audit_logs/gate_log.yaml
   has no entries. Then read that step and the templates of its outputs. `artifact_layout` says
   where files go, and `escalation_and_retry_policy` says what to do when a gate fails.
   If you review at 2.3.2, read only what you were given. Without a merge bot, see `adoption.without_a_merge_bot`.
   Keep to the role you were given, and never decide the gate of a step you lead.
   Before you start an agent or a session for a step, also for your own next step, ask which model and effort it gets:
   `python3 governance/models.py STEP TICKET --role ROLE --settings governance/models.toml`. In place of TICKET, name
   every ticket that the step works on, with spaces between them, and for an issue without a ticket its two levels,
   such as H,M. If its own work failed before, add `--after` and the situation, such as Class_B_Gate_Failure.attempt_2,
   and `--failed` with the part that was wrong, comprehension or action. If one conversation did both parts although the
   answer named two, give the higher level twice, such as H,H, in place of TICKET. If it approves a change to the
   settings of a check, decides what follows a failure, or merges without a merge bot, add `--decides`. For a session
   that looks for leaks, STEP is leak_check, without a ticket or a role. The rules are in
   `routing_rubric.model_selection`. Never change the model of a conversation that is under way. An issue that you open
   shows its two levels.
   ```

5. **Start at step 0.1.** The first files are `alignment_manifest.yaml`, `guardrail_policy.yaml`, `qa_policy.yaml` and `autonomy_matrix.yaml`, and the Human Operator signs them off at step 0.3, together with `lifecycle.yaml` and your adoption record. Then let your CI run the commands in `qa_policy.yaml`, and name a commit on main that passes them all as the one from which on agents may merge (`flow_rules.merge_gate_start`). If you already have requirements, a specification or a design, take them through steps 2.1.2, 2.1.3 and 2.2.3 before your first release.

The numbers in the templates, such as budgets, latency targets and the 30-day retrospective cadence, are examples. Set your own at step 0.3.

### How a change gets merged

1. **The author proves the tests.** At least one fails without the change, and together they catch most small faults put into it (2.3.1).
2. **A stranger attacks it.** A new session gets the diff, the ticket and the rules, but none of the author's reasoning. It covers nine areas, from corner cases to secrecy (`review_standard`). It can block the change. It cannot approve it (2.3.2).
3. **Checks decide.** Build, tests, coverage, scans, size and protected paths must all pass on the exact commit. No agent can overrule them (2.3.3).
4. **The merge is automatic.** Nobody is asked, unless the change touches a protected path such as CI, lockfiles or the rules for agents, is too large, removes tests, its review is disputed, or you stopped its work before. If you want to be asked less, shorten `needs_human_operator` in `qa_policy.yaml`. What that costs stands beside it in `lifecycle.yaml` (`artifact_templates.qa_policy`). Signed files always need you.
5. **A broken main is restored first.** Then the ticket starts again with the failure log. After repeated failures, or if a commit that went around the gate needs your decision, merging stops until you have decided (`Class_E_Broken_Main`).

The limits are in `qa_policy.yaml`. Records of work, such as plans and logs, need no review, but pass the checks too.

What the merge bot has to check and do is specified in [`specs/merge-gate.md`](specs/merge-gate.md). Where that differs from `lifecycle.yaml`, `lifecycle.yaml` applies. The bot does not exist yet, so nothing enforces this. Until it does, agent sessions do its work from the commit on that you name as its start, as `adoption.without_a_merge_bot` describes: one reviews, one that neither wrote nor reviewed the change merges, and your CI runs the checks. Whoever blocks, defers or cancels a ticket turns its open change back into a draft.

### How the backlog is cleared

A free agent finishes what is furthest along and takes the next piece, without asking you. New work starts when nothing older can go on, or when you ask for it. Something has to start a session, though, so let one run on a schedule. Each cycle needs your signature, unless you raise `cycles_per_sign_off`.

The Planner closes an issue at once when it is done, a duplicate, obsolete or not wanted, and says why. At every retrospective they go through the issues that have no ticket and wait for nothing, as far as the budget goes. A fault that is still there is never closed to make the list shorter. Only you can decide against such a fault, or against something that you or a member of the project asked for. You are asked as one list in each retrospective, and only about those that the Planner would close, that nobody can repeat, or whose ticket you cancelled. Of anything that may be a security problem or a leak you hear at once and in private.

Branches are cleared too (`branch_cleanup`). One goes when its change is merged, nothing was added since and nothing uses it any more. This starts once you have listed the branches to keep (`project.keep_branches`). All others stay, and you are asked once about those that nobody works on.

The rule for issues is `backlog_policy`. [`specs/issue-list.md`](specs/issue-list.md) describes a tool that finds the issues to look at. It does not exist yet.

### How decisions rest on evidence

`improvement` in `lifecycle.yaml` has the rules. In short:

- Whatever a decision rests on is marked as `FACT`, `INFERENCE`, `ASSUMPTION` or `OPINION`. A fact names its source. An agent that decides a gate opens the source of the statement that matters most and tries to refute it.
- A choice that is costly to undo is compared with the strongest other way and with leaving things as they are.
- Each contract in `tech_spec.yaml` names how it is checked: with ordinary or property-based tests, a model of the design, or a proof.
- No research, experiment or tool starts without a cap and the result that would end it. Two tries in a row that bring nothing new mean another way, a question or the end. Every transition back says what ends it.
- The retrospective (4.2) looks first whether the earlier changes have helped, and takes back what did not, unless there is a reason to keep it. Then it looks for what others have found out about one or two questions on the project's list.

### How documents and reports stay true

`document_lifecycle` in `lifecycle.yaml` has the rules, from the idea for a document to its withdrawal. There is no new phase, step or role for it. It applies once your adoption record names a file that says how documents are written (`project.writing_standard`). From then on the Planner enters in `document_plan.yaml` each document that somebody who took no part in the work needs. Until then none of this applies to you.

| Stage | Who, and at which step | It ends when |
| --- | --- | --- |
| Plan | The Planner, with the scope of research (1.1.1), a small change (2.1.1), the tickets (2.2.1) or an incident (3.2.2) | Each document has a reader, what that reader can do with it, tasks that show this, the files that it rests on, and the tickets that write or change it |
| Write | The Builder in the ticket for what it describes (2.3.1), or whoever leads the step of a report (1.3.1, 2.4.2, 3.2.2). A paper is written at 1.3.1 or in a ticket | The author has tried the links and the examples, and compared each statement with its source |
| Check | A session that did not write it (2.3.2, or for a document among the records whoever decides the gate of its step, or of 4.2) | Whatever is new or changed, and a reader would act on, is true, what the ticket was to add is there, and the reader's tasks for it can be done with the document alone |
| Publish | The merge. Whatever appears at a place that is not the project's own, such as a paper or an article, waits for you, and you send it off or say who does | It is out, and the Planner has entered that (1.3.2, 2.4.2 or 4.2) |
| Keep true | The Builder in each ticket (2.3.1), and the Planner at each retrospective (4.2) | Each document that was due is right again, has a ticket, or is no longer needed |
| Correct or withdraw | The Builder in a ticket, or for a report or a paper whoever leads the step that wrote it. The Planner looks for what rests on it, and you ask the publisher of a paper or an article | The text is right again. A report or a paper also says at the top what was wrong, or since when it no longer holds |
| Measure | Governance (4.1) | The report has the wrong statements in a sample, questions that no document answered, documents that are due, and reports that nobody used |

In the words of a publisher, the Planner commissions, the Builder or the Researcher writes and edits, and the reviewer checks the facts and compares the text with your standard for writing. That standard is not part of the lifecycle: keep a file with your own, or a copy of one, in the project. No program that reads `document_plan.yaml` exists yet, so whoever looks compares `rests_on` with what changed.

### Which model does what

Every step, issue and ticket has two levels, `comprehension` for working out what to do and `action` for doing it, and each is `L`, `M`, `H` or `MAX`. So a strong model can think through a hard idea, and a small one can implement it if that part is simple. Whoever decides a gate gets at least `H`. The rules are in `routing_rubric.model_selection`.

A level says how hard the work is, not which model does it. Your adoption record says that, so it fits a vendor with one line of models as well as one with six, or a mix of several. Values to start with:

| Level | Four models | Three models | Two models | One model |
| --- | --- | --- | --- | --- |
| `L` | smallest | smallest | small | lowest effort |
| `M` | second | middle | small, more effort | low effort |
| `H` | third | largest | large | high effort |
| `MAX` | largest | largest, more effort | large, more effort | highest effort that still helps |

If two levels would get the same, leave out the lower one: two models without a setting for effort become `M` and `MAX`. If you want more than four, add your own. More models do not always cost less, though. There are [examples with the models of two labs](docs/agent-programs.md#models-to-start-with).

Nobody has shown yet what this saves in a real project, so measure it: `run_with` in the backlog records what did the work, and the retrospective compares what an accepted ticket cost.

**Issues** show their two levels where your platform has room for them. On GitHub, for example, these are labels: `for l in L M H MAX; do gh label create "comprehension: $l"; gh label create "action: $l"; done`

**Agents** get their model when they are started, and [`models.py`](https://github.com/Level5Factory/common-agent-infrastructure-operations/blob/111bb05b59d04dca31cad6526502ed8442172b4c/docs/models.md) says which one, from these rules and your record. It asks no model itself, and needs Python 3.11 or later and PyYAML. Put the name of your vendor, or of the program that starts your agents, into `governance/models.toml`, and try it from the root of your project:

```sh
python3 governance/models.py 2.3.1 H,M --role Builder --settings governance/models.toml
```

It cannot apply what you write under `tailoring`. So if that changes the levels of a step or of `leak_check`, the roles of a step, who decides its gate, or `deciders_at_least`, write that into `governance/models.toml` too, and say so in the entry, because the answers for that step show it as `not taken into account`.

If your agents start from files, take the `# ` off the last three lines of `governance/models.toml` and put your vendor's name there too, and the folder that [your agent program](docs/agent-programs.md#a-file-for-each-level) reads. Then `python3 governance/models.py --agents --settings governance/models.toml` writes a file for each level from `governance/agent.md`, and with `--check` it tells your CI which ones are out of date. The format depends on the program too. When you write `autonomy_matrix.yaml` at step 0.3, add that folder to the `write_paths` of Governance. A level with another `vendor` gets a file too, but it works only if that program can start the model. If it cannot, use the program of that vendor. A session there cannot choose its own model, but it can hand work to an agent that has another one, though never the review of its own change. Set the default for new sessions to `M`, or to `H` if they review or decide.

### Only what a step needs

The whole file takes about 39,000 tokens, and an agent at one step needs about an eighth of it. [`scripts/guide.py`](scripts/guide.py) writes the same text in parts, each with a note for which step, role and situation it is. [prompteng](https://github.com/Level5Factory/prompt-engineering) then puts the parts for an agent's place in front of its message. This is optional. After step 3, in the root of your project:

```sh
pip install pyyaml git+https://github.com/Level5Factory/prompt-engineering@2c56b0d507cd67c5aafd0b8e22580480c3615e2a # v0.1.0a1
[ -e prompteng.toml ] || cp "$SRC/templates/prompteng.toml" .
python "$SRC/scripts/guide.py" governance/lifecycle.yaml governance/lifecycle.md --adoption governance/lifecycle-adoption.yaml
prompteng split governance/lifecycle.md --name lifecycle
prompteng prepend -c stage=2.3.1 -c role=Builder -c task=TKT-007 --session ticket-7-builder-1 "Implement ticket 7."
prompteng prepend -c situation=Class_B_Gate_Failure.attempt_1 --session ticket-7-builder-1 "The tests failed: $(tail -c 50000 failure.log)"
```

- **Start each agent** in a session of its own with what the fifth command prints. The last one adds only what is new, so every new conversation needs a new name after `--session`, also one that goes on with the same ticket.
- **In the file that your agents read** (step 4), replace the lines from "Read `flow_rules`" to "when a gate fails" with: "The parts of the lifecycle for your step stand at the top of your message. Look up in governance/lifecycle.yaml what they name and do not show. If they are not there, read `flow_rules`, your step and your role in that file before you do anything, and `escalation_and_retry_policy` when a gate fails."
- **Options of `guide.py`:** once `autonomy_matrix.yaml` is signed, add `--permissions governance/autonomy_matrix.yaml`. In a project that nobody outside can read, add `--private`.
- **In CI**, run `guide.py` with the same options and `--check`, and then `prompteng split --check`.
- **`prompteng.toml`** says that the parts stand in `governance/prompts/`, which is protected like all of `governance/`. Add the file itself to `protected_paths` in `qa_policy.yaml`. If you had one before, copy the names under `[context]` into it, let `budget` be at least 60000, and protect the folder that `library` names there.

What the scripts cost in time, memory and text to read is in [`docs/tool-costs.md`](docs/tool-costs.md).

### Before anything becomes public

Others copy what is public, and Git keeps it, so a leak cannot be taken back. Before an agent pushes or posts anything that people outside the project can read, three checks look only for leaks: a program with your private lists, the agent's own reading, and a new session, or another person, that did not write it (`flow_rules.going_public`). There is one exception, for what a workflow posts in a public repository from a model that was given nothing private: the program is enough for automatic reviews, and for other text once you trust it with that. If something may be out already, the agent tells you in private and writes nothing about it in public.

Set this up at step 0.2: write the lists, keep them outside the repository, choose the program, and give your agents a private way to reach you. Until then they publish nothing. In a private project the rule applies to what leaves it, such as a package or an issue somewhere else. On the day it becomes public, its whole history, the old comments and the logs go out at once, so check them before.

### What you can change

`adoption.may_tailor` lists what is yours to set, and `adoption.core_rules` lists the twelve rules that every project keeps. Record any other change, with its reason, under `tailoring` in your adoption record.

Small changes do not need the whole development phase. When an approved specification and design already cover the area, and the work fits one ticket of at most medium effort and touches no public interface, guardrail or signed file, `adoption.small_change` lets it go from step 2.1.1 straight to implementation. It is still verified before release.

## How the lifecycle improves

The retrospective, step 4.2, asks each project what went wrong. Faults in the lifecycle itself, rather than in the project, are marked `UPSTREAM`, and your Human Operator decides whether to report them here with the [feedback form](../../issues/new?template=lifecycle-feedback.yml). A refinement pass then:

1. Goes through the open feedback and the evidence in it.
2. Changes `lifecycle.yaml`, and the validator too if it should have caught the fault.
3. Records the change and its reason in [`CHANGELOG.md`](CHANGELOG.md), and raises the version.
4. Has the change reviewed as `review_standard` says, in separate sessions that see only the diff, the request and the rules. The findings and what became of them go in [`verification/reviews`](verification/reviews), and the decision in [`audit_logs/gate_log.yaml`](audit_logs/gate_log.yaml).
5. Marks the pull request ready. The [workflow](.github/workflows/review-and-merge.yml) of this repository, which a project does not copy, then has it reviewed once more by a Claude model, and merges exactly the commit for which that review and every check have passed. Where it leaves such a change open, for example because GitHub had a fault, a session that neither wrote nor reviewed the change uses the command of [the shared set-up](https://github.com/Level5Factory/agent-infrastructure-operations#review-and-merge), which merges nothing else either. The maintainer asked for this on 2026-12-22, and on 2026-12-27 for every change, also to CI, lockfiles and rules for agents, and of any size. They can take it back at any time. It is no signature and replaces none: `lifecycle.yaml` is the product here, and becomes a signed file in a project that copies it. `CR-02` holds there, so a new version binds nobody before that project's Human Operator has signed it at step 0.3.

| Version part | Raised when |
| --- | --- |
| Major | A project on the older version would have to change its files or its way of working |
| Minor | Something is added that projects can ignore |
| Patch | Wording is clearer and nothing else changes |

Several changes can be collected under one new version, so that projects upgrade once. Its number ends in `-dev` until the last of them is on `main`.

To upgrade a project, read the changelog from your version onward, copy the new `lifecycle.yaml`, update the version and `ref` in your adoption record, and run the check. `lifecycle.yaml` and the adoption record are signed files, so pass steps 0.1 to 0.3 before you work under the new version.

This repository also looks at its own work and at the state of the art every week. [`improvement/README.md`](improvement/README.md) says how, and [`improvement/evidence.yaml`](improvement/evidence.yaml) has what the rules in `improvement` rest on, and what is known about documents.

## Work on this repository

This repository is public, so `flow_rules.going_public` applies to every push and every comment here. The [wiki](openwiki/quickstart.md) explains how the files are built and what belongs together.

```sh
pip install pyyaml pytest
python scripts/validate_lifecycle.py lifecycle.yaml
python -m pytest -q
```

The validator checks that every step can be reached and can end, that no lead decides its own gate, that every transition back says what ends it, that some earlier step can produce every input and every output is listed as an input, that every failure has a route, and that each directory has one owner. It cannot judge whether a rule is a good one.

## License

Use these files under the [MIT license](LICENSE-MIT) or the [Apache License 2.0](LICENSE-APACHE), whichever you prefer.
