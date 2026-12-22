# Merge gate specification

What a tool has to check, take in, record and do so that the merge rules in [`lifecycle.yaml`](../lifecycle.yaml) hold without GitHub branch protection. The rules are in steps 2.3.1 to 2.3.5, in `Class_E_Broken_Main`, in `flow_rules` and in the `qa_policy` template. If this file and the lifecycle differ, the lifecycle applies.

**Status: draft 6. Nothing here is built yet, so nothing enforces it.** Five reviews have gone through it, and each found faults. More of them will only show when the tool is built and the examples in section 11 are run. Section 13 lists what is known to be open. It is meant to become a pack for Agent Verifier. It assumes no format for rule files or findings.

## 1. The idea

At any time one commit on main is the **settled** commit: the newest one about which nothing is open. The design rests on three rules:

1. The bot merges only when the newest commit on main is the settled one. So a merge never builds on something unknown.
2. It merges one change at a time, and settles it before the next.
3. Every commit on main after the settled one goes through one and the same procedure (section 8), whoever put it there. It ends in one of three ways: the commit is settled, it waits for a person, or the bot restores the files of the settled commit.

A restore adds a commit with exactly the files of the settled one, so it never has a conflict.

## 2. Parts

| Part | What it does | What it never does |
| --- | --- | --- |
| Checks | Read a change, the policy and the evidence, and give one result each | Change anything |
| Audit | Compares main with the settled commit, and reports | Change anything |
| Bot | Starts reviews, runs the checks and the audit, then merges, settles, restores, reopens or pauses | Decide or change a result |
| Hooks | Refuse, in an agent's session, the commands that go around the gate | Count as evidence |

Because the checks change nothing, an author can run them before asking for a merge.

## 3. What a run takes in

| Name | Meaning |
| --- | --- |
| `request` | A pull request into main from a branch of the same repository. Marking it ready for review asks for the merge, and a draft asks for nothing. One from a fork is left to a person. It names its ticket. A change to records only needs none, and any other change without a ticket names the step that asked for it |
| `head` | The newest commit of that pull request when the run starts |
| `base` | The settled commit, which has to be the newest on main |
| `candidate` | `head` merged into `base`, built by the bot. Checks that run code run it on this, so the branch need not be updated when main moves |
| `policy` | `qa_policy.yaml` from `base`, never from the change |
| `task` | The title and acceptance criteria of the ticket in `dev_backlog.yaml`, and the requirements and specification it traces to. For a change without a ticket, the gate and outputs of the step it names. They come from `base`, or from `head` if `base` does not have the ticket yet |
| `reports` | All review reports for this ticket, for this pull request, or for any commit between `base` and `head`. They come from `state`. The copies in the change are for readers, so changing or deleting one has no effect |
| `approvals` | The signatures of the people in `human_approvers` (section 6) |
| `state` | What the bot keeps outside the repository: the settled commit and its results, pauses, restores and reverts, review reports, disputes, approvals it has seen, faults that the tests did not catch, tries, what a person was told and when, follow-ups that are still to be done, and every commit that it has seen as the newest on main |

Each command in the policy also writes a report that a program can read. The pack says which formats it reads, and for which kinds of file. If a report is missing, the result is `COULD_NOT_CHECK`.

| Command | Its report has |
| --- | --- |
| `tests` | Every test with its full name and result, skipped ones included |
| `secrets`, `security`, `lint_and_format`, `build_and_types` | Every finding with its rule, file and line |
| `diff_coverage` | For each file, the lines that ran and the lines that could have run |
| `test_audit` | The result of each test without the code change, and for each mutation its place and whether a test caught it |

Every run and every review session starts in a new environment. It has no key of the bot, no secrets and no token that can write. Nothing is carried over from another run, except a cache of dependencies that it can only read. It reaches no network except to fetch dependencies and, for a review session, its model. Something outside the environment adds the credentials for that.

The bot has three settings of its own, outside the repository: a private way to reach a person, the time limit for one command, or for one fault in `test_audit` (30 minutes unless set), and the longest time between two runs (60 minutes unless set).

## 4. Results

