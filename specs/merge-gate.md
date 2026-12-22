# Merge gate specification

What a tool has to check, take in, record and do so that the merge rules in [`lifecycle.yaml`](../lifecycle.yaml) hold without GitHub branch protection. The rules are in steps 2.3.1 to 2.3.5, in `Class_E_Broken_Main`, in `flow_rules` and in the `qa_policy` template. If this file and the lifecycle differ, the lifecycle applies.

**Status: draft 11. Nothing here is built yet, so nothing enforces it.** Ten reviews have gone through it, and each found faults. More of them will only show when the tool is built and the examples in section 11 are run. Section 13 lists what is known to be open. It is meant to become a pack for Agent Verifier. It assumes no format for rule files or findings.

## 1. The idea

At any time one commit on main is the **settled** commit: the newest one about which nothing is open. The design rests on three rules:

1. The bot merges only when the newest commit on main is the settled one. So a merge never builds on something unknown.
2. It merges one change at a time, and settles it before the next.
3. Whatever is on main after the settled commit goes through one and the same procedure (section 8), whoever put it there. It is settled, it waits for a person, or main goes back to the settled commit as a whole.

Going back means a new commit with exactly the files of the settled one, so there is never a conflict, and nobody has to find out which push was to blame. Nothing good is lost: the bot opens a pull request for each push that went with it, and those that pass come back by themselves.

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
| `state` | What the bot keeps outside the repository: the settled commit and its results, pauses, restores and reverts, review reports, disputes, approvals it has seen, faults that the tests did not catch, tries, what a person was told and when, follow-ups that are still to be done, records that are not on main yet, each with an id, and the pushes to main |

Each command in the policy also writes a report that a program can read. The pack says which formats it reads, and for which kinds of file. If a report is missing, the result is `COULD_NOT_CHECK`.

| Command | Its report has |
| --- | --- |
| `tests` | Every test with its full name and result, skipped ones included |
| `secrets`, `security`, `lint_and_format`, `build_and_types` | Every finding with its rule, file and line |
| `diff_coverage` | For each file, the lines that ran and the lines that could have run |
| `test_audit` | The result of each test without the code change, and for each mutation its place and whether a test caught it |

A report from the last 24 hours about the same commits, or about a `candidate` built from the same `head` and `base`, is used again, except to scan `base` for MG-09 and to confirm a failure (section 8). Every run and every review session starts in a new environment. It has no key of the bot, no secrets and no token that can write. Nothing is carried over from another run, except a cache of dependencies that it can only read. It reaches no network except to fetch dependencies and, for a review session, its model. Something outside the environment adds the credentials for that.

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
- Before the bot signs or publishes anything, it blanks out secrets. For MG-08, and for a security fault that is on main, it publishes only that there is a finding, and gives the details to a person in private.

## 5. Checks

"Approval" names the reason for which a person can approve `head`, so that the condition holds all the same. No approval helps against `COULD_NOT_CHECK`.

Every check also takes in `policy` and, where the last column names a reason, `approvals`.

