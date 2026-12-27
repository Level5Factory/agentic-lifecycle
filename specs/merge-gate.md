# Merge gate specification

What a tool has to check, take in, record and do so that the merge rules in [`lifecycle.yaml`](../lifecycle.yaml) hold without the branch protection of a code host. The rules are in steps 2.3.1 to 2.3.5, in `Class_E_Broken_Main`, in `flow_rules` and in the `qa_policy` template. If this file and the lifecycle differ, the lifecycle applies.

**Status: draft 25. Nothing here is built yet, so nothing enforces it.** More than twenty reviews have gone through it, and each found faults. More of them will only show when the tool is built and the examples in section 11 are run. Section 13 lists what is known to be open. It is meant to become a rule pack for a separate checking tool. It assumes no format for rule files or findings.

## 1. The idea

At any time one commit on main is the **settled** commit: the newest one about which nothing is open. The design rests on three rules:

1. The bot merges only when the newest commit on main is the settled one. So a merge never builds on something unknown.
2. It merges one change at a time, and settles it before the next.
3. If anything else gets onto main, whoever put it there, one procedure deals with it (section 8), strictly one push after the other. Each is settled, or waits for a person, or main goes back to the settled commit.

Going back means a new commit with exactly the files of the settled one, so there is never a conflict and never a second kind of state to go back to. With a few exceptions in section 8, whatever goes out comes back by itself as a pull request, and what is good in it returns through the gate.

## 2. Parts

| Part | What it does | What it never does |
| --- | --- | --- |
| Checks | Read a change, the policy and the evidence, and give one result each | Change anything |
| Audit | Compares main with the settled commit, and reports | Change anything |
| Bot | Starts reviews, runs the checks and the audit, then merges, settles, restores, reopens or pauses | Decide or change a result |
| Hooks | Refuse, in an agent's session, the commands that go around the gate | Count as evidence |

Because the checks change nothing, an author can run them before asking for a merge. Where a review runs, in an agent's session or in CI, is for the project to choose. Sections 3 and 5 say what holds for it in either place. The other checks run in CI, such as GitHub Actions. The bot starts them itself, from the workflow in the settled commit. A host that starts workflows only by branch or tag, such as GitHub, gets the tag `settled/<commit>`. Agents can move tags, so the bot first sets a moved one back, and a run counts only if the host says that it ran that very commit. If that workflow fails or cannot run on `base` too, the bot takes the one in `head`, once `head` has the approval `protected-paths` that names this file. It asks for that one whatever the policy says. Logs and stored files show no finding of MG-08 or MG-09 in clear text, because in a public repository everybody can read them. Those reports are encrypted for the bot.

## 3. What a run takes in

| Name | Meaning |
| --- | --- |
| `request` | A pull request into main from a branch of the same repository. Marking it ready for review asks for the merge, and a draft asks for nothing. One from a fork is left to a person. It names its ticket. A change to records only needs none, and any other change without a ticket names the step that asked for it |
| `head` | The newest commit of that pull request when the run starts |
| `base` | The settled commit, which has to be the newest on main |
| `candidate` | `head` merged into `base`, built by the bot. Checks that run code run it on this, so the branch need not be updated when main moves |
| `policy` | `qa_policy.yaml` from `base`, never from the change. One exception repairs a faulty policy: if one of its commands fails or cannot run on `base` too, and `head` has the approval `protected-paths` that names this file, the version in `candidate` applies |
| `task` | The title and acceptance criteria of the ticket in `dev_backlog.yaml`, with every change to them since it was first `READY`, and the requirements and specification it traces to. For a change without a ticket, the gate and outputs of the step it names. For a push that names nothing, or whose ticket is not in the backlog yet, and for the request that brings it back, the living documents of the lifecycle. All of it comes from `base`, and only the ticket itself from `head` if `base` does not have it yet |
| `reports` | All review reports for this ticket, for this pull request, or for any commit between `base` and `head`. They come from `state`. The copies in the change are for readers, so changing or deleting one has no effect |
| `approvals` | The valid tags of the people in `human_approvers` (section 6) |
| `state` | What the bot keeps outside the repository: the settled commit and its results, pauses, open orders, restores and reverts, review reports, disputes, approvals it has seen, and which of them and of the reviews are used up, faults that the tests did not catch, tries, what a person was told and when, follow-ups that are still to be done, records that are not on main yet, each with an id, and the pushes to main |

The bot gives each command in the policy `base`, `head` and, for `test_audit`, the fault to try, in a run of its own for each. The command writes a report that a program can read. The pack says which formats it reads, and for which kinds of file. If a report is missing, the result is `COULD_NOT_CHECK`.

| Command | Its report has |
| --- | --- |
| `tests` | Every test with its full name and result, skipped ones included |
| `secrets`, `security`, `lint_and_format`, `build_and_types` | Every finding with its rule, file and line |
| `diff_coverage` | For each file, the lines that ran and the lines that could have run |
| `test_audit` | The result of each test without the code change, and for each mutation its place and whether a test caught it |

A report that gave `PASS` or `FAIL`, from a run that the bot started in the last 24 hours with the same `policy` and the same workflow about the same commits, or about a `candidate` built from the same `head` and `base`, is used again, except to scan `base` for MG-09 and to confirm a failure (section 8). Every run and every review session starts in a new environment. It has no key of the bot, no secrets and no token that can write. Nothing is carried over from another run, except a cache of dependencies that it can only read. It reaches no network except to fetch dependencies and, for a review session, its model. Something outside the environment adds the credentials for that. Where the place of a run cannot close the network, the result says `network: open`. It counts all the same. In a private project hostile code could then send out what it can read, so the bot tells the person once.

The bot has eight settings of its own, outside the repository: a private way to reach a person, the time limits for one command and for one review session (30 minutes each unless set) and for one fault in `test_audit` (30 minutes too unless set, and the limit for a command does not apply to all of them together), the longest time between two runs (60 minutes unless set), whether outsiders can or will read the repository (yes unless set), what a person allowed to go out although it is private (nothing unless set), and which files are generated from a signed one (all in `generated_paths` unless set, and it tells the person once that this is so).

## 4. Results