| Result | When | What follows |
| --- | --- | --- |
| `PASS` | The check ran and its condition holds | Goes on |
| `FAIL` | The check ran and its condition does not hold | No merge. It is not run again on the same candidate in the hope of a pass |
| `COULD_NOT_CHECK` | An input is missing or unreadable, a tool is missing, crashed or ran out of time, or the output makes no sense | No merge. The bot retries as `Class_A_Transient` in the lifecycle says, then once an hour, and tells a person the first time |

- A change can merge only if every check that applies gives `PASS`. A check that gave no result is `COULD_NOT_CHECK`.
- A crash of the tool itself must also read as `COULD_NOT_CHECK`. The three results need different exit codes, and none of them may be a shell's own error code.
- Each result names the check, `head`, `base`, the digest of the policy, and the tool with its version. A `FAIL` also has the file, the line and the reason.
- Before the bot signs or publishes anything, it blanks out secrets. For MG-08 it publishes only that there is a finding, and gives the place to a person directly.

## 5. Checks

"Approval" names the reason for which a person can approve `head`, so that the condition holds all the same. No approval helps against `COULD_NOT_CHECK`.

| Id | Check | `PASS` when | Settings in the policy | Approval |
| --- | --- | --- | --- | --- |
| MG-01 | Policy | The policy in `candidate` parses, has every key of the template in the `lifecycle.yaml` beside it, and holds no placeholder | | None |
| MG-02 | Not stopped | No person has refused `head`. No pause is open and `control_actions.yaml` on `base` has no unresolved `Class_D` event, or only `record_paths` change. Such an event is resolved only with a `resume` tag that names it | | None |
| MG-03 | Merges cleanly | `head` merges into `base` without a conflict | | None |
| MG-04 | Build and types | The command exits 0, with warnings treated as errors | `checks.build_and_types` | None |
| MG-05 | Tests | The command exits 0, at least one test ran, and none failed | `checks.tests` | None |
| MG-06 | Tests kept | Every test that ran on `base` also ran on `candidate`: none is gone, none is newly skipped | `checks.tests` | `tests-removed` |
| MG-07 | Lint and format | The command exits 0 in check mode and changes no file | `checks.lint_and_format` | None |
| MG-08 | Secrets | No finding in any commit from `base` to `head`, even if a later commit removes it | `checks.secrets` | None |
| MG-09 | Security | No finding on `candidate` that `base` does not have, comparing rule, content of the line and how often it occurs in the file, whatever the file is called now | `checks.security` | None |
| MG-10 | Coverage | At least this share of the changed code lines that can run did run | `checks.diff_coverage`, `min_diff_coverage` | None |
| MG-11 | Tests need the change | With the changes to code taken away and the changes to tests kept, at least one new or changed test fails | `checks.test_audit` | None |
| MG-12 | Tests catch faults | The tests catch at least this share of small faults put into the changed code lines | `checks.test_audit`, `test_audit` | None |
| MG-13 | Size | Added plus deleted lines are within `max_changed_lines`, and those in tests within `max_test_lines`. Records, lockfiles and generated files do not count. Any other binary file is over the limit | `change_size` | `size` |
| MG-14 | Protected paths | No changed file is in `protected_paths` or `lockfile_paths`, unless it is in `record_paths`, and no submodule or symbolic link changed | `protected_paths`, `lockfile_paths`, `record_paths` | `protected-paths` |
| MG-15 | Append-only files | Existing lines are unchanged, and new ones come after them | `append_only_paths` | None |
| MG-16 | Reviewed | See below | | `dismiss-<finding id>` |

What the words mean:

- **Paths** in the policy are matched as in a `.gitignore` file, from the root of the repository.
- **Changed** means different in `candidate` and `base`. A renamed file counts with both names.
- **Code** is every file in `code_paths` that is not in `test_paths` or `generated_paths`. If no changed code line can run, MG-10 passes. If none can be turned into a fault, MG-12 passes. Without changed code, or without a new or changed test that exists in `candidate`, MG-11 passes.
- **MG-04 to MG-12.** The commands come from the policy, but files they read, such as `package.json`, can come from the change. A project has to protect those files.
- **MG-06 and MG-09.** If `base` cannot run its tests or its scan, they compare with the last settled commit that could. MG-09 scans `base` again each time, because a scanner can learn of new faults overnight.
- **MG-10.** A changed file that exists in `candidate`, has lines that can run, and is missing from the report gives `COULD_NOT_CHECK`, because many tools skip files that were never loaded. The pack finds out from the file itself whether it has such lines.
- **MG-11.** A test also fails here when it only misses the code it imports. That proves little, so MG-12 has to pass too.
- **MG-12.** The bot picks the faults from the changed code lines and a secret of its own, so the same code always gets the same faults. One that was not caught is tried again on every later version for the same ticket, in addition to `max_mutants` and counted in the total, until its line is gone. That makes trying again and again for easy faults expensive, not impossible. A run that never ends counts as caught. The ones not caught are listed.
- **Loosened assertions** cannot be found reliably without judgment. MG-12 and the review have to catch them.

