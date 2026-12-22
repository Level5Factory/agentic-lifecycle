# Merge gate specification

What a tool has to check, take in, record and do so that the merge rules in [`lifecycle.yaml`](../lifecycle.yaml) hold without GitHub branch protection. The rules are in steps 2.3.1 to 2.3.5, in `Class_E_Broken_Main` and in the `qa_policy` template. If this file and the lifecycle differ, the lifecycle applies.

**Status: draft 1. Nothing here is built yet, so nothing enforces it.** It is meant to become a pack for Agent Verifier. It assumes no format for rule files or findings.

## 1. Parts

| Part | What it does | What it never does |
| --- | --- | --- |
| Checks | Read a change, the policy and the evidence, and give one result each | Change anything |
| Audit | Compares the commits on main with their receipts, and reports | Change anything |
| Bot | Starts reviews, runs the checks and the audit, then merges, reverts, reopens or pauses | Decide or change a result |
| Hooks | Refuse, in an agent's session, the commands that go around the gate | Count as evidence |

Because the checks change nothing, an author can run them before asking for a merge.

## 2. What a run takes in

| Name | Meaning |
| --- | --- |
| `head` | The exact commit that someone asks to merge |
| `base` | The newest commit on main when the run starts |
| `candidate` | `head` merged into `base`, built by the bot. Checks that run code run it on this, so the branch need not be updated each time main moves |
| `policy` | `qa_policy.yaml` from the last audited commit on main. Never from the change, and never from a commit without a receipt |
| `reviews` | The signed review reports for this change (section 5) |
| `approvals` | The signed tags of the people in `human_approvers` (section 5) |
| `state` | The last audited commit, whether merging is paused, and the recent reverts. The bot keeps it outside the repository |

Code from the change runs without the bot's key, without secrets, and without a token that can write.

## 3. Results

| Result | When | What follows |
| --- | --- | --- |
| `PASS` | The check ran and its condition holds | Goes on |
| `FAIL` | The check ran and its condition does not hold | No merge. It is not run again on the same candidate in the hope of a pass |
| `COULD_NOT_CHECK` | An input is missing or unreadable, a tool is missing, crashed or ran out of time, or the output makes no sense | No merge. The bot may try twice more, then tells a person |

- The change can merge only if every check gives `PASS`. A check that gave no result is `COULD_NOT_CHECK`.
- A crash of the tool itself must also read as `COULD_NOT_CHECK`, so the three results need different exit codes and none of them may be a shell's own error code.
- Each result names the check, `head`, `base`, the policy digest, the tool and its version, and for a `FAIL` the file, line and reason.

## 4. Checks

"Approvable" means that the condition also holds if a person approved `head` for that reason (section 5). Nothing else can stand in for a condition, and no approval helps against `COULD_NOT_CHECK`.

| Id | Check | `PASS` when | Settings in the policy | Approvable |
| --- | --- | --- | --- | --- |
| MG-01 | Policy | The policy parses, has every key of its template, and its keys and commands are not placeholders | | No |
| MG-02 | Not paused | Merging is not paused and no limit of the circuit breaker is reached | `circuit_breaker` | No |
| MG-03 | Merges cleanly | `head` merges into `base` without a conflict | | No |
| MG-04 | Build and types | The command exits 0 with warnings treated as errors | `checks.build_and_types` | No |
| MG-05 | Tests | The command exits 0, at least one test ran, and none failed | `checks.tests` | No |
| MG-06 | Tests kept | Every test that runs on `base` also runs on `candidate`: none is gone and none is newly skipped | `test_paths` | Yes, `tests-removed` |
| MG-07 | Lint and format | The command exits 0 in check mode and changes no file | `checks.lint_and_format` | No |
| MG-08 | Secrets | No finding in any commit from `base` to `head`, also when a later commit removes it | `checks.secrets` | No |
| MG-09 | Security | No finding on `candidate` that `base` does not have | `checks.security` | No |
| MG-10 | Diff coverage | The tests run at least this share of the added and changed executable lines. If there are none, it passes | `min_diff_coverage` | No |
| MG-11 | Tests fail without the change | With the change to the code taken away and its tests kept, at least one new or changed test fails. A change without code passes | `test_paths` | No |
| MG-12 | Tests catch mutations | The suite catches at least this share of small faults put into the changed lines. If there is no line to mutate, it passes | `test_audit` | No |
| MG-13 | Size | Added plus deleted lines are within both limits. Tests have their own limit, and lockfiles and generated files do not count. A binary file outside `generated_paths` is over the limit | `change_size`, `test_paths`, `generated_paths` | Yes, `size` |
| MG-14 | Protected paths | No changed path matches, counting the old and the new name of a renamed file | `protected_paths`, `protected_except` | Yes, `protected-paths` |
| MG-15 | Append-only files | Existing lines are unchanged, and new ones come after them | `append_only_paths` | No |
| MG-16 | Reviewed | See below | | Only a finding: `dismiss <finding_id>` |