| Result | When | What follows |
| --- | --- | --- |
| `PASS` | The check ran and its condition holds | Goes on |
| `FAIL` | The check ran and its condition does not hold | No merge. It is not run again on the same candidate in the hope of a pass |
| `SWITCHED_OFF` | `switched_off` in `policy` names this part of `test_audit`, with a reason (step 2.3.3 of the lifecycle) | Goes on. The receipt and the `settled` tag say so |
| `COULD_NOT_CHECK` | An input is missing or unreadable, a tool is missing, crashed or ran out of time, or the output makes no sense | No merge. The bot retries as `Class_A_Transient` in the lifecycle says, then after an hour, and then each time after twice as long as before, but never more than a day. A new commit starts this anew. It tells a person the first time |

- A change can merge only if every check that applies gives `PASS`, or is `SWITCHED_OFF`. A check that gave no result is `COULD_NOT_CHECK`.
- A crash of the tool itself must also read as `COULD_NOT_CHECK`. The four results need different exit codes, and none of them may be a shell's own error code.
- Each result names the check, `head`, `base`, the digest of the policy, and the tool with its version. A `FAIL` also has the file, the line and the reason.
- Before the bot signs or publishes anything, it blanks out secrets. Where outsiders can read review reports, the program that `project.leak_check` in the adoption record of `base` names first looks through each, and through what is taken from it. If that finds something or cannot run, nothing of its text is published but the verdict, and a person is told in private. Beside it stand only the commits and the bot's own ids of the findings that the next point does not cover. The Builder gets the rest from a session that reviews the same commit again, as `flow_rules.going_public.programs` says.
- A `FAIL` of MG-08, a security fault that is on main, and a finding with `only_human_operator_closes` are named in nothing that is published, receipts, tags and records included, and a list of results that would show a gap there is left out. There it says only that the change or the commit waits for a person, that a person signed for it, or that main went back because a check failed. The bot tells that person the rest in private, and they pass on what the repair needs. In a project that outsiders cannot read, this is so for MG-08 only.

## 5. Checks

"Approval" names the reason for which a person can approve `head`, so that the condition holds all the same. No approval helps against `COULD_NOT_CHECK` before a merge. For a commit that is on main already, a `by-hand` does, except against MG-01 (section 8).

Every check also takes in `policy` and, where the last column names a reason, `approvals`.

| Id | Check | Takes in | `PASS` when | Settings in the policy | Approval |
| --- | --- | --- | --- | --- | --- |
| MG-01 | Policy | `candidate` | The policy in `candidate` parses, has every key of the template in the `lifecycle.yaml` beside it, and none of its commands and public keys is still the template's text | | None |
| MG-02 | Not stopped | `state`, `task`, `candidate`, `control_actions.yaml` on `base` | No pause is open, neither for all, nor for this ticket, nor for that of any push that went out, was reverted or was ordered out, if a commit that its pull request had, before or after, is between `base` and `head`, whoever put it there. No unresolved event has one of these tickets, its release or a changed file as its subject, unless the request says that it resolves that event and `resolved_by` there is not `Human_Operator`. The bot's own events do not count. None of these tickets is `CANCELLED`, `DEFERRED` or `BLOCKED` on `base`. A revert of the work of this ticket that the bot built passes in spite of the ticket's status and its pause. A change to records only always passes, unless it is the request that brings back a push whose ticket has a pause | | None |
| MG-03 | Merges cleanly | `head`, `base` | `head` merges into `base` without a conflict, and that changes something. In `append_only_paths` the new lines of both sides are kept, those of `base` first | `append_only_paths` | None |
| MG-04 | Build and types | `candidate` | The command exits 0, with warnings treated as errors | `checks.build_and_types` | None |
| MG-05 | Tests | `candidate` | The command exits 0, at least one test ran, and none failed | `checks.tests` | None |
| MG-06 | Tests kept | `candidate`, `base` | Every test that ran on `base` also ran on `candidate`: none is gone, none is newly skipped | `checks.tests`, `needs_human_operator` | `tests-removed` |
| MG-07 | Lint and format | `candidate` | The command exits 0 in check mode and changes no file | `checks.lint_and_format` | None |
| MG-08 | Secrets | The commits from `base` to `head`, `candidate` | No finding in any of them, even if a later commit removes it | `checks.secrets` | None |
| MG-09 | Security | `candidate`, `base` | No finding on `candidate` that `base` does not have, comparing rule, content of the line and how often it occurs in the file, whatever the file is called now | `checks.security` | None |
| MG-10 | Coverage | `candidate`, `base` | At least this share of the changed code lines that can run did run | `checks.diff_coverage`, `min_diff_coverage` | None |
| MG-11 | Tests need the change | `candidate`, `base` | With the changes to code taken away and the changes to tests kept, at least one new or changed test fails | `checks.test_audit`, `switched_off` (`without_the_code`) | None |
| MG-12 | Tests catch faults | `candidate`, `base`, `state` | The tests catch at least this share of small faults put into the changed code lines | `checks.test_audit`, `test_audit`, `switched_off` (`mutations`) | None |
| MG-13 | Size | `candidate`, `base` | Added plus deleted lines are within `max_test_lines` in tests, and within `max_changed_lines` in all other files. Records, lockfiles and generated files do not count. Any other binary file is over the limit | `change_size`, `needs_human_operator` | `size` |
| MG-14 | Protected paths | `candidate`, `base` | No changed file is in `protected_paths` or `lockfile_paths`, and no submodule or symbolic link changed | `protected_paths`, `lockfile_paths`, `needs_human_operator`, `generated_paths` | `protected-paths` |
| MG-15 | Append-only files | `candidate`, `base` | Existing lines are unchanged, and after them come only whole new entries. A YAML file, once read, also holds all old entries unchanged and in order, and then only new ones. With the approval, parts of the old text can be replaced by `[removed]`, and nothing else | `append_only_paths` | `blank-out` |
| MG-16 | Reviewed | `reports`, `task`, `head`, `base` | See below | | `dismiss-<finding id>` |
| MG-18 | Passed by its own step | `candidate`, `base` | If `functional_reqs.yaml`, `tech_spec.yaml` or `architecture_blueprint.md` changed, every role that decides its step (2.1.2, 2.1.3 or 2.2.3) has a `PASS` for the new content in `gate_log.yaml` of `base`, by `content_hashes`, decided after the last commit in `base` that changed the file, and no `FAIL` for it since. | | None |
| MG-17 | Revert on request | `candidate`, `base`, the commits to revert, `approvals` | See below. It applies only to such a revert | | `revert` |

