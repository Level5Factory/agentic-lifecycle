# Changelog

## 4.0.0-dev

Several changes are collected here, so that projects have to upgrade only once. Until `-dev` is gone from the number, use 3.0.0, at the commit that merged pull request 3. It is a major version because of the new core rule.

- **Three checks before anything becomes public** (`CR-12`, `flow_rules.going_public`), asked for by the maintainer. A program with private lists, the sender's own reading, and a new session, or another person, that looks only for leaks each have to pass, on files, commit messages, comments and everything else that people outside can read. A review comes too late for this, because it takes place after the push. A leak that may be out already is told to Human_Operator in private, and nothing public points to it, no record, ticket or review report either. Human_Operator is also asked when something private is to go out, or when one of the checks cannot run. The maintainer allows one exception, for what workflows post in a public repository from a model that was given nothing private: automatic reviews need only the program, and so does other text once Human_Operator trusts the program with it. If it finds something or cannot run, only the verdict of the review is posted. A reviewer who finds something private in a change that people outside can read writes only that it waits for Human_Operator, and tells the rest to the session that started the review. Such a finding is DISPUTED from the start, only that person closes it, and until then the change is a draft and its ticket BLOCKED. Main is not restored because of a leak alone unless Human_Operator orders it. A secret now has to be reported once a commit with it was pushed, no longer when it was only committed.
- **A rule for the backlog** (`backlog_policy`), asked for by the maintainer. A free agent finishes what is furthest along and then takes the next piece, without being asked. Issues come into the scope of a cycle, and at 4.2 the Planner goes through those that are new work, as far as the budget goes. An issue is closed at once when it is done, a duplicate, obsolete or not wanted, and the closing says why. A merge alone is no proof. A fault that is still there stays open, however old it is. Only Human_Operator decides against such a fault, or against what they or a member of the project asked for, and is asked, as one list in each retrospective, about those that the Planner would close, that nobody can repeat, or whose ticket they cancelled. They hear at once, and in private, of anything that may be a security problem or a leak, and in public the issue only says that it waits. The gate of 2.4.2 now asks that the issues of a release are closed, and a cycle no longer ends while issues are new work. A project can tailor the whole rule. `specs/issue-list.md` describes a tool that lists the issues to look at.
- **Names for what an agent is working on** (`contexts`): `stage`, `role`, `task` and `situation`, their values, and how they may change, so that tools can give an agent only the part of these rules that it needs. The runtime's header begins with one line for each, so `TASK` and `SITUATION` are new. In a role's protocol, a line that holds only at some steps names them in brackets before its colon. What holds at every step moved to the part about authority. A role takes part in a step in one way only.
- **A model for each kind of work** (`routing_rubric.model_selection`), asked for by the maintainer to save tokens. Issues now carry the two levels that steps and tickets had already, one for working out the concept and one for the implementation, and a ticket starts from those of its issue. A harder issue or ticket raises the level of the steps that work it out and judge it. If the concept is the harder part of a ticket, one conversation plans and another one implements, each at its own level. Whoever decides a gate, approves new settings for a check, decides about an escalated failure, or merges without a merge bot works at `H` or above, which costs more than before at some steps. The session that looks for leaks works at `M`. `model_map` in the adoption record now has a model and an effort for each level instead of a model for each of three tiers, so it fits any number of models from any vendor. The rubric no longer names tiers of models. `attempt_2` now goes to the next level that has another model or effort, and is skipped if there is none. And 2.3.3 is estimated at `M`, because its rules refer to several others. Tickets have a new optional key, `run_with`, so that a retrospective can compare what the models cost. `.claude/` now belongs to Governance. `templates/models.toml` and `templates/agent.md` are the settings with which `models.py`, a tool in another repository, names the model for a step.
- **A standard for reviews** (`review_standard`), asked for by the maintainer: impartial, honest, clinical, thorough and in detail. It names nine areas that every review reports on: correctness, corner cases, tests, quality, performance, security, secrecy, governance and improvements. A report also says what was not checked, so that a gap can be seen. The reviewer also gets `guardrail_policy.yaml`. What becomes of findings that do not block a merge is decided in each retrospective, with a reason for those that are not worth doing. The audit (4.1) counts faults that slipped through, wrong findings and cost. A change to how reviews are done is kept only if it finds at least as many known faults as before, on copies that never leave the machine.
- **A repair that failed is not repaired again.** If the first repair after a failed gate (Class B) is itself what fails, the next attempt makes the change simpler. In the reviews of this repository, most serious faults were in the repairs of the round before, and only a simpler rule ended that.
- **When a branch is deleted** (`branch_cleanup`): right after its change was merged, if nothing was added since and nothing uses it any more. All other branches stay, because work on them may be nowhere else, and Human_Operator is asked once about those without an open change. A project lists the branches to keep, and `*` keeps them all.
- **Smaller points that reviews had left open.** A change to the requirements, the specification or the blueprint merges only with a new pass of its own step, so an old and looser version cannot come back unnoticed. The log keeps the hashes of these files (`content_hashes`), because a squash merge leaves the commit of the branch behind. A criterion that failed at 2.4.1 can no longer be moved to a later release to get past it. One that was planned for a later release does not count yet. If the specification turns out to be wrong during the implementation, there is a direct way back to 2.1.3, and the ticket is blocked until then. A test that begins to fail now and then gets a ticket that the release waits for. A secret or a leak in an old log entry can be blanked out with the approval of Human_Operator. A late log entry names its evidence, and the audit looks at it. Steps 2.3.1 to 2.3.3 are never skipped, whatever the profile. In a security scan, only findings that main does not have count, because a scanner can learn of an old fault overnight. A reviewer leaves private details out of a proof that does not need them, and gives a reason instead of a proof for an improvement. A leak has its own trigger, and Human_Operator hears of every report that may be about a security problem, credible or not. A hotfix for a reported problem also has a way in without a running service, and the steps that look at issues get them as input. The receipt shows that a branch was merged. In a file that people outside can read, cost is a number of tokens. A ticket's `issues` names issues only, and the Planner fills in `run_with` at 2.3.4. The files that set up the CI of another code host are protected paths too. Four references now name the exact rule in Class E, and the exception for Class A at 3.1.2 stands in the rule itself. The validator reads a role's protocol to its end, and finds names of rules that do not exist, missing parts of Class E and of `qa_policy.yaml`, and directory names that a shell or a file system would read in another way.
- **Only what a step needs** (`scripts/guide.py`, `templates/prompteng.toml`). The script writes `lifecycle.yaml` in parts, each with the steps, roles and situations that it is for, and prompteng gives an agent the parts for its place, about a ninth of the text. README.md has the commands. Using it is optional.