**MG-16, Reviewed.** It proves that a review of this exact change took place, not that the reviewer was right. A change to `record_paths` only passes without one. For any other, the bot starts every review itself: a new session with the prompt `Independent_Review`, given only the files of `base` and `candidate` without `record_paths`, `task`, the rules from `base` and the findings still open. It sees no commit messages, no description of the pull request and no git history. It notes in `state` exactly what it gave. The check passes when:

1. The reports of this pull request form a chain. The first covers the whole change, each later one starts at the commit where the one before it ended, and after the last one only `record_paths` changed.
2. `task` and the rules are the same as those given to every session in the chain. If one of them changed, a new chain starts.
3. No BLOCKING finding is open, in any of `reports`, also those outside the chain. A finding closes when a later report, about a changed commit, says that its evidence was repeated and the fault is gone, but only for the pull request whose chain has that report. A person can dismiss it.

A new chain is given the open findings of the old one. A dismissal holds while the lines that the finding and its evidence name stay the same. Once they change, the finding is `DISPUTED` again.

Whoever can write to the repository can dispute a finding with the comment `dispute <finding id>: <reason>` on the pull request, or on the issue that the bot keeps for the ticket. The bot notes it in `state`, shows the reason to no reviewer, and asks a person once. While only disputed findings are open, what is missing is the approval. If the person refuses, they are open again.

The findings are a model's opinion. They can stop a merge. A review without findings only means that the other checks decide.

**MG-17, a revert that someone asked for.** It applies when the named commits brought code. The bot builds the revert itself with `git revert` of the named commits, the newest first. For a merge commit, `-m` names the parent that was on main before it (section 8). In `record_paths` it takes nothing back. MG-17 passes when the change is exactly that outside `record_paths`. MG-10, MG-11 and MG-12 then do not apply, because this code was on main before, and for MG-06 the tests that came with the reverted commits do not count as gone. A revert that takes back only tests, or that someone edited, is an ordinary change. If a person signed for one of those commits, it needs the approval `revert`.

## 6. Evidence

| Evidence | Form | Signed by |
| --- | --- | --- |
| Review report | `review_report.yaml` as in the lifecycle's template. The bot commits a copy to the branch, in `verification/`, in a directory named after the ticket. For a commit that is already on main, the copy goes in with the next change to records. The signature covers the bytes of the file with the value of `signature` empty | The bot |
| Approval | A signed git tag `approve/<commit>/<reason>` on that commit. The reason is one from section 5, or `by-hand` for a commit that is already on main. A commit that the person signed, as at step 0.3, counts as approved for what that commit itself changes | A person |
| Refusal | A signed git tag `refuse/<commit>`. It outweighs every approval of that commit | A person |
| Resume | A signed git tag `resume/<pause id>` on the commit from which to go on. The bot gives every pause a new id, so a tag works once | A person |
| Merge receipt | A block at the end of the squash commit's message | The bot |
| Restore receipt | The same block, with `restores: <settled commit>` and the failed check or finding in place of `head`, `reports` and `approvals` | The bot |
| Settled | A signed git tag `settled/<commit>`, whose message says how (`start`, `merge`, `late`, `by-hand` or `restore`) and lists the results of all checks, with those that were set aside. For a commit without a merge receipt the bot also adds an entry to `gate_log.yaml` | The bot |

The message of a person's tag names the repository. The name inside a signed tag has to be the name of the ref that points to it, and commit, reason and pause are read from there. So a signature given for one purpose is worth nothing for another.

An approval, a refusal or a review of a commit stays valid while only `record_paths` change after it. It also counts for a commit on main whose files are exactly that commit merged into its parent, so nothing is lost if a person presses the merge button. `by-hand` is stricter: it holds for exactly the commit it names and those before it.

The merge receipt:

```text
Merge-Gate-Receipt: 1
repository: owner/name
ticket: TKT-001
base: <the parent of this commit>
head: <the commit that was checked>
tree: <the tree of this commit>
policy: <sha256 of qa_policy.yaml>
reports: <sha256 of each review report>
approvals: <ids of the tag objects, or none>
checks: MG-01=PASS MG-02=PASS ...
signature: <the bot's signature over the lines above>
```

`base` and `tree` tie it to one place and one content, so a copied receipt fits no other commit. A receipt that does not match counts as none.

The keys:

- The bot's private key is not a secret of the repository. Whoever can push a branch can add a workflow that reads those.
- A person's private key is never on a machine or in an account that an agent uses. If agents work under that person's GitHub account, only this signature tells them apart.
- The public keys are in the policy. A change to them is a change to a protected path, so it needs a signature with an old key.

## 7. What the bot does

**Switching it on.** A person gives the bot, outside the repository, the name of the repository, the commit to start from, and their public key. That commit has to be on main, pass MG-01, and have a policy that this person signed at step 0.3. MG-04, MG-05, MG-07 and the scan of MG-09 have to give a result on it, even a `FAIL`, for which the bot opens a ticket. The commit then becomes the settled one, recorded in `gate_log.yaml` with the subject `merge-gate-start`. It and all older ones are left alone. If the bot loses its state, a person switches it on again in the same way, and open pull requests are reviewed anew.

**The loop.** It runs after every push, and at the latest when the time between two runs is over. Only one runs at a time.

1. Do the follow-ups that `state` still lists. Each names the commit it belongs to. If main does not contain that commit, the push never happened, so drop it. Look first whether it was already done.
2. If the newest commit on main is not the settled one, do section 8. Go on only when it is.
3. Take the next request: reverts that someone asked for first, then in the order they came. Run the checks, the cheap ones first: MG-01 to MG-03 and MG-13 to MG-15, then the commands. If nothing but an approval is missing and MG-16 needs a review, start it, and take the next request until it is there.
4. If a check does not pass, write the results to the pull request and take the next request. This one gets another turn when it has a new commit or approval, a pause ends, main has moved, or an hour has passed after `COULD_NOT_CHECK`. A conflict (MG-03), or a test or finding that fails on `base` too, uses up no attempt.
5. If all pass, and the pull request is still open and ready and its newest commit is still `head`, build one commit with the parent `base`, the files of `candidate` and the receipt. Note the follow-up "close the pull request with a link to the commit, if its newest commit is still `head`", and push the commit to main **without force and only if main is still at `base`**. Then start again at 1, so that section 8 settles it.

Whenever a push to main is rejected: if main has moved, start again at 1. If not, that is `COULD_NOT_CHECK`.

**Asking a person.** The bot asks when nothing but an approval is missing, a finding is disputed, a pause opens, something could not be checked, or section 8 says so. It asks once for each case, on the pull request or on an issue. On every finding of MG-08, on any branch, it asks a person at once, in private, to revoke the secret.

**Records.** The bot adds every `FAIL` and every late receipt to `gate_log.yaml`, and every pause, its end and every check that could not run to `control_actions.yaml`. All of that goes into its next change to records, as soon as main is settled. Where this text says that the bot opens a ticket, it opens an issue, and the Planner puts it into the backlog.

**Reopen a ticket.** Unless it was cancelled or deferred, reopen its issue with a link to the restoring or reverting commit and the failure log. The Planner sets the ticket back to `READY`. The next attempt starts a new branch from main.

**Revert on request.** When a pull request whose commit is on main gets the label `revert-agent`, whether GitHub shows it as merged or as closed, build the revert (MG-17), open a pull request with it, and take the label off. It names the reverted ticket, and the review judges it against the request to revert, not against the ticket's criteria. Once it is settled, reopen the ticket. If the revert conflicts outside `record_paths`, open a ticket for the Builder instead. Whoever sets the label only asks for a change and gets no more power than that.

**Pauses.** While one is open, nothing merges except changes to `record_paths`. Section 8 goes on working.

| Pause | What ends it |
| --- | --- |
| Restores and reverts reached `max_reverts_per_ticket`, or `max_reverts_per_hour` within 60 minutes. Reverting the work of a cancelled or deferred ticket does not count | `resume`. The counts start again at zero |
| Main no longer contains the settled commit, or the newest commit that the bot has seen there, because someone rewrote the history. The bot tells a person the id, so that they can bring it back, and never force-pushes itself | `resume` on a commit of main that passes MG-01. It becomes the settled one, as `by-hand` |