| Id | Check | Takes in | `PASS` when | Settings in the policy | Approval |
| --- | --- | --- | --- | --- | --- |
| MG-01 | Policy | `candidate` | The policy in `candidate` parses, has every key of the template in the `lifecycle.yaml` beside it, and holds no placeholder | | None |
| MG-02 | Not stopped | `state`, `task`, `candidate`, `control_actions.yaml` on `base` | No pause is open. No unresolved event has this ticket, its release or a changed file as its subject, unless the request says that it resolves that event and `resolved_by` there is not `Human_Operator`. The bot's own events do not count. A change to `record_paths` only always passes | | None |
| MG-03 | Merges cleanly | `head`, `base` | `head` merges into `base` without a conflict. In `append_only_paths` the new lines of both sides are kept, those of `base` first | `append_only_paths` | None |
| MG-04 | Build and types | `candidate` | The command exits 0, with warnings treated as errors | `checks.build_and_types` | None |
| MG-05 | Tests | `candidate` | The command exits 0, at least one test ran, and none failed | `checks.tests` | None |
| MG-06 | Tests kept | `candidate`, `base` | Every test that ran on `base` also ran on `candidate`: none is gone, none is newly skipped | `checks.tests` | `tests-removed` |
| MG-07 | Lint and format | `candidate` | The command exits 0 in check mode and changes no file | `checks.lint_and_format` | None |
| MG-08 | Secrets | The commits from `base` to `head`, `candidate` | No finding in any of them, even if a later commit removes it | `checks.secrets` | None |
| MG-09 | Security | `candidate`, `base` | No finding on `candidate` that `base` does not have, comparing rule, content of the line and how often it occurs in the file, whatever the file is called now | `checks.security` | None |
| MG-10 | Coverage | `candidate`, `base` | At least this share of the changed code lines that can run did run | `checks.diff_coverage`, `min_diff_coverage` | None |
| MG-11 | Tests need the change | `candidate`, `base` | With the changes to code taken away and the changes to tests kept, at least one new or changed test fails | `checks.test_audit` | None |
| MG-12 | Tests catch faults | `candidate`, `base`, `state` | The tests catch at least this share of small faults put into the changed code lines | `checks.test_audit`, `test_audit` | None |
| MG-13 | Size | `candidate`, `base` | Added plus deleted lines are within `max_changed_lines`, and those in tests within `max_test_lines`. Records, lockfiles and generated files do not count. Any other binary file is over the limit | `change_size` | `size` |
| MG-14 | Protected paths | `candidate`, `base` | No changed file is in `protected_paths` or `lockfile_paths`, unless it is in `record_paths`, and no submodule or symbolic link changed | `protected_paths`, `lockfile_paths`, `record_paths` | `protected-paths` |
| MG-15 | Append-only files | `candidate`, `base` | Existing lines are unchanged, and new ones come after them | `append_only_paths` | None |
| MG-16 | Reviewed | `reports`, `task`, `head`, `base` | See below | | `dismiss-<finding id>` |
| MG-17 | Revert on request | `candidate`, `base`, the commits to revert, `approvals` | See below. It applies only to such a revert | | `revert` |

What the words mean:

- **Paths** in the policy are matched as in a `.gitignore` file, from the root of the repository.
- **Changed** means different in `candidate` and `base`. A renamed file counts with both names.
- **Code** is every file in `code_paths` that is not in `test_paths` or `generated_paths`. If no changed code line can run, MG-10 passes. If none can be turned into a fault, MG-12 passes. Without changed code, or without a new or changed test that exists in `candidate`, MG-11 passes.
- **MG-04 to MG-12.** The commands come from the policy, but files they read, such as `package.json`, can come from the change. A project has to protect those files.
- **MG-06 and MG-09.** If `base` cannot run its tests or its scan, they compare with the last settled commit that could. MG-09 scans `base` again each time, because a scanner can learn of new faults overnight.
- **MG-10.** A changed file of a kind that the report covers, that exists in `candidate`, has lines that can run and is missing from the report gives `COULD_NOT_CHECK`, because many tools skip files that were never loaded. The pack finds out from the file itself whether it has such lines. Files of other kinds have none.
- **MG-11.** A test also fails here when it only misses the code it imports. That proves little, so MG-12 has to pass too.
- **MG-12.** The bot picks the faults from the changed code lines and a secret of its own, so the same code always gets the same faults. One that was not caught is tried again on every later version for the same ticket, in addition to `max_mutants` and counted in the total, until its line is gone. That makes trying again and again for easy faults expensive, not impossible. A run that never ends counts as caught. The ones not caught are listed.
- **Loosened assertions** cannot be found reliably without judgment. MG-12 and the review have to catch them.

**MG-16, Reviewed.** It proves that a review of this exact change took place, not that the reviewer was right. A change to `record_paths` only passes without one. For any other, the bot starts every review itself: a new session with the prompt `Independent_Review`, given only the files of `base`, of `candidate` and, in a later round, of the commit reviewed last, all without what is in `record_paths` but with the names of the records that changed, `task` with what the change does to the ticket, the rules from `base` and the findings still open. The session sees no commit messages, no description of the pull request and no git history. It notes in `state` exactly what it gave. The check passes when:

1. The reports of this pull request form a chain. The first covers the whole change, each later one starts at the commit where the one before it ended, and after the last one only `record_paths` changed.
2. `task` and the rules are the same as those given to every session in the chain. If one of them changed, a new chain starts.
3. No BLOCKING finding is open, in any of `reports`, also those outside the chain. The bot gives every finding an id that is never used again. A finding closes when a later report, about a changed commit, says that its evidence was repeated and the fault is gone, but only for the pull request, or the line of main, whose chain has that report. A person can dismiss it.

A new chain is given every finding of the others for this ticket that no person dismissed. The reviews of the commits on main after the settled one (section 8) form one chain too, so each looks only at what is new. That chain ends when one of them is settled. What is still open about it then goes into a ticket, and does not count against later commits. If they are taken out instead, their findings and dismissals go to the pull requests that bring them back. A dismissal holds while the lines that it, the finding and the evidence name stay the same. Once they change, the finding is `DISPUTED` again.

Whoever can write to the repository can dispute a finding with the comment `dispute <finding id>: <reason>` on the pull request, or on the issue that the bot keeps for the ticket. The bot notes it in `state`, shows the reason to no reviewer, and asks a person once. While only disputed findings are open, what is missing is the approval. If the person refuses, they are open again.

The findings are a model's opinion. They can stop a merge. A review without findings only means that the other checks decide.

**MG-17, a revert that someone asked for.** It applies when the named commits brought code. The bot builds the revert itself. It takes back each push, the newest first, by a three-way merge of main with the commit before that push, on the basis of the commit after it, as `git revert` does. In `record_paths` it takes nothing back. MG-17 passes when the change is exactly that outside `record_paths`, and no person signed for one of those commits. MG-10, MG-11 and MG-12 then do not apply, because this code was on main before, and for MG-06 a test that came with the reverted commits does not count as gone if it fails without their code. A revert that takes back only tests, or that someone edited, is an ordinary change.

## 6. Evidence

| Evidence | Form | Signed by |
| --- | --- | --- |
| Review report | `review_report.yaml` as in the lifecycle's template. The bot puts a copy in `verification/`, in a directory named after the ticket, with its records (section 7). The signature covers the bytes of the file with the value of `signature` empty | The bot |
| Approval | A signed git tag `approve/<commit>/<reason>` on that commit. The reason is one from section 5, or `by-hand` for a commit that is already on main. A commit that the person signed, as at step 0.3, counts as approved for what that commit itself changes. A tag counts while it exists, so a person takes an approval back by deleting it. One that was deleted never counts again, a new one does | A person |
| Order to restore | A signed git tag `restore/<commit>` on the newest commit on main, while that is not settled | A person |
| Resume | A signed git tag `resume/<pause id>` on the commit from which to go on. The bot gives every pause a new id, so a tag works once | A person |
| Merge receipt | A block at the end of the squash commit's message | The bot |
| Restore receipt | The same block, with `restores: <settled commit>`, the tickets of all that was taken out, and the failed check, finding or order in place of `ticket`, `head`, `reports` and `approvals`. The one for the bot's own records has `records` there | The bot |
| Settled | A signed git tag `settled/<commit>`, whose message says how (`start`, `merge`, `late`, `by-hand` or `restore`) and lists the results of all checks, with those that were set aside. For a commit without a receipt, an entry in `gate_log.yaml` names this tag | The bot |

The message of a person's tag names the repository. The name inside a signed tag has to be the name of the ref that points to it, and commit, reason and pause are read from there. So a signature given for one purpose is worth nothing for another.

An approval or a review of a commit stays valid while only `record_paths` change after it. It also counts for a commit on main whose parent is the settled commit and whose files are exactly that commit merged into it, so nothing is lost if a person presses the merge button. `by-hand` is stricter: it holds for exactly the commit it names. That commit contains the older ones, so the message of the tag has to name those that are not settled. Without them it does not count, and the bot says what is missing.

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

**Switching it on.** A person gives the bot, outside the repository, the name of the repository, the commit to start from, their public key, and a private way to reach them. That commit has to be on main, pass MG-01, and have a policy that this person signed at step 0.3. MG-04, MG-05, MG-07 and the scan of MG-09 have to give a result on it, even a `FAIL`, for which the bot opens a ticket. The commit then becomes the settled one, recorded in `gate_log.yaml` with the subject `merge-gate-start`. It and all older ones are left alone. If the bot loses its state, a person switches it on again in the same way, and open pull requests are reviewed anew.