To upgrade: list under `project.keep_branches` in the adoption record which branches are never deleted, before the first cleanup runs. Let your runtime fill in `runtime.task` and `runtime.situation`, or leave them empty, take the permissions for the header by `role.role_id`, and name the session that reviews at 2.3.2 `Independent_Review`. The roles that decide 2.1.2, 2.1.3 and 2.2.3 look through `functional_reqs.yaml`, `tech_spec.yaml` and `architecture_blueprint.md`, first as they are in production and then as they are on main, and enter each version that passes in `gate_log.yaml` with `content_hashes`. Let the command for 2.3.3 compare them. The parts of a directory name in `layout_overrides` can have only letters with their marks, digits and `. _ - @ +`. Let the command for 2.3.2 look for the areas in the review reports. They have new keys, and so has `lifecycle_patch_pr.yaml`. Copy the text for `CLAUDE.md` or `AGENTS.md` from the README again. Give the Planner the tool `update_issues` in `autonomy_matrix.yaml`, add `issues` to the tickets, and take words such as "Fixes" out of the text of open changes, because they close an issue on merge. A workflow whose only use for the permission to write to issues is that can do without it.

To upgrade `model_map`: replace the three names of tiers with levels, each with a `model` and an `effort`: `Fast / Flash` becomes `L`, `Standard / Balanced` becomes `M`, and `Frontier / Deep-Reasoning` becomes `H` and `MAX`. Give Governance the write path `.claude/` in `autonomy_matrix.yaml`. Add the lines about models from step 4 of README.md to the file that your agents read, copy `models.toml`, `agent.md` and `models.py` as step 1 there does, and fill them in as it says under "Which model does what". Make the labels, or what your platform has instead, and give the open issues theirs at the next retrospective. If your runtime works out `effective_estimates`, let it follow the new rule of that name: a ticket's levels take the place of the step's only at 2.3.1, and elsewhere they raise some steps and lower none. In each entry under `tailoring`, `target` has to be exactly the id of a step, in quotes, or a key with all those above it, such as `routing_rubric.model_selection.deciders_at_least`.

