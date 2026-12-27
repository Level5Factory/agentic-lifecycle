# Agent programs and models

The lifecycle works with any agent program and with the models of any lab, also with several in one project. This page says where four programs look for what the [README](../README.md) asks for. The names are from the documentation of each program as it was on 2026-12-27, and they change, so follow the links if something does not work.

| | [Claude Code](https://code.claude.com/docs/en/overview) | [Codex](https://developers.openai.com/codex) | [Gemini CLI](https://geminicli.com/docs) | [OpenCode](https://opencode.ai/docs) |
| --- | --- | --- | --- | --- |
| Reads at the start (step 4) | [`AGENTS.md`, if there is no `CLAUDE.md`](https://code.claude.com/docs/en/memory) | `AGENTS.md` | `GEMINI.md`, or [what `context.fileName` names](https://geminicli.com/docs/cli/gemini-md/) in `.gemini/settings.json` | [`AGENTS.md`](https://opencode.ai/docs/rules/) |
| Starts a new session from a script | `claude -p "..."` | `codex exec "..."` | [`gemini -p "..."`](https://geminicli.com/docs/cli/headless/) | `opencode run "..."` |
| Files for agents | [`.claude/agents/*.md`](https://code.claude.com/docs/en/sub-agents) | [`.codex/agents/*.toml`](https://developers.openai.com/codex/subagents) | [`.gemini/agents/*.md`](https://github.com/google-gemini/gemini-cli/blob/main/docs/core/subagents.md) | [`.opencode/agents/*.md`](https://opencode.ai/docs/agents/) |
| Model and effort in them | `model`, `effort` | `model`, `model_reasoning_effort` | `model` | `model`, as `vendor/model` or `vendor/model#effort` |
| Default for new sessions | `.claude/settings.json` | `.codex/config.toml` | `.gemini/settings.json` | `opencode.json` |

**Another program** needs three things: a file or a first message with the text of step 4, a way to start a session that knows nothing of the others, and a way to choose the model of a session. If it has only the first, a person does the other two by hand.

**What is protected.** All these names are in `protected_paths` of `qa_policy.yaml` from the start, also those of programs that you do not use, because somebody may open the project with one of them. Add those of any other program. `artifact_layout` in `lifecycle.yaml` has one folder for what instructs agents, `.agents/`. If your program reads another one, name it under `layout_overrides`, such as `".agents/": ".codex/"`, and in `write_paths` of Governance in `autonomy_matrix.yaml`.

## A file for each level

`governance/agent.md` is a template for programs that read Markdown with a header. `models.py --agents` fills it in for each level (README, "Which model does what"). Set `files` in `governance/models.toml` to the folder of your program, and change the header of the template to its keys:

- **Claude Code:** leave the header as it is.
- **Gemini CLI:** take out the line with `effort`.
- **OpenCode:** take out the line with `effort`, and write the model under `model_map` as `opencode models` prints it, `vendor/model`, with `#effort` after it if it has that setting. Add `mode: subagent` if only other agents should start it.
- **Codex** reads TOML. Set `template = "governance/agent.toml"`, and let that file say:

  ```toml
  # {mark}
  name = "{agent}"
  description = "Does one step of governance/lifecycle.yaml at level {level}. Start it when models.py names it."
  model = "{model}"
  model_reasoning_effort = "{effort}"
  developer_instructions = """
  (the text of governance/agent.md below its header)
  """
  ```

In Claude Code, the variable `CLAUDE_CODE_EFFORT_LEVEL` overrides the effort in all of these files, so leave it unset.

## Models to start with

The table in the README says how to spread your vendor's models over the levels. Two examples, as of December 2026:

| Level | Claude | OpenAI |
| --- | --- | --- |
| `L` | `haiku`, effort `low` | `gpt-6-luna`, effort `low` |
| `M` | `opus`, effort `medium` | `gpt-6.2-sol`, effort `medium` |
| `H` | `opus`, effort `high` | `gpt-6.2-sol`, effort `high` |
| `MAX` | `opus`, effort `xhigh` | `gpt-6.3-astra`, effort `high` |

The first column is what the work on this repository uses. The second follows what [OpenAI writes about its models](https://developers.openai.com/codex/subagents), and nobody has tried it here.

More models do not always cost less. Claude has four lines of them, and the example uses two. In [Anthropic's own measurements](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence) of the versions before, `opus` at `medium` solved about 5 in 100 more coding tasks than `sonnet` at `high`, for about twice the cost. The table takes the stronger one. To spend less, try `sonnet` at `high` for `M` first. At `low`, `opus` found far fewer of the faults hidden in a code base than at `medium`.

## What was tried

On 2026-12-27, with an invented project and a machine that reached nothing but the model and copies of the two repositories:

- **From the README alone:** a model of DeepSeek (`deepseek-v4.1-flash`) in OpenCode was given the address of the README and a description of the project, once before this page was written and once after. Both times it did steps 1 to 4, the check of step 3 passed, and it stopped at the first step of the lifecycle, because that needed a stronger model and another session. It signed nothing for the person. This version corrects what it found unclear or made for another program.
- **Files for agents:** `models.py` wrote them for the four programs. OpenCode 1.19.6 lists them, Codex 0.180.0 offers them to its model together with `AGENTS.md`, and Gemini CLI 0.74.1 reads them without an error and refuses one with `effort`.

Work on this repository itself is done with Claude. **Not tried:** the steps of the lifecycle with agents of another lab, and Codex and Gemini CLI with a model.