What the words mean:

- **Paths** in the policy are matched as in a `.gitignore` file, from the root of the repository. **Records** are the files in `record_paths` that are in neither `protected_paths` nor `lockfile_paths`. So `planning/AGENTS.md` is none.
- **Changed** means different in `candidate` and `base`. A renamed file counts with both names.
- **Code** is every file in `code_paths` that is not in `test_paths` or `generated_paths`. These settings, and `record_paths` for records, are part of every check that speaks of code, tests or records. If no changed code line can run, MG-10 passes. If none can be turned into a fault, MG-12 passes. Without changed code, or without a new or changed test that exists in `candidate`, MG-11 has nothing to run and passes, and the result says so. Step 2.3.1 of the lifecycle asks for no more: "If the change has both code and new or changed tests, at least one of those tests fails with the code taken away." Whether such a change lacks a test is for the review (MG-16), which looks for each requirement for the test that would fail without it.
- **MG-04 to MG-12.** The commands come from the policy, but files they read, such as `package.json`, can come from the change. A project has to protect those files.
- **MG-06, MG-13 and MG-14** ask for no approval if `needs_human_operator` in the policy leaves out `removed_tests`, `change_size` or `protected_paths`. They pass, and the result lists what they found. If the key is missing, has no list or has another name in it, all three ask. A change to a file in `flow_rules.signed_files` of the lifecycle, or to one generated from it, fails MG-14 without the approval in any case. Section 3 says how the bot knows those files.
- **MG-06 and MG-09.** If `base` cannot run its tests or its scan, they compare with the last settled commit that could. MG-09 goes by the report, so an exit code that means findings decides nothing. The bot tells a person once, in private, of each finding that `base` already has, unless an open ticket covers it. If the code or the report says that the scan did not finish, that is `COULD_NOT_CHECK`. It scans `base` again each time, because a scanner can learn of new faults overnight.
- **MG-10.** A changed file of a kind that the report covers, that exists in `candidate`, has lines that can run and is missing from the report gives `COULD_NOT_CHECK`, because many tools skip files that were never loaded. The pack finds out from the file itself whether it has such lines. Files of other kinds have none.
- **MG-11.** A test also fails here when it only misses the code it imports. That proves little, so MG-12 has to pass too. If none fails, and the report has no result for at least one of them, for example because it cannot be built without the new code, that is `COULD_NOT_CHECK`, or `SWITCHED_OFF` if `switched_off` names `without_the_code`, which counts in no other case. If it names both parts and the policy has no command for `test_audit`, MG-11 and MG-12 are `SWITCHED_OFF` without a report.
- **MG-12.** The bot picks the faults from the changed code lines and a secret of its own, so the same code always gets the same faults. One that was not caught is tried again on every later version for the same ticket, in addition to `max_mutants` and counted in the total, until its line is gone. That makes trying again and again for easy faults expensive, not impossible. A run that reaches the time limit counts as caught only if the same tests without the fault need less than half of that limit. Otherwise the result is `COULD_NOT_CHECK`. The ones not caught are listed.
- **Loosened assertions** cannot be found reliably without judgment. MG-12 and the review have to catch them.

**MG-16, Reviewed.** It proves that a review of this exact change took place, not that the reviewer was right. A change to records only passes without one. For any other, the bot starts every review itself: a new session with the prompt `Independent_Review`, given only the files of `base`, of `candidate` and, in a later round, of the commit reviewed last, all without records but with the names of those that changed, `document_plan.yaml` and the standard in `project.writing_standard` of the adoption record as they stand on `base`, if there are any, what the documents rest on that the change touches or makes due, also if it is a record, `task` with what the change does to the ticket, the rules from `base`, the findings still open, whether people outside the project can read the change, and what a person allowed to go out in it. The session sees no commit messages, no description of the pull request and no git history. It notes in `state` exactly what it gave. The check passes when:

1. The reports of this pull request form a chain. One whose verdict is neither `BLOCK` nor `NO_BLOCKING_FINDING` has no place in it and is `COULD_NOT_CHECK`, so its review is tried again as section 4 says. The first covers the whole change, each later one starts at the commit where the one before it ended, and after the last one only records changed.
2. `task` and the rules (`lifecycle.yaml`, `qa_policy.yaml`, `guardrail_policy.yaml`, and each `AGENTS.md`, `AGENTS.override.md`, `CLAUDE.md`, `CLAUDE.local.md` and `GEMINI.md` that exists) are the same as those given to every session in the chain, and every line outside records that `candidate` adds to `base` or takes from it was shown to the chain as added or taken. If one of them changed, or if a revert on main makes the request bring back more than was reviewed, a new chain starts. If only `document_plan.yaml` or the standard for writing changed on main, none does, because 4.2 looks at each document that is due.
3. No BLOCKING finding is open, in any of `reports`, also those outside the chain. The bot gives every finding an id that is never used again. A finding closes when a later report, about a changed commit, says that its evidence was repeated and the fault is gone, but only for the pull request, or for main, whose chain has that report. A person can dismiss it. A finding with `only_human_operator_closes` is `DISPUTED` from the start, and only a person can dismiss it. Where outsiders can read, no tag may show that there is one. There the `resume` of the pause that it opened (section 7) dismisses it. On main `by-hand` does, and the bot tells the person so in private. This dismissal names no lines. It holds for its commit and all later ones, because later reviews look at what those add.

A new chain is given every finding of the others for this ticket that no person dismissed. The reviews of the commits on main after the settled one (section 8) form one chain too, so each looks only at what is new. That chain ends when one of them is settled. What is still open about it then goes into a ticket, and does not count against later commits. If they are taken out instead, their findings and dismissals go to the pull requests that bring them back. A dismissal holds while the lines that it, the finding and the evidence name stay the same. Once they change, the finding is `DISPUTED` again.

Whoever can write to the repository can dispute a finding with a comment that has nothing but `dispute <finding id>: <reason>`, on the pull request, or on the issue that the bot keeps for the ticket. The bot notes it in `state`, shows the reason to no reviewer, and asks a person once. While only disputed findings are open, what is missing is the approval. If the person refuses, they are open again.