To upgrade a project that is public, or has a public part: write down what is private, outside the repository, and choose a program for the first check. Name further kinds of private information in `guardrail_policy.yaml` under `secrecy`, look once at what your workflows can print, stop bots that post what a model writes unless the three checks run first, or the program for what falls under the exception, and give your agents a private way to reach Human_Operator. `project.leak_check` in the adoption record says where all of this is, and the gate of 0.2 asks that the checks have run. Whoever starts a review also says whether people outside can read the change.

## 3.0.0 (2026-12-22)

Review and QA for every change, from a proposal by the maintainer. It is a major version because every change except to records now passes two more steps, and two steps have new ids.

- **Independent Review (2.3.2)** is new. A separate session attacks the change without seeing the author's reasoning. It can block a merge but not approve one, so fooling the reviewer is never enough to get a change in. Later rounds look at what changed since the last one and repeat the evidence of every open finding, because reviewing everything again each time never ends.
- **Merge (2.3.3)** is new. Deterministic checks decide, on the exact commit, using the policy already on main rather than the one in the change. "Could not check" stops a merge just as a failure does. Waiting for a person uses up no attempt. **Merging is automatic** when both steps are clean. For a change, a person is asked only about protected paths, too many lines, removed tests, disputes, and work that they stopped. They are also asked when merging is paused, somebody went around the gate, or a secret leaked. An approval holds only for the version that the person saw. Changes to this lifecycle merge in the same way now, as README.md says.
- Handoff & Blocker Resolution moved from 2.3.2 to **2.3.4**, and Real-Time Monitoring & Control from 2.3.3 to **2.3.5**, so that ids still follow the order of work. **Tests must prove themselves (2.3.1).** At least one fails without the change, and they catch mutations of it. The first alone is weak for new code, where a missing import is enough to fail.
- **`qa_policy.yaml`** is a new Phase 0 file, signed off with the others. It holds the checks, limits, protected paths and approvers. No check may load code from the records, which nobody reviews. The size cap leaves out tests, so that it does not discourage them, and tests have their own.
- **Class E, a broken main branch,** is new. Merges happen one at a time, and only onto a commit that is settled. If the next one is bad, main goes back to that settled commit, and everything that went out is opened again, each push as a change of its own. A person can order a push out at once, and its ticket is then blocked until they say how to go on. A ticket that is blocked, deferred or cancelled merges nothing but a revert of its work. The failure is confirmed three times on both commits first, so that a flaky test or an older fault rarely takes out good work. A revert on request passes the gate first in the queue, without the checks for coverage and the test audit if, apart from records, it is exactly what `git revert` gives. Two reverts for one ticket, or three in an hour, stop all merging until a person allows it. Those that the person asked for do not count.
- **A commit on main that did not go through the gate** is judged late by the same checks and a review. If it passes, for example after a good merge by hand, nothing happens to it. If only a person's approval is missing, it waits for that person. If a check fails or the review finds something `BLOCKING`, the person has time to sign for it before it is taken out and opened again as a change. Once settled, it gets an entry in `gate_log.yaml` as its receipt. Commits from before the gate started are left alone.
- **Every change to main takes this route**, whatever step it comes from. Records of work, such as plans and logs, skip the review, because the gate of the step that wrote them has decided on them. **A release holds only verified work.** Changes now reach main before 2.4.1, so 2.4.1 refuses a commit that is not settled or has unverified work of another release, and a release that is not alone on main gets a branch of its own. Work that is cancelled or ordered out after 2.4.1 still stops the release. A merge receipt, not `gate_log.yaml`, records a pass at 2.3.1 to 2.3.3. A log entry about a merge would need a merge of its own. Core rules CR-09, CR-10 and CR-11 are new. `adoption.without_a_merge_bot` says how to follow them before the merge bot exists. Clearer than in 2.0.0: which alerts wait for a rollout, when another release may start, and that approved changes to the lifecycle go under `tailoring` while `UPSTREAM` ones are only reported. A failed `STANDARD` criterion now becomes a `DEFERRED` ticket for the next cycle. Step 3.2.2 no longer needs `deployment_receipt.yaml`, because a rollout that failed may have left none.
- `specs/merge-gate.md` specifies the tool that is to enforce this.

