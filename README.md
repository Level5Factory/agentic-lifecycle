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

1. **Copy the files** into `governance/` in your project. Set `REF` to a commit or version tag of this repository, so that later changes here never reach you by surprise.

   ```sh
   mkdir -p governance && cd governance
   REF=<commit or version tag>
   BASE=https://raw.githubusercontent.com/Level5Factory/agentic-lifecycle/$REF
   curl -fsSLO "$BASE/lifecycle.yaml"
   curl -fsSLO "$BASE/scripts/validate_lifecycle.py"
   curl -fsSLO "$BASE/templates/lifecycle-adoption.yaml"
   ```

2. **Fill in `lifecycle-adoption.yaml`**: the version you copied, the person who signs off, your profile, the real model behind each model tier, and the command that decides each automated gate.

   | Profile | Use it for | Phases |
   | --- | --- | --- |
   | `full` | A question to research, a system to build, and a service to run | 0, 1, 2, 3, 4 |
   | `research` | A study or feasibility question with no build | 0, 1, 4 |
   | `research_and_development` | A library, tool or paper with code that is released but not operated | 0, 1, 2, 4 |
   | `development` | A known problem to build, released but not operated | 0, 2, 4 |
   | `development_and_operations` | A known problem to build and run as a service | 0, 2, 3, 4 |

3. **Check it**, now and in CI. The script needs Python 3.10 or later and PyYAML. It finds an inconsistent lifecycle or an incomplete record. The comparison finds a copy that someone edited, which the script cannot.

   ```bash
   cd governance
   REF=$(sed -n 's/^  ref: "\([^"]*\)".*/\1/p' lifecycle-adoption.yaml)
   BASE=https://raw.githubusercontent.com/Level5Factory/agentic-lifecycle/$REF
   set -o pipefail
   curl -fsSL "$BASE/lifecycle.yaml" | cmp - lifecycle.yaml &&
     curl -fsSL "$BASE/scripts/validate_lifecycle.py" | cmp - validate_lifecycle.py &&
     python validate_lifecycle.py lifecycle.yaml --adoption lifecycle-adoption.yaml
   ```

   Neither can tell whether a reason under `tailoring` is a good one. A person has to read those.

4. **Tell your agents.** Put this in the file they read at the start of a session, such as `CLAUDE.md` or `AGENTS.md`:

   ```markdown
   This project follows governance/lifecycle.yaml with the profile in
   governance/lifecycle-adoption.yaml, which also lists tailored rules and renamed directories.
   Read `flow_rules`, `adoption.core_rules`, and `shared_runtime_header` and your role's entry
   in `system_prompts`. As `flow_rules.starting_work` says, check governance/control_actions.yaml
   for unresolved events before you act. Find the current step from the latest entries in
   audit_logs/gate_log.yaml, or start at 0.1 if there are none. Then read that step and the
   templates of its outputs. `artifact_layout` says where files go, and
   `escalation_and_retry_policy` says what to do when a gate fails.
   Keep to the role you were given, and never decide the gate of a step you lead.
   ```

5. **Start at step 0.1.** The first files are `alignment_manifest.yaml`, `guardrail_policy.yaml`, `qa_policy.yaml` and `autonomy_matrix.yaml`, and the Human Operator signs them off at step 0.3, together with `lifecycle.yaml` and your adoption record.

The numbers in the templates, such as budgets, latency targets and the 30-day retrospective cadence, are examples. Set your own at step 0.3.

### How a change gets merged

1. **The author proves the tests.** New tests must fail when the change is taken away, and must catch most small mutations of it (2.3.1).
2. **A stranger attacks it.** A new session gets the diff, the ticket and the rules, but none of the author's reasoning. It can block the change. It cannot approve it (2.3.2).
3. **Checks decide.** Build, tests, coverage, scans, size and protected paths must all pass on the exact commit. No agent can overrule them (2.3.3).
4. **The merge is automatic.** Nobody is asked, unless the change touches a protected path such as CI, lockfiles or the rules for agents, is too large, removes tests, or its review is disputed.
5. **Bad merges come out first.** If main breaks, the commit is reverted, and the ticket starts again with the failure log. After repeated reverts, merging stops until a person allows it (Class E in `failure_taxonomy`).

The limits are in `qa_policy.yaml`. What the merge bot has to check and do is specified in [`specs/merge-gate.md`](specs/merge-gate.md). It does not exist yet. Until it does, a separate agent session stands in for it, as `adoption.without_a_merge_bot` describes. That is a rule, not a barrier: an agent with write access could still ignore it.

### What you can change

`adoption.may_tailor` lists what is yours to set, and `adoption.core_rules` lists the eleven rules that every project keeps. Record any other change, with its reason, under `tailoring` in your adoption record.

Small changes do not need the whole development phase. When the work fits one ticket and touches no public interface or guardrail, `adoption.small_change` lets it go from step 2.1.1 straight to implementation. It is still verified before release.

## How the lifecycle improves

Step 4.2 of every cycle asks each project what went wrong. Faults in the lifecycle itself, rather than in the project, are marked `UPSTREAM`, and your Human Operator decides whether to report them here with the [feedback form](../../issues/new?template=lifecycle-feedback.yml). A refinement pass then:

1. Goes through the open feedback and the evidence in it.
2. Changes `lifecycle.yaml`, and the validator too if it should have caught the fault.
3. Records the change and its reason in [`CHANGELOG.md`](CHANGELOG.md), and raises the version.
4. Has the change reviewed in a separate session that sees only the diff, the request and the rules. The findings and what became of them go in [`verification/reviews`](verification/reviews), and the decision in [`audit_logs/gate_log.yaml`](audit_logs/gate_log.yaml).
5. Waits for the maintainer to merge it. Agents do not merge changes to the lifecycle.

| Version part | Raised when |
| --- | --- |
| Major | A project on the older version would have to change its files or its way of working |
| Minor | Something is added that projects can ignore |
| Patch | Wording is clearer and nothing else changes |

To upgrade a project, read the changelog from your version onward, copy the new `lifecycle.yaml` and `validate_lifecycle.py`, update the version and `ref` in your adoption record, and run the check. `lifecycle.yaml` and the adoption record are signed files, so pass steps 0.1 to 0.3 before you work under the new version.

## Work on this repository

```sh
pip install pyyaml pytest
python scripts/validate_lifecycle.py lifecycle.yaml
python -m pytest -q
```

The validator checks that every step can be reached and can end, that no lead decides its own gate, that some earlier step can produce every input and every output is listed as an input, that every failure has a route, and that each directory has one owner. It cannot judge whether a rule is a good one.
