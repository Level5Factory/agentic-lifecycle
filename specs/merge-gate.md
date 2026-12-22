# Merge gate specification

What a tool has to check, take in, record and do so that the merge rules in [`lifecycle.yaml`](../lifecycle.yaml) hold without GitHub branch protection. The rules are in steps 2.3.1 to 2.3.5, in `Class_E_Broken_Main`, in `flow_rules` and in the `qa_policy` template. If this file and the lifecycle differ, the lifecycle applies.

**Status: draft 2. Nothing here is built yet, so nothing enforces it.** It is meant to become a pack for Agent Verifier. It assumes no format for rule files or findings.

## 1. The idea

At any time one commit on main is the **settled** commit: the newest one that passed the gate, or that a person settled. The whole design rests on three rules:

1. The bot merges only when the newest commit on main is the settled one. So a merge never builds on something unknown.
2. It merges one change at a time, and settles it before the next.
3. If anything else turns up on main, it is judged by the same checks, late. If it does not pass and no person signs for it, the bot adds a commit that restores the files of the settled commit.

A restore is therefore always exact, has no conflicts, and loses nothing that was good.

## 2. Parts

| Part | What it does | What it never does |
| --- | --- | --- |
| Checks | Read a change, the policy and the evidence, and give one result each | Change anything |
| Audit | Compares main with the settled commit, and reports | Change anything |
| Bot | Starts reviews, runs the checks and the audit, then merges, restores, reopens or pauses | Decide or change a result |
| Hooks | Refuse, in an agent's session, the commands that go around the gate | Count as evidence |

Because the checks change nothing, an author can run them before asking for a merge.

## 3. What a run takes in

| Name | Meaning |
| --- | --- |
| `request` | A pull request that is not a draft and asks for a merge, with the ticket it names. A change to records only needs no ticket |
| `head` | The newest commit of that pull request when the run starts |
| `base` | The settled commit, which has to be the newest on main |
| `candidate` | `head` merged into `base`, built by the bot. Checks that run code run it on this, so the branch need not be updated when main moves |
| `policy` | `qa_policy.yaml` from the settled commit, never from the change |
| `reports` | The signed review reports in the change (section 6) |
| `approvals` | The signed tags of the people in `human_approvers` (section 6) |
| `state` | The settled commit, open pauses, recent restores and reverts, and approvals already seen. The bot keeps it outside the repository |

Each command in the policy also writes a report that a program can read. The pack says which formats it reads. If a report is missing, the result is `COULD_NOT_CHECK`.

| Command | Its report has |
| --- | --- |
| `tests` | Every test with its full name and result, skipped ones included |
| `secrets`, `security`, `lint_and_format`, `build_and_types` | Every finding with its rule, file and line |
| `diff_coverage` | For each file, the lines that ran and the lines that could have run |
| `test_audit` | The result of each test without the code change, and for each mutation its place and whether a test caught it |

Every run starts in a new environment. It has no key of the bot, no secrets and no token that can write, and nothing is carried over from the run of another change.

## 4. Results

| Result | When | What follows |
| --- | --- | --- |
| `PASS` | The check ran and its condition holds | Goes on |
| `FAIL` | The check ran and its condition does not hold | No merge. It is not run again on the same candidate in the hope of a pass |
| `COULD_NOT_CHECK` | An input is missing or unreadable, a tool is missing, crashed or ran out of time, or the output makes no sense | No merge. The bot may try twice more, then tells a person |

- A change can merge only if every check that applies gives `PASS`. A check that gave no result is `COULD_NOT_CHECK`.
- A crash of the tool itself must also read as `COULD_NOT_CHECK`. The three results need different exit codes, and none of them may be a shell's own error code.
- Each result names the check, `head`, `base`, the digest of the policy, and the tool with its version. A `FAIL` also has the file, the line and the reason.

## 5. Checks

"Approval" names the reason for which a person can approve `head`, so that the condition holds all the same. No approval helps against `COULD_NOT_CHECK`.

| Id | Check | `PASS` when | Settings in the policy | Approval |
| --- | --- | --- | --- | --- |
| MG-01 | Policy | The policy in `base` and the one in `candidate` both parse, have every key of the template, and hold no placeholder | | None |
| MG-02 | Not paused | No pause is open | | None |
| MG-03 | Merges cleanly | `head` merges into `base` without a conflict | | None |
| MG-04 | Build and types | The command exits 0, with warnings treated as errors | `checks.build_and_types` | None |
| MG-05 | Tests | The command exits 0, at least one test ran, and none failed | `checks.tests` | None |
| MG-06 | Tests kept | Every test that ran on `base` also ran on `candidate`: none is gone, none is newly skipped | `checks.tests` | `tests-removed` |
| MG-07 | Lint and format | The command exits 0 in check mode and changes no file | `checks.lint_and_format` | None |
| MG-08 | Secrets | No finding in any commit from `base` to `head`, even if a later commit removes it | `checks.secrets` | None |
| MG-09 | Security | No finding on `candidate` that `base` does not have, comparing rule, file and content of the line | `checks.security` | None |
| MG-10 | Coverage | At least this share of the changed code lines that can run did run | `checks.diff_coverage`, `min_diff_coverage` | None |
| MG-11 | Tests need the change | With the changes to code taken away and the changes to tests kept, at least one new or changed test fails | `checks.test_audit` | None |
| MG-12 | Tests catch faults | The tests catch at least this share of small faults put into the changed code lines | `checks.test_audit`, `test_audit` | None |
| MG-13 | Size | Added plus deleted lines are within `max_changed_lines`, and those in tests within `max_test_lines`. Records, lockfiles and generated files do not count. Any other binary file is over the limit | `change_size` | `size` |
| MG-14 | Protected paths | No changed file is in `protected_paths` or `lockfile_paths`, unless it is in `record_paths`. A renamed file counts with both names | | `protected-paths` |
| MG-15 | Append-only files | Existing lines are unchanged, and new ones come after them | `append_only_paths` | None |
| MG-16 | Reviewed | See below | | `dismiss` |