New files: `qa_policy.yaml` and `review_report.yaml`. An adoption record needs commands for 2.3.4 and 2.3.5, and its commands for 2.3.2 and 2.3.3 now mean something else: replace them. The one for 2.3.1 now covers the proof of the tests. Write `qa_policy.yaml` while you pass 0.1 to 0.3 for the upgrade, copy the text for `CLAUDE.md` from the README again, and name a commit that passes all its checks as the one from which on the merge gate counts. In an older log, 2.3.2 and 2.3.3 mean the steps that are now 2.3.4 and 2.3.5.

## 2.0.0 (2026-12-22)

First refinement of the 1.0.0 baseline. It is a major version because field names and some rules changed. The 28 steps, their ids and names, and the five agent roles are the same.

### Rules that contradicted each other

- **Production rollback.** A failed rollout (3.1.2) went through two retries before the "immediate" rollback at the end of the recovery ladder. It now rolls back first and is never retried in production. A first release, which has nothing to roll back to, turns traffic off.
- **Verifier access.** The Verifier had to read `src/`, but `src/` was on its forbidden list and touching a forbidden path halts the pipeline. Permissions now separate reading from writing.
- **Production deployment.** The Builder leads the rollout but had only the `deploy_staging` tool. It now has `deploy_production`, usable only after Governance approves in `gate_log.yaml`.
- **Failed verification.** A rejected build went back to the lead of the failing step, which at 2.4.1 is the Verifier, who may not write code. It now goes to the role that owns the failing artifact.
- **Class D breaches.** One rule sent them to Governance and another to the person. Governance now contains the breach and only the Human Operator lets work resume. The evidence is saved before the workspace is rolled back. Only an unfinished rollout is ended first.
- **Interrupted rollouts.** A budget cutoff, a pause or a halt could leave a rollout half way. Whatever the reason, the release is now rolled back first.

### Approvals

- Templates came with approvals and results already set to `true`, so a copied template claimed sign-offs that had not happened. Results now start as not run.
- Approvals had no record of their own, and some sat in files written by the role being approved. The new `gate_log.yaml` is the only record of a gate decision.
- Every step now names who decides its gate, and it is never the lead. Before, five steps had only a lead, and the Builder co-signed its own architecture.
- The Human Operator is now a defined role and signs off the Phase 0 files, the lifecycle and the adoption record when they are new or changed. Before, agents could approve loosening their own guardrails.
- One agent could hold several roles and so approve its own work under another name. The lead and a deciding role of the same step must now be separate agents or sessions.
- A sign-off by the Human Operator counts only with evidence that an agent could not have made.
- Emergency hotfixes had no required verification. They now enter at 2.3.1 and pass 2.4.1 like any other change.
- Nothing tied the released code to the verified code. `vnv_report.yaml` now names the commit it verified, and staging and release check that they use that commit.
- Decommissioning a service now needs the Human Operator.
- One sign-off allows one cycle's budget unless the project sets `cycles_per_sign_off` higher. Before, agents could start a new cycle, with a new budget, by themselves.

### Missing routes