**The loop.** It runs after every push, and at the latest when the time between two runs is over. Only one runs at a time.

1. Do the follow-ups that `state` still lists. Each names the commit it belongs to. If main does not contain that commit, the push never happened, so drop it. Look first whether it was already done.
2. Read the list of pushes (section 8). If someone rewrote the history, or the newest commit on main is not the settled one, do section 8. Go on only when it is.
3. Take the next request: one that records an event in `control_actions.yaml` first, then reverts that someone asked for, then the others in the order they came. Run the checks, the cheap ones first: MG-01 to MG-03 and MG-13 to MG-15, then the commands. If nothing but an approval is missing and MG-16 needs a review, start it, and take the next request until it is there.
4. If a check does not pass, write the results to the pull request and take the next request. This one gets another turn when it has a new commit, report or approval, what stopped it has ended, something outside `record_paths` changed on main, or an hour has passed after `COULD_NOT_CHECK`. A conflict, a missing approval, a pause, or a test or finding that fails on `base` too, uses up no attempt.
5. If all pass, and the pull request is still open and ready and its newest commit is still `head`, build one commit with the parent `base`, the files of `candidate` and the receipt. If a pause has opened since, or an approval is gone, go back to 4. Note the follow-up "close the pull request with a link to the commit, if its newest commit is still `head`", and push the commit to main **without force and only if main is still at `base`**. Then start again at 1, so that section 8 settles it.

Whenever a push to main is rejected: if main has moved, start again at 1. If not, that is `COULD_NOT_CHECK`.

**Asking a person.** The bot asks when nothing but an approval is missing, a finding is disputed, a pause opens, something could not be checked, or section 8 says so. It asks once for each case, on the pull request or on an issue. On every finding of MG-08, on any branch, it asks a person at once, in private, to revoke the secret.

**Records.** The bot collects what it has to record: each failed attempt, once for each `head` and check, and each late settlement for `gate_log.yaml`; each pause, its end, and each check that could not run for `control_actions.yaml`, resolved once its cause is gone; and the review reports. It puts them on main in a commit that has nothing else, which takes the same way as any change to records only. It does so an hour after the first of them. If a check fails on it, it stays off main and a person is told. The bot first looks for the same record on main, id and content, so none is there twice. It writes nothing to a branch. Where this text says that the bot opens a ticket, it opens an issue, and the Planner puts it into the backlog.

**Reopen a ticket.** Unless it was cancelled or deferred, reopen its issue with a link to the restoring or reverting commit and the failure log. The Planner sets the ticket back to `READY`. The next attempt starts a new branch from main.

**Revert on request.** When a pull request whose commit is on main gets the label `revert-agent`, whether GitHub shows it as merged or as closed, build the revert (MG-17), open a pull request with it, and take the label off. It names the reverted ticket, and the review judges it against the request to revert, not against the ticket's criteria. Once it is settled, reopen the ticket. If the revert conflicts outside `record_paths`, open a ticket for the Builder instead. Whoever sets the label only asks for a change and gets no more power than that.

**Pauses.** While one is open, nothing merges except changes to `record_paths`. Section 8 goes on working.

| Pause | What ends it |
| --- | --- |
| Restores and reverts, counted from the receipts on main, reached `max_reverts_per_ticket`, or `max_reverts_per_hour` within 60 minutes. Reverting the work of a cancelled or deferred ticket does not count | `resume`. The counts start again at zero |
| An unresolved `Class_D` event is in `control_actions.yaml` on main, or in a request that changes only `record_paths`. The bot notes the event when it first sees it, so changing the file later has no effect | `resume` |
| Someone rewrote the history of main (section 8). The bot tells a person the id of the commit that was there before, so that they can bring it back, and never force-pushes itself | `resume` on a commit of main that passes MG-01. It becomes the settled one, as `by-hand`, so its message names what was not settled before it, and the pushes count from there, whether GitHub lists it or not |

## 8. Every push to main

**What was pushed.** GitHub lists every push to main, merges included, with the commit before it and the commit after it (`GET /repos/{owner}/{repo}/activity?ref=main`). So a push counts as one, however many commits it brought, and the parents of a merge commit do not matter. If the list shows a force push, or a push that does not start where the one before it ended, or if main no longer has the settled commit, someone rewrote the history: open that pause and stop. If its newest entry is not the newest commit on main, the list is late, and that is `COULD_NOT_CHECK`. After a day of that, open the same pause.

