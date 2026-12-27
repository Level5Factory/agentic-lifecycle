<!-- OPENWIKI:START -->

## OpenWiki

This repository has a generated `openwiki/` evidence index. It is optional just-in-time context, not required startup reading.

- Do not enumerate, preload, or search wikis at task start. Use retrieval when the user asks for it, when unfamiliar architecture or dependency behavior materially affects the task, or when source inspection leaves an important uncertainty. Stop once the question is grounded.
- When those conditions apply and OpenWiki retrieval tools are available, use `openwiki_search` for just-in-time context and `openwiki_read` for the relevant complete sections. If search returns `workspace_required`, ask which listed workspace to use and retry with its ID.
- Use `openwiki_list_workspaces` or `openwiki_list_wikis` when workspace membership itself needs to be discovered.
- If the retrieval tools are unavailable, read `openwiki/quickstart.md` and follow its links to the relevant pages.
- Treat source code and tests as authoritative. A brief's unknowns and review items are verification gaps, not automatic requirements.
- Prefer the narrowest quiet validation that proves the changed behavior. Preserve complete failure output.

Use the repository's documented maintenance process to refresh generated pages after source changes. Check its configuration and completed runs before relying on automatic updates. Do not hand-edit generated OpenWiki pages unless explicitly asked; prefer updating source code/docs and letting OpenWiki regenerate.

<!-- OPENWIKI:END -->

## Before you push a change here

- Run the validator and the whole test suite, however small the change is: `python scripts/validate_lifecycle.py lifecycle.yaml` and `python -m pytest -q`. The tests run on the real files, so a changed sentence can break one that does not seem to belong to it. This goes before the advice on validation above.
- Nothing updates the wiki by itself. If a page is wrong or no longer fits, correct it as [Work on this repository](openwiki/processes/work-on-this-repository.md#this-wiki) says. This goes before the advice on maintenance above.
- This repository is public. Before each push and each comment, do the three checks of `flow_rules.going_public` in `lifecycle.yaml`.