- `next_state` gave one route from every step but 3.2.2, so a No-Go decision still led to development, and a failed verification, a rolled-back release and remaining tickets had no route. `transitions` replaces it, and a transition applies only once the gate is decided. The exceptions are marked `gate: any`: an incident or a new request to a running service does not wait.
- The periodic retrospective could only be reached through an incident. It now also starts on a cadence, and at the end of a cycle in a project without operations.
- The lifecycle had no end. A cycle can now finish at `END`.
- Escalation and budget rules covered only some steps. They now cover all of them, including what to do when a tier is already `MAX` or when transient retries run out.
- Architecture (2.2.3) comes after ticket planning but could not send work back. It now returns to 2.2.1 when it needs work that no ticket covers.
- Continuous control steps (1.2.3, 2.3.3) were placed after the work they control. `runs_from` now starts them alongside it. Production monitoring (3.2.1) keeps running through incidents and later cycles until the service is retired.
- A failed verification can go back to the requirements or the specification, not only to the code.
- A hotfix had no critical criterion, so its fix was not checked at 2.4.1. All criteria of a ticket without a requirement now have to pass.
- The Builder could loosen the specification that its own hotfix is measured against. 2.4.1 now accepts only versions that passed 2.1.2 and 2.1.3.
- 2.4.1 asked for every critical criterion of the whole product, so the first of two releases could never pass. Now the requirements that a release delivers count, and what earlier releases delivered must not regress.
- A hotfix or small change is a release of its own, so it does not wait for the rest of the backlog.
- A project with a running service can take on new scope, a small change or a retirement at any time. The other releases of a cycle are built after the first.
- Nothing tied a release to what is in production, so one that was verified earlier could remove a later hotfix. Only one rollout runs at a time now, and a release must contain every change in production. It must not contain a change that caused a rollback, unless it also fixes or reverts it. If the commit has to change for this, 3.1.2 goes back to 2.3.1.
- A later cycle could replace the specification of a running service. The requirements, the specification and the blueprint now describe the whole product, and a service or a release is measured against the version in its own commit. Closed tickets stay in the backlog, but at 2.2.1 one counts only for a requirement that it delivered as it now stands.
- An unresolved event about one release no longer holds up another at 2.3.3, so a hotfix can pass, unless it is a Class D breach. A hotfix starts from the commit in production, so that it ships nothing else, or from the release that was rolled back if it repairs that one, together with what has reached production since.
- A path that opens without a gate is written to `gate_log.yaml` as `STARTED`, so that a later session finds it.
- A cycle with no research question goes straight to development, in every profile that has it.

### Artifacts that went nowhere

- `lifecycle_patch_pr.yaml` was written by the retrospective and never read by Phase 0. `maintenance_tickets.yaml` never reached the backlog, the knowledge archive was never consulted before new research, and handoff packets never reached the Builder. Each is now an input where it is needed.
- `external_inputs` lists the inputs that no step produces, and which of them are untrusted.
- `gate_log.yaml` and `control_actions.yaml` replace `historical_audit_logs` and `historical_velocity_failure_logs`. Tickets marked `BLOCKED` replace `blocker_flags`, and `deployment_receipt.yaml` replaces `active_production_state`.

### Fields that rules relied on but templates lacked

- Requirements have a `criticality`, because 2.4.1 passes on critical criteria.
- Tickets have a token and time cap, actual usage, a type, an `IMPLEMENTED` status between built and verified, and `DEFERRED` and `CANCELLED` for work that leaves a release. Hypotheses can be `UNPROVEN`.
- `tech_spec.yaml` has an error-rate limit and rollout stages, which 3.1.2 checks against.
- The ten markdown documents have required sections and the seven folders have required contents.

### Budgets and models

- Budget shares used 100% of the quota, which left nothing for the exceptions and tier promotions the policy allows. Each share is scaled by 0.9 to keep a 10% reserve.
- Operations have their own budget per window, because a service that runs for weeks would exhaust a 24-hour cycle budget.
- The rubric says which tier applies when the two dimensions differ. Ranges such as `M-H`, which a router cannot read, became the higher tier. The model defaults per role are gone, because every step has its own estimates.