## 8. Every commit on main

**Which commits.** If main no longer contains the settled commit or the newest one seen there, open the pause for that and stop. Otherwise, from the newest commit, go back until the settled commit is reached. At a merge, take the parent that is or contains the newest commit already seen on main. If there is none, take the first parent that is or contains the settled commit. That is the line of main. A commit that joins it through another parent of a merge is judged and counted as part of that merge.

**The procedure.** Take the oldest commit of that line that is not settled. Its `base` is the settled commit, and `candidate` and `head` are the commit itself.

1. If it has a valid restore receipt and the files of the settled commit, settle it.
2. Run the checks. With a valid merge receipt whose `base` is the settled commit, those are MG-04, MG-05, MG-07, MG-08 and MG-09, because the receipt proves the rest. Without one, they are all except MG-02 and MG-03, and the bot starts a review and waits for it. The ticket is the one that the commit or its pull request names. If there is none, the bot opens one, and `task` is then the living documents of the lifecycle.
3. For each `FAIL` of MG-04, MG-05 or MG-07, run the check until it has given `PASS` or `FAIL` three times on this commit and three times on `base`. Compare test by test and finding by finding, as MG-09 does. One that is there every time here and never on `base` counts. One that is there every time on both is set aside, with a ticket for the repair. One that comes and goes is set aside, with a ticket for the unreliable check. A `FAIL` of MG-10, MG-11 or MG-12 counts if it comes three times out of three. Every other `FAIL` counts, unless an approval from section 5 would lift it.
4. The first line that fits decides:

| What is there | What the bot does |
| --- | --- |
| The approval `by-hand`, and MG-01 passes | Settles it |
| A failure that counts, a refusal, or an open BLOCKING finding that is not disputed, and there are newer commits | Judges it together with the next one, which may repair it |
| The same, on the newest commit, which has a valid merge receipt | Restores |
| The same, on the newest commit without a receipt | Tells a person what is there, what failed and how to sign for it. Restores when `bypass_grace_minutes` have passed since then on the bot's own clock, or at once after a refusal. More than `max_commits_taken_out` commits are taken out only after a refusal |
| A missing approval, only disputed findings, or `COULD_NOT_CHECK` | If there are newer commits, judges all of them together too, and settles them if nothing is open. Otherwise asks a person, waits as long as it takes, and tries again once an hour what could not be checked |
| None of these | Settles it |

The approval `by-hand` on a commit also settles the ones before it. It cannot replace a policy that the bot can read, and after a restore it has no effect. When a commit is settled, go on with the next one. When several commits are judged together, all their tickets count, and `base` stays the settled commit.

**Restore.** Build a commit on top of main with exactly the files of the settled commit and a restore receipt. Note the follow-ups for it: publish the failure log, and reopen every ticket whose work is taken out. Push it without force, and only if main is still at the commit that was judged. Log entries that this takes out go back in with the next change to records.

So a good merge by hand passes, and nobody has to do anything. One that only lacks an approval waits for it. Only what counts against a commit takes it out, together with what was pushed on top of it before anyone repaired it. All of that stays in the history. Git regards it as merged, so it comes back through a new branch that reverts the restoring commit.

The policy comes from the settled commit, so a commit that weakens it cannot help itself through. A secret stays in the history whatever comes later, so after a finding of MG-08 only a signature keeps a commit that was pushed by hand.

## 9. Hooks

In every agent session, hooks refuse:

- **Merging a pull request** or turning on GitHub's auto-merge, whether with `gh`, the REST or GraphQL API, or a connector's tool.
- **Changing main**: `git push` in any form that reaches it (`HEAD:main`, `+main`, `:main`, `--all`, `--mirror`, or a plain push from a branch that tracks it), a change of the default branch or of the repository's settings, and the API calls that write a ref, a file or a merge to it. Some of those use the default branch when none is named.
- **Making, moving or deleting** tags named `approve/`, `refuse/`, `resume/` or `settled/`, also with `git push --tags` or `--follow-tags`, or by way of a release.
- **Changing the hooks** or their settings.