What the words mean:

- **Paths** in the policy are matched as in a `.gitignore` file, from the root of the repository.
- **Code** is every file in `code_paths` that is not in `test_paths` or `generated_paths`. A change without code passes MG-10, MG-11 and MG-12. A change without new or changed tests passes MG-11, and MG-12 decides.
- **MG-04 to MG-12.** The commands come from the policy, but files they read, such as `package.json`, can come from the change. A project has to protect those files.
- **MG-11.** A test also fails here when it only misses the code it imports. That proves little, so MG-12 has to pass too.
- **MG-12.** The bot picks the faults from `head` and a secret of its own, so that an author cannot try commits until the easy ones come up. A run that never ends counts as caught. The ones not caught are listed.
- **Loosened assertions** cannot be found reliably without judgment. MG-12 and the review have to catch them.

**MG-16, Reviewed.** It proves that a review of this exact change took place, not that the reviewer was right. A change to `record_paths` only passes without one. Any other passes when:

1. Every report has the bot's valid signature, and names this repository and this ticket.
2. The first report covers the whole change. Each later one starts at the commit where the one before it ended. After the last one, only `record_paths` changed.
3. Each report lists what the reviewer was given, and that is exactly what the bot builds from those commits, the ticket, the rules and the findings still open.
4. The bot itself started every session, new and with nothing else in it.
5. No BLOCKING finding is open. It closes only when a later report, about a changed commit, says that its evidence was repeated and the fault is gone, or when a person dismisses it.

The findings are a model's opinion. They can stop a merge. A review without findings only means that the other checks decide.

**Two special cases** need fewer checks:

| Id | Case | `PASS` when | Checks that do not apply |
| --- | --- | --- | --- |
| MG-17 | A revert that someone asked for | The files are exactly what `git revert` of the named commits gives. If a person signed for one of them, it needs the approval `revert` | MG-06, MG-10, MG-11 and MG-12, because this code was on main before |
| MG-18 | A restore by the bot | The files are exactly those of the settled commit | All others, because this state has passed |

## 6. Evidence

| Evidence | Form | Signed by |
| --- | --- | --- |
| Review report | `review_report.yaml` as in the lifecycle's template. The bot commits it to the branch, in `verification/`, in a directory named after the ticket | The bot |
| Approval | A signed git tag `approve/<commit>/<reason>` on that commit. The message names the repository and the commit. `dismiss` also names the finding and the digest of its report | A person |
| Resume | A signed git tag `resume/<pause id>`. The bot gives every pause a new id, so a tag works once | A person |
| Receipt | A block at the end of the squash commit's message | The bot |
| Settled | A signed git tag `settled/<commit>`, whose message says how: `start`, `merge`, `late`, `by-hand` or `restore`, with the results of all checks | The bot |

An approval or a review of a commit stays valid while only `record_paths` change after it. It also counts for a commit on main whose files are exactly that commit merged into its parent, so nothing is lost if a person presses the merge button.

The receipt:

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

**Switching it on.** A person gives the bot, outside the repository, the name of the repository, the commit to start from, and their public key. That commit has to be on main and contain a policy that passes MG-01. It becomes the settled commit, so it and all older ones are left alone. The bot starts the same way if it loses its state.

**The loop.** It runs after every push and at least once an hour.

1. If the newest commit on main is not the settled one, do section 8 first.
2. Take the next request: reverts that someone asked for first, then in the order they came. Start a review if there is no valid one. Run the checks.
3. If all pass, build one commit with the parent `base`, the files of `candidate` and the receipt, and push it to main **without force**. If git rejects the push, main has moved: go back to 1. Then close the pull request with a link to the commit.
4. Run MG-04, MG-05, MG-07, MG-08 and MG-09 on main, and whatever the project runs only there. If they pass, the commit is settled.
5. If one fails, run it three times on this commit and on its parent:

| This commit | Its parent | Then |
| --- | --- | --- |
| Always fails | Always passes | Restore, and reopen the ticket |
| Always fails | Always fails | Settle it. Open a ticket for the fault, which only a change that repairs it can get past |
| Anything else | | Settle it, and open a ticket for the unreliable check |
| Either gives `COULD_NOT_CHECK` | | Pause |

