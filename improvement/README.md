# How this repository improves itself

The maintainer asked on 2026-12-27 that this happens periodically and always: look at the state of the art and extend it, look back at our own work, and measure whether it gets better. A session does one small pass a week. This file says how. [`evidence.yaml`](evidence.yaml) holds the questions that we watch, with what is known about each.

The rules for projects are in [`lifecycle.yaml`](../lifecycle.yaml). This folder is only about work on this repository.

## One pass

1. **Finish first.** If the pull request of the last pass is still open, that is the whole pass.
2. **Look back.** Read what was merged since, the [review records](../verification/reviews), and the open feedback. Then take each change whose day to look again has come. It stays if its measure got better, and otherwise the pass proposes to take it back. Name the one thing that cost most, or was found late.
3. **Look outside.** Take one question from `evidence.yaml`: the one whose date or trigger came first. Look for what would change the answer, and for what speaks against it. Open every source that you name. If none is due, leave this out, unless step 2 raised a question that belongs in the list.
4. **Look further.** If nobody has the answer, and four short runs or fewer could tell us something, propose that experiment. Write down before it which result decides for what.
5. **Decide.** At most one change. It names its measure, the value now, the value expected, and the day to look again. Taking a rule out, or making one simpler, comes before adding one, because every agent pays for every rule that it reads.

If nothing is worth changing, nothing changes and there is no pull request. That is a good result too.

## What keeps it small

| Limit for one pass | |
| --- | --- |
| Sessions | One, without helpers, apart from the one that looks for leaks before a push and the one that reviews |
| Time | 45 minutes |
| Searches and opened pages | 8 and 5, for one question. It ends sooner if two searches in a row bring nothing that would change a decision |
| Changes | One, in a pull request of at most 300 changed lines |

At a limit, the pass stops and writes down where it is. After two passes in a row that change nothing, there is one every second week, and after four, one every fourth. A measure that gets worse, or new feedback, brings back the weekly rhythm.

## What we measure

Nobody gets one of these as a target, and they are never one number. Whoever is measured does not change what counts them. Fewer than 20 cases of a kind prove nothing.

| What | From where | On 2026-12-27 |
| --- | --- | --- |
| Rounds of review for each change | `verification/reviews/` | Pull request 1: 15, 3: 26, 4: 25. The ones after them: 1 to 8 |
| Rounds that the review on GitHub added | [`agent-cognition measure`](https://github.com/Level5Factory/agent-cognition#find-out-whether-something-helps) with `--branch main` | 1 to 7 for each merged change, 2 in the middle |
| Changes that were reverted, or repaired within 14 days | The same command | Unknown until 14 days have passed |
| Ways back between steps that nothing ends | A check of `lifecycle.yaml` that is still a draft | 18 |
| What a project says about using the lifecycle, in words | Feedback issues | None yet |

## What the first pass found

- **Fact:** the record of pull request 3 says that from round 5 on most serious findings were in the corrections of the round before, and that patching did not help, but making the rule simpler did. The rules allowed two retries, and we took 26 rounds.
- **Inference:** a sign that asks for a simpler design after two such rounds would have come at round 6, and the simplifications came after rounds 10 and 12. What would prove it wrong: the next long reviews show the sign, and simpler designs need as many rounds.
- **Fact:** a second session opened the sources of all 36 claims that the first pass collected. 27 held as they were written, 9 said more than their source, and none was invented.
- **Inference:** so no claim goes into `evidence.yaml` before somebody other than its author has opened the source.