Notes:

- **Paths** in the policy are matched as in a `.gitignore` file, from the root of the repository.
- **The code checks** are MG-04, MG-05, MG-07, MG-08 and MG-09. Sections 6 and 7 use that name.
- **Code checks and coverage.** The command comes from the policy, but the files it reads, such as `package.json` or a linter's settings, can come from the change. A project has to list those files under `protected_paths`.
- **MG-11.** A test also fails here when it only misses the code it imports. That proves little, which is why MG-12 exists.
- **MG-12.** The faults are picked from the changed lines with `head` as the seed, so that a second run picks the same ones. A run that never ends counts as caught. The ones not caught are listed.
- **Loosened assertions** cannot be found reliably without judgment. MG-12 and the review have to catch them.

**MG-16, Reviewed.** It proves that a review of this exact commit took place, not that the reviewer was right. It passes when all of this holds:

1. The reports carry the bot's valid signature, and name this repository and this change.
2. The first report covers the whole change. Each later one starts at the commit where the one before it ended, and the last one ends at `head`.
3. Each report lists what the reviewer was given, and that matches what the bot builds from those commits itself: nothing missing, nothing added.
4. Every session is new. None is the author's or an earlier reviewer's.
5. No BLOCKING finding is open. A later report has to list it as `FIXED`, or an approval has to dismiss it by its id.

The findings are a model's opinion. They can stop a merge, and a review without findings only means that the other checks decide.

**Reverts.** The bot can put a revert ahead of all other changes. It needs MG-01, MG-03, the code checks and MG-17, and no others, because it brings back a state that has already passed. Log entries that came with the change go too, and stay in the history.

| Id | Check | `PASS` when |
| --- | --- | --- |
| MG-17 | Pure revert | The files are exactly what `git revert` of the named commits on `base` gives |

## 5. Evidence

| Evidence | Form | Signed by |
| --- | --- | --- |
| Review report | `review_report.yaml` as in the lifecycle's template, kept outside the change, because committing it would change the commit it is about | The bot, which starts the review itself |
| Approval | A signed git tag `approve/<commit>` on the exact commit. Its message names the repository and each reason: `size`, `protected-paths`, `tests-removed`, `dismiss <finding_id>`, `by-hand` or `resume` | A person in `human_approvers` |
| Receipt | A block at the end of the squash commit's message | The bot |

A receipt holds what the audit needs to recognize the commit without asking GitHub:

```text
Merge-Gate-Receipt: 1
repository: owner/name
ticket: TKT-001
base: <commit that must be the parent>
head: <commit that was reviewed and checked>
tree: <tree of the candidate, which must be the tree of this commit>
policy: <sha256 of qa_policy.yaml>
reviews: <sha256 of each review report>
approval: <id of the tag object, or none>
checks: MG-01=PASS MG-02=PASS ...
signature: <the bot's signature over the lines above>
```

`base` and `tree` tie the receipt to one place and one content, so a copied receipt fits no other commit. A commit cannot contain its own id, so the receipt does not name it.

A commit that a person merged by hand gets the same block in a tag `receipt/<commit>` signed by the bot. Agents can delete or move tags, but not forge a signature, so a lost tag can delay a merge and never allow one.

The keys:

- The bot's private key is not a secret of the repository. Whoever can push a branch can add a workflow that reads those.
- A person's private key is never on a machine or in an account that an agent uses. If agents work under that person's GitHub account, only this signature tells them apart.
- The public keys are in the policy.

## 6. What the bot does

**Merge.** One at a time: take the next request, set `base` to the newest commit on main, run the checks, and squash-merge with `head` given as the expected commit. GitHub has no such guard for main, so the bot then checks that the new commit has the parent and the tree from its receipt. If main moved before the merge, it starts again. It asks nobody unless a check says so.