A hook that cannot tell what a command would do refuses it, and says how to ask for a merge instead. Hooks save honest agents from mistakes. An agent that works around them is caught by section 8.

## 10. What this cannot prevent

Without branch protection, anyone with write access can still push to main, force-push, or press the merge button. The gate notices this afterwards.

- Bad code can be on main until it is found and the grace time is over. Deploy only from a commit whose `settled` tag lists nothing but `PASS`.
- Agents can delete tags. The bot has already noted the approvals it saw, and makes its own tags again. A person may have to sign once more.
- The code under test runs in the same process as its tests, so a hostile change can fake its own results. MG-12, the review and the protected paths make that harder, not impossible.
- Anyone with write access can hold up merging by pushing to main again and again. Whoever pushed a bad commit can dispute the finding, and the commit then stays until a person decides.
- An author can leave a finding behind by putting the same work under another ticket, on a new branch with new commits. The new review has to find the fault again.
- The gate guards main only. A release from its own branch relies on 2.4.1 and 3.1.2 of the lifecycle.
- A change to records only is merged without a review. The gate cannot tell whether the step that wrote it has passed its own gate.
- Whoever has the bot's key or a person's key can pass the gate.

## 11. Examples the pack needs

Each check needs at least one example for each of its three results. These should also be among them.

Requests:

- A change that raises its own limits in `qa_policy.yaml`: judged by the old limits, and fails MG-14. One that breaks its syntax, with an approval: fails MG-01.
- Code pushed after the review: fails MG-16. A log entry pushed after it, or main moving: still passes. Any commit pushed during the run: not merged in this run.
- A report that the author wrote, changed or deleted: no effect.
- A second review that no longer mentions a finding, or a pull request that then names another ticket: the finding stays open.
- Changed acceptance criteria: a new chain starts, with the open findings.
- A test command that exits 0 after running no test: fails MG-05. An old security finding: passes MG-09.
- A deleted or renamed code file, and a change only to files that coverage cannot measure: pass MG-10. A missing coverage report: `COULD_NOT_CHECK`.
- A receipt copied to another commit, a `resume` tag used twice, and a `size` approval renamed to `by-hand`: not valid.
- A finding that a second pull request for the same ticket no longer shows: still open for the first.
- A pull request that a person refused, or any during a `Class_D` halt: not merged.
- A pull request from a fork: not taken. A push that the server refuses although main has not moved: no endless loop.
- The label `revert-agent` on a change that tightened the policy: fails MG-14 without an approval. On a merge commit whose first parent was not main: takes back the right side.

Commits on main:

- Good, then bad: the good one is settled, and the restore goes back to it. Bad, then repaired: settled together.
- Lacks only an approval, also while an older check fails: waits, and is not taken out. A check crashes: waits.
- Has an open BLOCKING finding: taken out unless a person signs in time.
- Breaks ten tests while an older one fails: the ten count, the older one does not.
- `by-hand` on a commit, and then a push that empties a log: the second is judged on its own.
- A force push that drops a merge which was not settled yet: a pause.
- A merge commit that drops what was on main, with main as its first or second parent, also after another push by hand: judged as one change against the settled commit.
- A secret that was pushed and removed again: a person is asked to revoke it.
- A good push while the last merge is still being checked, which then fails: both are judged together before anything is restored.
- The bot stops before or after any of its pushes, or main moves in between: at the next start it does what is left, once, and nothing for a push that never happened.

## 12. Until it exists

`adoption.without_a_merge_bot` in the lifecycle applies: a session or CI workflow that is neither author nor reviewer looks up the conditions and merges when they all hold. It has no key, so there are no receipts and no signatures, and nothing stops an agent that ignores the rule. The README names a workflow that covers part of this today.

## 13. Known to be open

The builder decides these, or asks for a rule in the lifecycle:

- **Cost.** The copy of the review report makes a new `head`, so the commands run again. Adding the copy with the merge commit would save that. After a merge, the files on main are those of `candidate`, so a recent result could be used again.
- **Failing requests** are checked again whenever main moves, also when the failure cannot depend on main.
- **Keys of the report template** for the repository and the pull request are missing until version 3.1.0 of the lifecycle.
- **A secret on a branch** keeps failing MG-08 after it was removed. The work has to move to a new branch.
- **Two builders may differ** on how a dispute is recognized in a comment, and on how a merge with several unsettled parents is counted.