The findings are a model's opinion. They can stop a merge. A review without findings only means that the other checks decide.

**MG-17, a revert that someone asked for.** It applies when the named commits brought code. The bot builds the revert itself. It takes back each push, the newest first, by a three-way merge of main with the commit before that push, on the basis of the commit after it, as `git revert` does. In records it takes nothing back. MG-17 passes when the change is exactly that outside records, and no tag of a person, for whatever reason and used up or not, is about one of those commits or the `head` in its receipt. MG-10, MG-11 and MG-12 then do not apply, because this code was on main before, and for MG-06 a test that came with the reverted commits does not count as gone if it fails without their code. A revert that takes back only tests, or that someone edited, is an ordinary change. A revert that brings work back, because it undoes a revert, is one too, also for MG-02. It reopens no ticket and does not count towards a pause.

## 6. Evidence

| Evidence | Form | Signed by |
| --- | --- | --- |
| Review report | `review_report.yaml` as in the lifecycle's template. The bot puts a copy in `verification/`, in a directory named after the ticket, with its records (section 7). The signature covers the bytes of the file with the value of `signature` empty | The bot |
| Approval | A signed git tag `approve/<commit>/<reason>` on that commit. The reason is one from section 5, or `by-hand` for a commit that is already on main. The signature on a commit approves nothing, because many people sign every commit they make, so the sign-off at step 0.3 needs such a tag too. The lifecycle allows more kinds of evidence (`flow_rules.human_decisions`), and this gate accepts fewer on purpose. A tag counts while it exists, so a person takes an approval back by deleting it. The bot compares the tags with those of its last run and notes the object ids of the ones that are gone. Those never count again, a new tag does | A person |
| Order to take out | A signed git tag `restore/<commit>` on a commit on main. It means the push that brought that commit (section 8), and stays open until that work is off main. If the request for it is closed, made a draft or changed, the bot builds it anew, and it tells the person whatever stops it. If that push has gone out already, the order is about its own newest request (section 8), or about the merge of that request if there is one. If its work is on main through another request, the bot tells the person which commit to order out instead. The order opens a pause for the ticket (section 7), unless that push is a revert that the bot built (section 7) and that took work out, because the order brings that work back. If that push is settled by then, it asks for a revert of it (section 7), and is also the approval `revert` | A person |
| Resume | A signed git tag `resume/<pause id>` on the commit from which to go on. The bot gives every pause a new id, so a tag works once | A person |
| Merge receipt | A block at the end of the squash commit's message. In the one for the bot's own records, `ticket` is `records`, which no ticket may be called, and `head`, `reports` and `approvals` are `none` | The bot |
| Restore receipt | The same block, with `restores: <the settled commit>`, the ticket of the push at fault, if any, and the failed check, finding or order in place of `ticket`, `head`, `reports` and `approvals`. It is never used for the bot's own records | The bot |
| Settled | A signed git tag `settled/<commit>`, whose message says how (`start`, `merge`, `late`, `by-hand` or `restore`) and lists the results of all checks, with those that were set aside, and the approvals that counted. For a restoring commit it repeats the results of the settled one. For a commit without a receipt, an entry in `gate_log.yaml` names this tag | The bot |

The message of a person's tag has lines of the form `name: value`: `repository`, then `file` for each file that a `protected-paths` approves, `commit` for each older one that a `by-hand` or `resume` keeps, `lines` for each place that a `dismiss-` relies on, and `return` as section 8 says. A file that is not named is not approved. The name inside a signed tag has to be the name of the ref that points to it, and commit, reason and pause are read from there. So a signature given for one purpose is worth nothing for another.

An approval or a review of a commit stays valid while only records change after it. Except for a dismissal (section 5), it is used up once a push with it is settled or has gone out. The receipts and the `settled` tags show that too, if the bot has lost its `state`. On main it counts only for a push that starts at the settled commit, and only if the files at its end are exactly those of that commit, or of that commit merged into the settled one without a conflict and without another change. So nothing is lost if a person presses the merge button, and nobody approves an older push without knowing it. `by-hand` is stricter: it holds for exactly the commit it names. That commit contains the older ones, so the message of the tag has to name those that are not settled. Without them it does not count, and the bot says what is missing.

The merge receipt:

```text
Merge-Gate-Receipt: 1
repository: owner/name
ticket: <the id of the ticket, or none; records for the bot's own records>
base: <the parent of this commit>
head: <the commit that was checked; none for the bot's own records>
tree: <the tree of this commit>
policy: <sha256 of qa_policy.yaml>
reports: <sha256 of each review report, or none>
approvals: <ids of the tag objects, or none>
checks: MG-01=PASS MG-02=PASS ...
signature: <the bot's signature over the lines above>
```

`base` and `tree` tie it to one place and one content, so a copied receipt fits no other commit. A receipt that does not match counts as none.

The keys:

- The bot's private key is not a secret of the repository. Whoever can push a branch can add a workflow that reads those. If agents work through a person's account at the code host, the bot runs where that account does not reach.
- A person's private key is never on a machine or in an account that an agent uses. If agents work under that person's account, only this signature tells them apart.
- The public keys are in the policy. A change to them is a change to a signed file, so it always needs a signature with an old key.

## 7. What the bot does

**Switching it on.** A person gives the bot, outside the repository, the name of the repository, the commit to start from, their public key, and a private way to reach them. That commit has to be on main, pass MG-01, and have a policy that has this bot's public key and that this person approves with a `protected-paths` tag on that very commit. MG-04, MG-05 and MG-07, and MG-08 for its files, have to pass on it, because otherwise nothing could merge afterwards. The scan of MG-09 has to give a result, and all that it finds there counts as old. The commit then becomes the settled one, recorded in `gate_log.yaml` with the subject `merge-gate-start`. It and all older ones are left alone. The bot does not carry out orders from before the start, and lists them to the person. A later order about an older commit becomes a ticket for the Builder, and the person is told. Every pause in the history of `control_actions.yaml` is open again, unless a `resume` tag ended it or the person now says that it is over. If the bot loses its state, a person switches it on again in the same way, and open pull requests are reviewed anew.

**The loop.** It runs after every push, and at the latest when the time between two runs is over. Only one runs at a time.