**Judging.** Go through these pushes from the oldest on. Judge the last commit of each as one change against the settled commit: that one is `base`, and the commit itself is both `candidate` and `head`. While they are clean, settle each. It is then `base` for the next. At the first that is not clean, go straight to the newest and judge that, so together with everything before it. It may repair what was wrong. The state of the newest commit decides about all of them.

1. **Run the checks.** With a valid merge receipt whose `base` is the settled commit, those are MG-04, MG-05, MG-07, MG-08 and MG-09, because the receipt proves the rest. Otherwise they are all except MG-03, and the bot starts a review and waits for it. The ticket is the one that the commit or its pull request names. If there is none, the bot opens one, and `task` is then the living documents of the lifecycle.
2. **Confirm each `FAIL`** of MG-04, MG-05 or MG-07. Run the check until it has given `PASS` or `FAIL` three times on this commit and three times on `base`, and compare test by test and finding by finding, as MG-09 does. Whatever fails without a named test or finding, such as a package that does not build, is compared in the same way. What is there every time here and never on `base` counts. What is there every time on both is set aside, with a ticket for the repair. What comes and goes is set aside, with a ticket for the unreliable check. A `FAIL` of MG-10, MG-11 or MG-12 counts if it comes three times out of three. A `FAIL` of MG-02, or one that an approval from section 5 would lift, only makes the commit wait. Every other `FAIL` counts.
3. **Give the commit one of three states.** The first line that fits decides, and if none does, it is clean:

| State | When | What the bot does |
| --- | --- | --- |
| Clean | It has the approval `by-hand` and passes MG-01 | Settles it, with all before it |
| Bad | It has the order `restore`, a failure counts, or a BLOCKING finding is open that is not disputed | Restores: at once if there is an order or if every push since the settled commit has a valid merge receipt. Otherwise it tells a person what failed and how to sign for it, and restores when `bypass_grace_minutes` have passed on its own clock since it first told them that main is bad |
| Waiting | MG-02 fails, an approval is missing, a finding is disputed, or a check could not run | Asks a person for `by-hand` or `restore`, and waits as long as it takes. Tries again once an hour what could not be checked |

**Restore.** Build a commit on top of main with exactly the files of the settled commit, and a restore receipt. Note the follow-ups for it: publish the failure log, reopen the ticket of each push that has a merge receipt, and open a pull request for each of the others. Look for new signatures once more. Then push without force, and only if main is still at the commit that was judged. The new commit is settled from the start. Log entries that were taken out go back in with the bot's records.

**What comes back.** Each of these pull requests names the ticket of its push and has exactly what that push changed, as new commits on the restored main. If one of them cannot be applied without another, one pull request has all of them. A push with a finding of MG-08 gets none. After an order by a person they are drafts, and otherwise they are ready. From there on they are requests like any other: a good one is merged without anybody's help, one that lacks an approval asks for it, and a bad one stays open with its failure.

So a good merge by hand passes, and nobody has to do anything. If it was on main together with something bad, it is away for as long as its request takes. The policy comes from the settled commit, so a commit that weakens it cannot help itself through. A secret stays in the history whatever comes later, so after a finding of MG-08 only a signature keeps a commit that was pushed by hand.

## 9. Hooks

In every agent session, hooks refuse:

- **Merging a pull request** or turning on GitHub's auto-merge, whether with `gh`, the REST or GraphQL API, or a connector's tool.
- **Changing main**: `git push` in any form that reaches it (`HEAD:main`, `+main`, `:main`, `--all`, `--mirror`, or a plain push from a branch that tracks it), a change of the default branch or of the repository's settings, and the API calls that write a ref, a file or a merge to it. Some of those use the default branch when none is named.
- **Making, moving or deleting** tags named `approve/`, `restore/`, `resume/` or `settled/`, also with `git push --tags` or `--follow-tags`, or by way of a release.
- **Changing the hooks** or their settings.

A hook that cannot tell what a command would do refuses it, and says how to ask for a merge instead. Hooks save honest agents from mistakes. An agent that works around them is caught by section 8.