**After each merge.** Run the code checks on main again. If one fails, run it on that commit and on its parent:

| The commit | Its parent | Then |
| --- | --- | --- |
| Fails | Passes | Revert it |
| Fails | Fails | Main was broken earlier. Pause, and tell a person |
| Passes | Passes | Nothing is reverted. Report the check as unreliable |
| Either gives `COULD_NOT_CHECK` | | Pause, and tell a person |

**Revert.** Also when a merged pull request gets the label `revert-agent`. If the revert has a conflict or fails a check, pause and tell a person.

**Reopen.** After a revert, reopen the ticket, set it to `READY`, and attach the revert commit and the failure log with secrets removed. The next attempt starts a new branch from the reverted main.

**Pause.** Stop all merging except reverts when a limit of the circuit breaker is reached, or where this file says so. Only an approval with the reason `resume` on the newest commit of main ends it.

## 7. Audit of main

It runs after every push to main and at least once an hour, because a push can be missed. It starts at the last audited commit, or at `receipts_required_after` the first time. **Commits up to that one are left alone**, so switching the gate on reverts nothing. Audited commits are not looked at again, so a lost tag reverts nothing either. If `receipts_required_after` is empty, the audit is off.

If the bot loses its state, it starts at `receipts_required_after` again, and every commit that it then finds without a receipt waits for a person.

1. **The last audited commit is no longer part of main.** Someone rewrote the history. Pause and tell a person. The bot never force-pushes.
2. **The commit has a valid receipt:** the signature is the bot's, and the repository, parent and tree match. It is audited.
3. **It has none, but a person approved it as `by-hand`,** on the commit itself or, before merging, on the `head` that gives exactly this tree. Run the code checks. If they pass, write the receipt tag. If not, stay paused and let that person decide. A commit that a person signed for is never reverted automatically.
4. **It has none, and nobody signed.** Pause, and tell a person at once which commit it is and how to sign for it. If nobody signs within `bypass_grace_minutes`, revert it.

Unexplained commits are reverted together in one commit, newest first, and a merge commit against its first parent. More than `max_commits_reverted_at_once` waits for a person.

An unexplained commit may have changed the policy, the hooks or the CI. The bot keeps using the policy from the last audited commit until the matter is settled.

## 8. Hooks

In every agent session, hooks refuse:

- **Merging a pull request** or turning on GitHub's auto-merge, whether with `gh`, the REST or GraphQL API, or a connector's tool.
- **Changing main**: `git push` in any form that reaches it (`HEAD:main`, `+main`, `:main`, `--all`, `--mirror`, or a plain push from a branch that tracks it), and the API calls that write a ref, a file or a merge to it. Some of those use the default branch when none is named.
- **Making or deleting** tags named `approve/` or `receipt/`.
- **Changing the hooks** or their settings.

A hook that cannot tell what a command would do refuses it, and says how to ask for a merge instead. Hooks save honest agents from mistakes. An agent that works around them is caught by the audit, not by the hook.

## 9. What this cannot prevent

Without branch protection, anyone with write access can still push to main, force-push, or press the merge button. The gate notices this afterwards and undoes it.

- Bad code can be on main until the audit has run and the grace time is over. Do not deploy from a commit without a receipt.
- A secret or private data that reached main stays in the history after a revert.
- The code under test runs in the same process as its tests, so a hostile change can fake a passing result. MG-12, the review and the protected paths make that harder, not impossible.
- Whoever has the bot's key or a person's key can pass the gate.

## 10. Examples the pack needs

Each check needs at least one example for each of its three results. These should also be among them:

- A change that edits `qa_policy.yaml` to raise its own limits: judged by the old limits, and fails MG-14.
- A push after the review: fails MG-16. Main moving after the review: still passes it.
- A review report written by the author: fails MG-16.
- Tests that pass with and without the change: fail MG-11.
- A test command that exits 0 after running no test: fails MG-05.
- A receipt copied to another commit: not valid in the audit.
- A person's merge by hand, signed for before, in time, and never.
- A revert that also changes one other line: fails MG-17.
- A coverage report that is missing: `COULD_NOT_CHECK`, not `FAIL` and not `PASS`.

## 11. Until it exists

`adoption.without_a_merge_bot` in the lifecycle applies: a session that is neither author nor reviewer looks up the conditions and merges when they all hold. It has no key, so there are no receipts and no signatures, and nothing stops an agent that ignores the rule.