1. Do the follow-ups that `state` still lists. Each names the commit it belongs to. If neither main nor the list of pushes (section 8) has that commit, the push never happened, so drop it. Look first whether it was already done.
2. Look for orders to take something out that are new or still open (section 6) and not void (section 8), and read the list of pushes (section 8). If someone rewrote the history, or the newest commit on main is not the settled one, do section 8. Go on only when it is.
3. Take the next request: one that records an event in `control_actions.yaml` first, then reverts that someone asked for, then the others in the order they came. After each of those, one change to records only has its turn before the next. Run the checks, the cheap ones first: MG-01 to MG-03, MG-13 to MG-15 and MG-18, then the commands. If MG-16 needs a review, and nothing else is missing but an approval or the end of a pause that may be about a leak in a request (section 7), start it, and take the next request until it is there. The draft and the status `BLOCKED` that come with such a pause do not stop the review, and end with the last of these pauses.
4. If a check does not pass, write the results to the pull request and take the next request. This one gets another turn when it has a new commit, report or approval, the `PASS` that MG-18 misses is on main, what stopped it has ended, something other than records changed on main, or the wait after `COULD_NOT_CHECK` is over (section 4). A conflict, a change that no longer changes anything, a missing approval, a missing `PASS` for MG-18, a pause, the status of the ticket, or a test or finding that fails on `base` too, uses up no attempt. All failures on `base` get one ticket together for their repair, and do not keep the bot from asking for an approval or starting a review.
5. If all pass, and the pull request is still open and ready and its newest commit is still `head`, build one commit with the parent `base`, the files of `candidate` and the receipt. If a pause has opened or an order has come since, or an approval is gone, start again at 1. Note the follow-up "close the pull request with a link to the commit, if its newest commit is still `head`", and push the commit to main **without force and only if main is still at `base`**. GitHub then shows the pull request as closed, not as merged, so other tools have to look for the receipt. Then start again at 1, so that section 8 settles it.

Whenever a push to main is rejected: if main has moved, start again at 1. If not, that is `COULD_NOT_CHECK`.

**Asking a person.** The bot asks when nothing but an approval is missing, a finding is disputed, a pause opens, something could not be checked, or section 8 says so. It asks once for each case, on the pull request or on an issue. On every finding of MG-08, on any branch, it asks a person at once, in private, to revoke the secret. For a finding with `only_human_operator_closes`, it tells them in private which commit waits, and again for each new one that only such findings and their pauses hold up, so that a session can review it again and tell them what was found. Where outsiders can read, an open request with either becomes a draft and gets a pause for each finding (section 7), and with the next commit another one if that ended and its finding is still open.

**Records.** The bot collects what it has to record: each failed attempt, one for each `head` and step, with the checks that failed, and each late settlement for `gate_log.yaml`; each pause, its end, and each check that could not run for `control_actions.yaml`, resolved once its cause is gone; and the review reports. It puts them on main in a commit that has nothing else, which takes the same way as any change to records only. It does so an hour after the first of them. If a check fails on it, it stays off main and a person is told. The bot first looks for the same record on main, id and content, so none is there twice. It writes nothing to a branch. Where this text says that the bot opens a ticket, it opens an issue, and the Planner puts it into the backlog.

**Reopen a ticket.** Unless it is cancelled or deferred, or blocked for any other reason than a pause that has ended, reopen its issue with a link to the restoring or reverting commit and the failure log. The Planner sets the ticket back to `READY`. The next attempt goes on from the draft that section 8 opens, or after a requested revert from a new branch.

**Revert on request.** When a pull request whose commit is on main gets the label `revert-agent`, whether GitHub shows it as merged or as closed, or when a person orders a settled push out, build the revert (MG-17), open a pull request with it, and take the label off. It names the reverted ticket, and the review judges it against the request to revert, not against the ticket's criteria. Once it is settled, reopen the ticket, unless it has a pause. If the revert conflicts outside records, or fails a check other than MG-02 and MG-18 that no approval lifts, for example because later work needs what it takes out, open a ticket for the Builder and tell the person. If a `PASS` for MG-18 is missing, the revert waits for it, and the Builder asks for it. If there is a `FAIL` in its place, the bot tells the person. Whoever sets the label only asks for a change and gets no more power than that.

**Pauses.** While one is open, nothing that it is about merges, except changes to records as MG-02 allows. Section 8 goes on working.

| Pause | What ends it |
| --- | --- |
| A person ordered a push out, or an open request may hold a leak. This one is only for the ticket of that push or request, or for the request itself if it has none. The bot asks what should happen to the work, names the pushes that build on it, and the Planner sets the ticket to `BLOCKED`, unless it is cancelled or deferred or, for a leak in a request, implemented | `resume`, if the work is to go on. For a push, on any commit of main or of a pull request for its ticket. For a request, only on the commit that may hold the leak or on a later one of that request, also if it is closed by now. If a finding with `only_human_operator_closes` opened the pause, this dismisses it, and no other (MG-16). A `resume` on any other commit has no effect, and the bot tells the person so in private. The bot then reopens the ticket, if there is one that is not implemented. Any other answer leaves the pause open. If the ticket is cancelled or deferred, its event is recorded as resolved, so that it does not hold up a release, and the pause still holds |
| Restores and reverts, counted from the receipts on main, reached `max_reverts_per_ticket`, or `max_reverts_per_hour` within 60 minutes. This one is for all. Tickets for the same work count as one. What a person ordered does not count, nor do the bot's own records, nor does reverting the work of a cancelled or deferred ticket | `resume`. The counts start again at zero |
| An unresolved event that the bot did not write, and that is `Class_D` or has `resolved_by: Human_Operator`, is in `control_actions.yaml` on main, or in a request that changes only records. A `Class_D` event is for all, and so is any whose subject is not a ticket. Any other is for its ticket. A ticket on main that is `BLOCKED`, `DEFERRED` or `CANCELLED`, and whose `status_reason` says that `Human_Operator` ordered it, counts as such an event. The bot notes the event when it first sees it, so changing the file later has no effect | `resume`, or for an order to defer also a new `cycle_id` in `alignment_manifest.yaml` on main, a protected file |
| Someone rewrote the history of main (section 8). This one is for all. The bot tells a person the id of the commit that was there before, so that they can bring it back, and never force-pushes itself | `resume` on a commit of main that passes MG-01. It becomes the settled one, as `by-hand`, so its message names what was not settled before it, and the pushes count from there, whether GitHub lists it or not |

