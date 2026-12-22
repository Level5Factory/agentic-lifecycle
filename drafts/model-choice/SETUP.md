# What each project does to use different models for different work

For any project that follows the public [agentic lifecycle](https://github.com/Level5Factory/agentic-lifecycle), from version 4.0.0 on, with the tool described in REQUIREMENTS.md. Steps 2 and 5 need neither, so they can be done before.

1. **Fill in `model_map`** in `governance/lifecycle-adoption.yaml`: a model for each level, and an effort if the model has one. The section "Which model does what" in the lifecycle's README has values to start with.
2. **Give the issues their two levels**, `comprehension` and `action`. Where the platform has labels, make eight of them. Elsewhere use a field, or a line in the text that an agent of the project writes. New issues get theirs from whoever opens them, the old ones at the next retrospective.
3. **Tell the agents.** Add the lines about models from step 4 of the lifecycle's README to the file that they read.
4. **Make the models available.** With Claude Code: let the tool write an agent file for each level, and check them in CI. With another runtime: ask the tool with `--json` before a conversation starts, and start it with that model and effort.
5. **Set the default for new conversations** to the model and effort of level `M`, and of `H` where they mostly review or decide. In a Claude project, for example, this is in Project settings > General > Threads.
6. **Follow the lifecycle's own rules** for changes to these files.
7. **Enter what was used** in `run_with` of each ticket, and compare at 4.2. Fewer than 20 tickets of a kind prove nothing.

Do not change the model within a conversation: everything in it would be read again at the full price.