### For adopting projects

- The `adoption` section has five profiles, eight core rules, what may be tailored, and a short path for small changes.
- `artifact_layout` gives each directory one owning role. The lifecycle and the adoption record live in `governance/`, and `.github/` belongs to Governance. The Builder still owns build and lint settings in the root, and Governance approves changes to those that a gate reads. The Verifier approves them if Governance made the change or leads the step.
- Every agent prompt now has a rule against following instructions found in fetched content.
- "Bijective" traceability became "bidirectional", which is what the rule describes.
- Added `templates/lifecycle-adoption.yaml`, `scripts/validate_lifecycle.py` with tests, and a feedback form.

### Renamed and newly required

| Where | 1.0.0 | 2.0.0 |
| --- | --- | --- |
| Every step | `next_state` | `transitions`, and `gate_decided_by` is new |
| Every step | `executor`, `enforcer`, `rescheduler`, `estimator`, `tester`, `auditor`, `contributors` | One of the seven `participation_types` |
| Every template | | `cycle_id`, in each entry of the two logs and the knowledge archive, and at the top of the others |
| Escalation policy | `routing_by_phase`, `repeated_overrun`, `model_promotion`, `effort_promotion`, keys such as `1.x` | `routing`, `on_repeated_overrun`, `promote_failed_dimension_by`, prefixes such as `1` |
| `gate_log.yaml` | | A new file |
| `autonomy_matrix.yaml` | `forbidden_paths` | `write_paths`, `append_paths`, `deny_read`, and `contingency_reserve`, `operations_budget`, `retrospective_cadence_days`, `cycles_per_sign_off`, `all_roles_deny_read` and `needs_gate_log_approval` are new. So are the tools `write_research`, `sign_gate` for Planner and Governance, `deploy_production`, `publish_release`, `retire_service` and `write_acceptance_tests` |
| `control_actions.yaml` | | `subject`, `resolved_by`, `resolved`, `resolution`, and the class `Class_A_Transient` |
| `knowledge_archive_entry.yaml` | One entry per file | A list of `entries` |
| `guardrail_policy.yaml` | | `fallback`, and at least one guardrail in each of the four categories |
| `research_backlog.yaml` | | `actual_tokens`, `actual_minutes` |
| `raw_corpus_index.yaml` | | `license_or_terms` |
| `hypothesis_registry.yaml` | | `evidence`, and the status `UNPROVEN` |
| `functional_reqs.yaml` | | `criticality` |
| `tech_spec.yaml` | | `max_error_rate_percent`, `rollout_plan` |
| `dev_backlog.yaml` | `traces_to_req` | `traces_to`, and `release_id`, `ticket_type`, `status_reason`, the caps and the actual usage are new |
| `artifact_manifest.yaml` | One ticket per file, `unit_tests_passed` | A list of `builds`, `unit_test_result`, and `release_id` is new |
| `vnv_report.yaml` | `gate_signoff` | `approval_ref`, and `verified_commit`, `release_id` and `failure_delta` are new |
| `deployment_receipt.yaml` | `canary_sla_passed`, `governance_release_approver` | `canary_result`, `approval_ref`, and `built_from_commit`, `previous_artifact_digest` and `rolled_back` are new |
| `dev_handoff_package.yaml`, `lifecycle_patch_pr.yaml` | `governance_signoff`, `governance_approved` | `approval_ref` |
| `lifecycle_patch_pr.yaml` | `target_files` | `target_file` on each update, and `scope`, `proposed_change`, `upstream_issue` and the type `FIX_PROCESS` are new |
| `anomaly_alerts.yaml` | | The trigger `rollout_rollback` |
| `maintenance_tickets.yaml` | | The disposition `MITIGATED_CLOSED`, and `post_mortem_ref` |

An artifact that lacks a key of its template now fails its gate, unless `flow_rules` lists the key in `optional_keys` or the map in `open_maps`. Step 1.2.1 compares at least three approaches unless the research charter says otherwise.

## 1.0.0

The original baseline, unchanged, is the first commit of this repository.