## 8. Every push to main

**What was pushed.** GitHub lists every push to main, merges included, with the commit before it and the commit after it (`GET /repos/{owner}/{repo}/activity?ref=main`). So a push counts as one, however many commits it brought, and the parents of a merge commit do not matter. If the list shows a force push, or a push that does not start where the one before it ended, or if main no longer has the settled commit, someone rewrote the history: open that pause and stop. If its newest entry is not the newest commit on main, the list is late, and that is `COULD_NOT_CHECK`. After a day of that, open the same pause.

**Signatures first.** Look for new `by-hand` and `restore` tags. A `by-hand` counts only on the last commit of a push. On another one, or one that has gone out already, the bot tells the person so. One that counts keeps that commit and those that its message names. If a later signature orders one of those out, it does not count. An order is void if a later `by-hand` keeps its push. The time inside the signed tag decides which is later. First settle what a `by-hand` keeps, and then, if an order is left, go back at once. If a person wants to order one push out and keep older ones, the bot tells them to sign for those too.

**One after the other.** Then judge the oldest push that is not settled, as one change against the settled commit: that one is `base`, and the last commit of the push is both `candidate` and `head`.

1. **Run the checks.** With a valid merge receipt whose `base` is the settled commit, those are MG-04, MG-05, MG-07, MG-08 and MG-09, because the receipt proves the rest. Otherwise they are all except MG-03, and the bot starts a review as soon as no failure of another check counts (step 2). The ticket is the one that the commit or its pull request names. If there is none, and the push changed more than records or a person orders it out, the bot opens one.
2. **Confirm each `FAIL`** of MG-04, MG-05 or MG-07. Run the check until it has given `PASS` or `FAIL` three times on this commit and three times on `base`, and compare test by test and finding by finding, as MG-09 does. Whatever fails without a named test or finding, such as a package that does not build, is compared in the same way. What is there every time here and never on `base` counts. What is there every time on both is set aside, with a ticket for the repair. What comes and goes is set aside, with a ticket for the unreliable check that names this commit if the check never failed before it. A `FAIL` of MG-10, MG-11 or MG-12 counts if it comes three times out of three. A `FAIL` of MG-02 or MG-18, or one that an approval from section 5 would lift, only makes the commit wait. So does one of MG-08 where people outside the project can read main, until a person says what is to go, because taking a leak off main does not take it back. Every other `FAIL` counts.
3. **Give it one of three states.** The first line that fits decides, and if none does, it is clean. Look for signatures once more before you act on that, and if there is a new one, start again.

| State | When | What the bot does |
| --- | --- | --- |
| Clean | It has a `by-hand` that counts, and passes MG-01, which no signature replaces | Settles it, with all before it. It is `base` for the next push. If a person signed before every check and the review had run, the tag says which are missing. They run all the same, as a follow-up, and a second tag `settled/<commit>-late` then has their results. The person is told of each `FAIL` and each BLOCKING finding, and all findings get a ticket |
| Bad | A failure counts, or a BLOCKING finding is open that is not disputed | If main has only the bot's own merge after the settled commit, goes back at once. Otherwise it tells a person what failed, what would go out, and how to sign for it, or that no signature can help because MG-01 fails. It judges the next push together with this one, because that may have repaired it. If something still counts against the two, it goes back when `bypass_grace_minutes` have passed on its own clock since it told that person. What was pushed before that is judged first. If nothing counts against main any more, the pushes judged together are clean, or wait for what is missing, such as a review, and the next failure has a time of its own. Otherwise later pushes do not start that time anew |
| Waiting | MG-02 or MG-18 fails, MG-08 fails where outsiders can read main, an approval is missing, a finding is disputed, or a check could not run | Asks a person for `by-hand` or `restore`, and waits as long as it takes. The pushes after it wait too, but the bot runs MG-04, MG-05 and MG-07 on the newest commit and tells the person at once if one fails there. A review that is under way is no reason to ask. Tries again what could not be checked, as section 4 says, but at least once an hour |

**Going back.** Build a commit on top of main with exactly the files of the settled commit, and a restore receipt. Note the follow-ups below and "publish the failure log". Then push without force, and only if main is still where it was. The new commit is settled from the start. Tell the person what went out.

**What comes back.** First run MG-08 on every push that went out. Then each gets a pull request with its ticket and with exactly what it changed, as new commits on the restored main. If its change cannot be made there exactly as it was, it builds on earlier ones that went out. Then its pull request has those too, and is a draft until they are settled on main or their ticket is implemented, deferred or cancelled. After that, the bot makes it anew from main in the same pull request, with only its own change, and marks it ready, unless one of the reasons below keeps it a draft. If it cannot, or if somebody added commits, it stays a draft, and the bot opens a ticket for joining them, or for doing the work again without what was cancelled. Changes in `append_only_paths` stay out of all this. The bot puts the added lines back with its records, without what was blanked out with an approval since, except those that a later push changed without an approval, those of a push that a person ordered out or that has a finding of a leak, and of one with whose lines, tried alone, a check fails. Those it shows to the person in private. A push that changed nothing else gets no pull request, nor does a revert that the bot built and that took work out, if a person ordered that revert out. If the approved blank-out (MG-15) of an older entry went out, the bot opens a request that makes it again, and tells the person in private that the old text is back.

- **As a draft:** the push at fault, whose ticket is reopened (section 7), a push that a person ordered out, whose ticket has a pause, and one whose ticket is cancelled, deferred or blocked, unless it is a revert that the bot built. Without an order, the oldest push is the one at fault, because otherwise it would be settled or waiting.
- **As a ticket only,** which says no more than section 4 allows: a push with a finding of MG-08 or an undismissed one with `only_human_operator_closes`, one whose newest order has the line `return: ticket`, for work that is to be done anew, and any that builds on it. If MG-08 cannot run, the push waits until it can. A person is told. Where outsiders can read, the bot names this line whenever it tells a person what would go out or asks for an order, and says in private that it is meant for work with a leak that no check has found, and that the order, which everybody can read, must not say so. If the push came back as a draft already, a newer order with the line closes that.
- **Ready:** all others. They are requests like any other. A good one is merged without a person's help, and one that lacks an approval asks for it. If a restore made its `PASS` for MG-18 too old, it waits for a new one, and the bot opens a ticket for that, because there may be no Builder at work on it.