Nobody is asked unless an approval is missing or a pause is open. If the bot stops half way, it starts again at 1: a commit with a valid receipt whose `base` is the settled commit continues at 4.

**Restore.** Add a commit on top of main with exactly the files of the settled commit, and settle it.

**Reopen.** Reopen the ticket's issue with a link to the restoring commit and the failure log, with secrets removed. The Planner sets the ticket back to `READY`. The next attempt starts a new branch from the restored main.

**Revert on request.** When a merged pull request gets the label `revert-agent`, open a pull request with the `git revert` of its commit. It passes the gate like any other change, with the exceptions in MG-17. If there is a conflict, open a ticket for the Builder instead. Whoever sets the label only asks for a change and gets no more power than that.

**Pauses.** While one is open, nothing merges, but a restore still works.

| Pause | What ends it |
| --- | --- |
| Restores and reverts reached `max_reverts_per_ticket`, or `max_reverts_per_hour` within 60 minutes | `resume`. The counts start again at zero |
| Main has a commit that is not settled | Settling it (section 8) |
| History was rewritten, or a check could not run three times | `resume`. The newest commit on main then becomes the settled one, as `by-hand` |

## 8. Something else is on main

1. **The settled commit is no longer part of main.** Someone rewrote the history. Pause and tell a person, with the id of the settled commit, so that they can bring it back. The bot never force-pushes.
2. **There are commits after the settled one.** Pause, and treat all of them together as one change: `head` is the newest commit, `base` the settled one. Start a review and run all checks.
   - All pass: settle it as `late`.
   - Not all pass: tell a person at once what is there, what failed, and how to sign for it. The approval `by-hand` on the newest commit settles it, whatever failed.
   - Nobody signs within `bypass_grace_minutes` of the first of these commits: restore. More than `max_commits_taken_out` waits for a person.

If a merge by hand is good, it passes and nobody has to do anything. If it is not, or if it touches a protected path, the person has the grace time. What was taken out stays in the history and can come back as an ordinary change.

The policy still comes from the settled commit, so a commit that weakens it cannot help itself through.

## 9. Hooks

In every agent session, hooks refuse:

- **Merging a pull request** or turning on GitHub's auto-merge, whether with `gh`, the REST or GraphQL API, or a connector's tool.
- **Changing main**: `git push` in any form that reaches it (`HEAD:main`, `+main`, `:main`, `--all`, `--mirror`, or a plain push from a branch that tracks it), and the API calls that write a ref, a file or a merge to it. Some of those use the default branch when none is named.
- **Making, moving or deleting** tags named `approve/`, `resume/` or `settled/`.
- **Changing the hooks** or their settings.

A hook that cannot tell what a command would do refuses it, and says how to ask for a merge instead. Hooks save honest agents from mistakes. An agent that works around them is caught by section 8.

## 10. What this cannot prevent

Without branch protection, anyone with write access can still push to main, force-push, or press the merge button. The gate notices this afterwards and undoes it.

- Bad code can be on main until it is found and the grace time is over. Deploy only from a commit with a valid `settled` tag.
- A secret or private data that reached main stays in the history after a restore. Replace the secret.
- Agents can delete tags. The bot has already noted the approvals it saw, and makes its own tags again. A person may have to sign once more.
- The code under test runs in the same process as its tests, so a hostile change can fake its own results. MG-12, the review and the protected paths make that harder, not impossible.
- Anyone with write access can hold up merging by pushing to main again and again.
- The gate guards main only. A hotfix that is released from its own branch relies on 2.4.1 and 3.1.2 of the lifecycle.
- A change to records only is merged without a review. The gate cannot tell whether the step that wrote it has passed its own gate.
- Whoever has the bot's key or a person's key can pass the gate.

## 11. Examples the pack needs

Each check needs at least one example for each of its three results. These should also be among them:

- A change that raises its own limits in `qa_policy.yaml`: judged by the old limits, and fails MG-14.
- A change that breaks the syntax of `qa_policy.yaml`, with an approval: fails MG-01.
- Code pushed after the review: fails MG-16. A log entry pushed after it, or main moving: still passes.
- A review report that the author wrote: fails MG-16.
- A second review of the same commit that no longer mentions a finding: the finding stays open.
- A refactoring without new tests: passes MG-11, and MG-12 decides.
- A test command that exits 0 after running no test: fails MG-05.
- An old security finding that was already on main: passes MG-09.
- A missing coverage report: `COULD_NOT_CHECK`.
- A receipt copied to another commit, and a `resume` tag used twice: not valid.
- A bad push followed by a good one: both are judged together, before the next merge.
- A merge by hand that passes, one that a person signs for, and one that nobody signs for.
- A branch that takes main in as its second parent, pushed to main: restored to the settled files.
- The label `revert-agent` on a change that tightened the policy: fails MG-14 without an approval.

## 12. Until it exists

`adoption.without_a_merge_bot` in the lifecycle applies: a session or CI workflow that is neither author nor reviewer looks up the conditions and merges when they all hold. It has no key, so there are no receipts and no signatures, and nothing stops an agent that ignores the rule. The README names a workflow that covers part of this today.