## 10. What this cannot prevent

Without branch protection, anyone with write access can still push to main, force-push, or press the merge button. The gate notices this afterwards.

- Bad code can be on main until it is found and the grace time is over. Deploy only from a commit whose `settled` tag lists nothing but `PASS`.
- Agents can delete tags. The bot makes its own again. A person may have to sign once more.
- The code under test runs in the same process as its tests, so a hostile change can fake its own results. MG-12, the review and the protected paths make that harder, not impossible.
- Anyone with write access can hold up merging by pushing to main again and again, or by disputing a finding about their own push, which then stays until a person decides. A bad push also takes a good one along that is not settled yet, until its pull request is merged.
- A person who closes a pull request stops it only until someone opens it again, or makes a new one. If agents use that person's GitHub account, nobody can tell who did.
- An author can leave a finding behind by putting the same work under another ticket, or under none, on a new branch with new commits. The new review has to find the fault again.
- A test of older code goes with a requested revert if it is in the same file as tests of the reverted code. The review has to notice.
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
- A pull request during a `Class_D` halt, also one that starts during the run, also after someone deleted the event from the file: not merged.
- A request that waits for an approval, with nothing else happening: no new commit on main, and no command runs again.
- The bot's own records, where the formatter does not accept them: they stay off main, and no merge is taken out.
- A code file with only types, and a script that coverage cannot measure: pass MG-10.
- A pull request from a fork: not taken. A push that the server refuses although main has not moved: no endless loop.
- The label `revert-agent` on a change that tightened the policy: fails MG-14 without an approval. On a merge commit whose first parent was not main: takes back the right side.

Pushes to main:

- Good, then bad: the good one is settled, and only the bad one is taken out. Bad, then repaired: settled together.
- Lacks only an approval: waits. A check crashes, or a pause is open: waits.
- Has an open BLOCKING finding: taken out unless a person signs in time, and a pull request with it stays open. With an unrelated good push on top, or below it a merge that only lacks an approval: all are taken out, the good one comes back without anybody's help, and the other one asks for its approval.
- The bot's own merge fails on main: taken out at once. After a person merged something good on top: after the grace time, and that comes back.
- Two bad pushes, and two where one needs the other: all are taken out. In the second case one pull request has both.
- A person approves a pull request and then deletes the tag, also if an agent puts it back: not merged.
- The change of an approved pull request on main, on top of a push that lacks an approval: both wait.
- Signed for in spite of a finding, and then an unrelated good push: that finding does not count against it.
- Breaks ten tests while an older one fails: the ten count, the older one does not. Has a test file that does not compile, so that no test is named, also while an older test fails: counts.
- `by-hand` on a commit, and then a push that empties a log: the second is judged on its own.
- A force push that drops a merge, settled or not, also during a run: a pause.
- A merge commit whose first parent is not the old main, on the first and on a later run: one push, judged as one change.
- A secret that was pushed and removed again: a person is asked to revoke it.
- The bot stops before or after any of its pushes, or main moves in between: at the next start it does what is left, once, and nothing for a push that never happened.

## 12. Until it exists

`adoption.without_a_merge_bot` in the lifecycle applies: a session or CI workflow that is neither author nor reviewer looks up the conditions and merges when they all hold. It has no key, so there are no receipts and no signatures, and nothing stops an agent that ignores the rule. The README names a workflow that covers part of this today.

## 13. Known to be open

The builder decides these, or asks for a rule in the lifecycle:

- **Cost.** Every merge runs all commands twice, before it and on main, and every commit for records once more. Twenty slow faults in MG-12 can keep the only run busy for hours. A limit for all of them together is missing, and so is a look at main in between. Judging the newest push first would save runs when several are waiting.
- **Failing requests** are checked again whenever main moves, also when the failure cannot depend on main.
- **Keys of the report template** for the repository and the pull request are missing until version 3.1.0 of the lifecycle.
- **A secret on a branch** keeps failing MG-08 after it was removed. The work has to move to a new branch.
- **Two builders may differ** on how a dispute is recognized in a comment.
- **GitHub's list of pushes.** Its documentation does not say for how long entries are kept or how soon they appear. The bot notes them in `state` for that reason.