So a good merge by hand passes, and nobody has to do anything. The policy comes from the settled commit, so a commit that weakens it cannot help itself through. A secret stays in the history whatever comes later, so after a finding of MG-08 a commit that was pushed by hand stays only with a signature. Where outsiders can read main, it waits until a person has decided.

## 9. Hooks

In every agent session, hooks refuse:

- **Merging a pull request**, turning on GitHub's auto-merge or opening a merged one again, whether with `gh`, the REST or GraphQL API, or a connector's tool, or a script that does this from a session.
- **Changing main**: `git push` in any form that reaches it (`HEAD:main`, `+main`, `:main`, `--all`, `--mirror`, or a plain push from a branch that tracks it), a change of the default branch or of the repository's settings, and the API calls that write a ref, a file or a merge to it. Some of those use the default branch when none is named.
- **Making, moving or deleting** tags named `approve/`, `restore/`, `resume/` or `settled/`, also with `git push --tags` or `--follow-tags`, or by way of a release.
- **Changing the hooks** or their settings.

A hook that cannot tell what a command would do refuses it, and says how to ask for a merge instead. It refuses a plain `git push` with the advice to name the branch. The hooks come on when the bot does, because until then sessions merge (section 12). Hooks save honest agents from mistakes. An agent that works around them is caught by section 8.

## 10. What this cannot prevent

Without branch protection, anyone with write access can still push to main, force-push, or press the merge button. The gate notices this afterwards.

- Bad code can be on main until it is found and the grace time is over. Deploy only from a commit whose `settled` tag lists results, and nothing but `PASS` and `SWITCHED_OFF`, and only once nothing that was signed for early (section 8) is still to run.
- Outsiders who know these rules can guess from `return: ticket`, or from a pause without an order, an event or a count, that a leak may be the reason. So a person can use that line too for any work that is easier to do anew.
- Agents can delete and move tags. The bot sets its own right again. A person may have to sign once more. If an agent puts an approval back that a person deleted, before the bot saw that or after it lost its `state`, it counts.
- The code under test runs in the same process as its tests, so a hostile change can fake its own results. MG-12, the review and the protected paths make that harder, not impossible.
- Anyone with write access can hold up merging by pushing to main again and again, or by disputing a finding about their own push, which then stays until a person decides. A bad push also takes the good ones along that came after it, until their pull requests are merged. If one of those works only together with a push it does not touch, its request fails until somebody joins them.
- A person who closes a pull request stops it only until someone opens it again, or makes a new one. If agents use that person's account, nobody can tell who did.
- An author can leave a finding behind by putting the same work under another ticket, or under none, on a new branch with new commits. The new review has to find the fault again. Work that a person ordered out can come back in the same way, and its reverts are counted anew.
- A test of older code goes with a requested revert if it is in the same file as tests of the reverted code. The review has to notice.
- The gate guards main only. A release from its own branch relies on 2.4.1 and 3.1.2 of the lifecycle.
- A change to records only is merged without a review. The gate cannot tell whether the step that wrote it has passed its own gate. The status of a ticket is a record too. An order of a person holds all the same, because it opened a pause (section 7), but not if `status_reason` did not say who gave it. Nor can the gate tell that a change deletes something nobody asked to delete, such as a permission check. Only the review can notice.
- Whoever has the bot's key or a person's key can pass the gate.

## 11. Examples the pack needs

Each check needs at least one example for each of its results. These should also be among them.

Requests:

- A change that raises its own limits in `qa_policy.yaml`: judged by the old limits, and fails MG-14. One that repairs a command which cannot run on main, or fails there: a ticket is opened, the approval is asked for, and then it is judged by its own version. One that breaks its syntax, with an approval: fails MG-01.
- Code or a `planning/AGENTS.md` pushed after the review: fails MG-16. A log entry pushed after it, or main moving: still passes. A line that changes the result of the last log entry, or a second `entries` key at the end that hides the first: fails MG-15. Any commit pushed during the run: not merged in this run.
- A project without a tool for mutations: `SWITCHED_OFF` in the result, the receipt and the tag. One that names `tests` under `switched_off`: MG-05 runs all the same. One that names `without_the_code`, where the tests can be built without the new code and pass: fails MG-11. With both parts under `switched_off` and no command for `test_audit`: `SWITCHED_OFF` for MG-11 and MG-12. A policy without `needs_human_operator`, or with a name in it that nobody knows: all three reasons ask. Without `protected_paths` in it, a workflow merges like any other file, and `qa_policy.yaml` still fails MG-14.
- A `tech_spec.yaml` that goes back to an older version which once passed: fails MG-18 until 2.1.3 passes it again. A log entry with a leak in it that a person allowed to blank out: passes MG-15, and fails if one more word changed. If that goes out with a bad push, a request makes it again.
- A report that the author wrote, changed or deleted: no effect. One with the verdict `NOT_RUN`: `COULD_NOT_CHECK`. A request that contains the commits of another change, which was reverted after the review: not merged while that ticket has a pause, and otherwise reviewed anew.
- A second review that no longer mentions a finding, or a pull request that then names another ticket: the finding stays open.
- Changed acceptance criteria: a new chain starts, with the open findings. Loosened before the first review: the reviewer sees the old ones.
- A test command that exits 0 after running no test: fails MG-05. An old security finding: passes MG-09, and a person is told in private.
- A deleted or renamed code file, and a change only to files that coverage cannot measure: pass MG-10. A change that only deletes a permission check, without a test: passes MG-11, whose result says that nothing ran, and the review gets it. A missing coverage report: `COULD_NOT_CHECK`. The same for faults that run into the time limit, where the tests alone need almost as long.
- A receipt copied to another commit, a `resume` tag used twice, and a `size` approval renamed to `by-hand`: not valid. A protected file changed in a commit that the person signed, without a tag: fails MG-14.
- A finding that a second pull request for the same ticket no longer shows: still open for the first.
- A pull request during a `Class_D` halt, also one that starts during the run, also after someone deleted the event from the file: not merged. The same for a ticket that a person had cancelled, and that a change to records set back to `READY`.
- A request that waits for an approval, with nothing else happening: no new commit on main, and no command runs again.
- The bot's own records, where the formatter does not accept them: they stay off main, and no merge is taken out.
- A code file with only types, and a script that coverage cannot measure: pass MG-10.
- A pull request from a fork: not taken. A push that the server refuses although main has not moved: no endless loop.
- The label `revert-agent` on a change that tightened the policy: fails MG-14 without an approval. On a merge commit whose first parent was not main: takes back the right side.

