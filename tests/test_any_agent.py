"""Nothing that a project copies works only with the agents of one lab."""

import re
import tomllib

import pytest
import yaml
from test_validate_lifecycle import ROOT, v

NAMES = re.compile(r"claude|anthropic|openai|chatgpt|\bgpt|codex|gemini|opencode|cursor|copilot|windsurf|deepseek|mistral|qwen|kimi|llama|grok|\b(opus|sonnet|haiku)\b", re.I)
PAGE = (ROOT / "docs/agent-programs.md").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_the_lifecycle_names_a_program_only_among_the_protected_paths():
    text = (ROOT / "lifecycle.yaml").read_text(encoding="utf-8")
    assert [line.split(":")[0].strip() for line in text.splitlines() if NAMES.search(line)] == ["protected_paths"]  # comments count too


@pytest.mark.parametrize(
    "rule",
    [
        "if it can read and write files and run commands, whoever made its model",
        "one project can mix them",
        "a new session knows nothing of the others",
        "If a program cannot start one, a person or a script does",
        "the text of the role stands at the start of the first message",
    ],
)
def test_what_an_agent_needs_is_said(rule):
    assert rule in yaml.safe_load((ROOT / "lifecycle.yaml").read_text(encoding="utf-8"))["adoption"]["any_agent"]


@pytest.mark.parametrize("name", ["lifecycle-adoption.yaml", "models.toml", "agent.md", "prompteng.toml"])
def test_no_template_names_a_program(name):
    assert not NAMES.search((ROOT / "templates" / name).read_text(encoding="utf-8"))


def test_the_text_for_agents_names_no_program():
    text = re.search(r"^4\. .*?```markdown\n(.*?)```", README, re.S | re.M)[1]
    assert "flow_rules" in text and not NAMES.search(text)


def test_what_the_programs_read_is_protected():
    table = "".join(line for line in PAGE.splitlines(True) if line.startswith("| ") and "`L`" not in line)
    read = set(re.findall(r"`(\.\w+/|[A-Z][\w.]+\.md|opencode\.jsonc?)", table))
    assert {".claude/", ".codex/", ".gemini/", ".opencode/", "AGENTS.md", "AGENTS.override.md", "CLAUDE.local.md", "GEMINI.md", "opencode.jsonc"} <= read <= v.PROTECTED


def test_the_template_for_programs_that_read_toml_is_whole():
    text = re.search(r"```toml\n(.*?)```", PAGE, re.S)[1].replace("\n  ", "\n")
    assert text.count("{mark}") == 1
    agent = tomllib.loads(text)
    assert {"name", "description", "model", "model_reasoning_effort", "developer_instructions"} == set(agent)
    header = (ROOT / "templates/agent.md").read_text(encoding="utf-8")
    assert set(re.findall(r"{\w+}", text)) == set(re.findall(r"{\w+}", header))  # models.py fills in no others


@pytest.mark.parametrize("folder", [".claude/", ".codex/", ".gemini/", ".opencode/"])
def test_each_program_has_a_whole_setting_for_its_files(folder):
    ending = "toml" if folder == ".codex/" else "md"
    assert f'files = "{folder}agents/level-{{level}}.{ending}"' in PAGE