Pushes to main:

- Two good ones of 200 lines each: both settled, one after the other. Good, then bad: only the bad one goes out. Bad, then repaired: settled together. Repaired, but by a push that lacks an approval: both wait.
- Lacks only an approval: waits, and so does all that comes after it, good or bad. A check crashes, or a pause is open: waits.
- Has an open BLOCKING finding: goes out unless a person signs in time, and comes back as a draft. With an unrelated good push on top: both go out, and the good one comes back without a person's help.
- The bot's own merge fails on main: goes out at once. After a person merged something good on top: after the grace time, and that comes back.
- Two bad pushes: both go out. Where the second builds on the first, or takes part of it back: it stays a draft until the first one is settled on main, and then changes exactly what it changed before. One that names no ticket, or changes a file signed at step 0.3, comes back like any other.
- An order on a push that waits, with a good one on top: both go out at once. The first comes back as a draft that nothing merges before a `resume`, also inside the request of another push, or if it builds on one that is merged meanwhile. The other one is merged again. After a `by-hand` on the same commit: the later one counts. On a revert that took work out: that work is on main again, and the revert does not come back. On work that came back through a revert: it is out, and merges only after a `resume`. Two orders: both are carried out. On a settled push: a revert, also if somebody closes its request, or a ticket for the Builder if later work needs it. The person says that the work is to be cancelled: nothing with it merges. On one that is out already: its request becomes a draft, also during its run.
- A person approves a pull request and then deletes the tag, also if an agent puts it back: not merged. One that was merged, undone by a later one and opened again: needs a new review and a new approval.
- The change of an approved pull request on main, on top of a push that lacks an approval, merged or as a fast-forward: both wait.
- Signed for in spite of a finding, and then an unrelated good push: that finding does not count against it.
- Breaks ten tests while an older one fails: the ten count, the older one does not. A second failure, found after the first was repaired: has its own time. Has a test file that does not compile, so that no test is named, also while an older test fails: counts.
- `by-hand` on a commit, and then a push that empties a log: the second is judged on its own. `by-hand` before the tests have run, and then they fail: the person is told, a ticket is opened, and nothing is deployed before that.
- A force push that drops a merge, settled or not, also during a run: a pause.
- A merge commit whose first parent is not the old main, on the first and on a later run: one push, judged as one change.
- A secret that was pushed and removed again: a person is asked to revoke it. In a public project main waits, and in a private one it goes back.
- A finding that says only that the commit waits for a person: it waits, whatever a later review says, and nothing public names the reason. If the push goes out, for this or anything else, it comes back as a ticket only, and its log entries do not come back.
- A review report with a name from the private lists: only its verdict, commits and ids are on main.
- A leak in an open request: a draft, and no other request for that ticket merges before the person has decided, once. A commit that takes it out: reviewed although the pause is open. The person lets it go with a `resume` on it, and no tag, receipt or record names a finding.
- Two of those in one request, and a `resume` for the first: the other finding and its pause stay, and so do the draft and `BLOCKED`. A `resume` on main, on an older commit, or on another request for the same ticket: no effect, and the person is told. The same request closed, and a clean one open for the ticket: a `resume` on a commit of the closed one ends the pause, and the clean one goes on. A request without a ticket: only that one is held up. A secret that is still there after the `resume`: a new pause with the next commit.
- A push that comes back, and whose `PASS` for MG-18 the restore made too old: waits for a new one, and a ticket asks for it.
- A new `tech_spec.yaml` without a `PASS` in the log: waits for a person, because no entry can reach main before it is settled.
- A moved `settled` tag: set back, and no run of the other commit counts.
- The bot stops before or after any of its pushes, or main moves in between: at the next start it does what is left, once, and nothing for a push that never happened.

## 12. Until it exists

`adoption.without_a_merge_bot` in the lifecycle applies: a session that is neither author nor reviewer looks up the conditions and merges when they all hold. It has no key, so there are no receipts and no signatures, and nothing stops an agent that ignores the rule.

## 13. Known to be open

The builder decides these, or asks for a rule in the lifecycle:

- **Cost.** Every merge runs all commands twice, before it and on main, and every commit for records once more. Twenty slow faults in MG-12 can keep the only run busy for hours. A limit for all of them together is missing, and so is a look at main in between. Confirming a failure takes six runs, and what comes back after a restore takes a full run and a review each, and one more for its log lines. What was signed for early runs before the bot looks for new orders. A push by hand that waits for a person holds up everything after it, records and reverts too.
- **Failing requests** are checked again whenever main moves, also when the failure cannot depend on main, and with each new commit, also when the attempts of `Class_B_Gate_Failure` are used up.
- **Code without a new test**, such as a tidied function or a deleted one, is left to the review (MG-11). A program cannot tell it from new behaviour that lacks a test. To stop it, the lifecycle would have to ask for a person's approval each time.
- **Keys of the report template** for the repository and the pull request are missing. Until the lifecycle has them, the bot notes both in `state`.
- **A possible leak in a request that was closed**, because the work goes on in a clean one. The `resume` that lets the ticket go on has to be on a commit of the closed one, and dismisses the finding there too. If somebody opens that request again, the finding does not stop it. So the bot says this to the person in private when it asks for that `resume`. A way to sign only for the clean one is missing.
- **A secret on a branch** keeps failing MG-08 after it was removed. The work has to move to a new branch.
- **Other code hosts.** The words and calls here are those of GitHub, as an example. All of them belong in one small part of the tool, so that another host can take its place. It has to offer changes with drafts, labels and comments that show their author, a result for each commit, and a list of pushes. GitHub's documentation does not say for how long that list is kept or how soon entries appear, so the bot notes them in `state`. Its free plan may have no drafts in private repositories. A label has to stand in there.
