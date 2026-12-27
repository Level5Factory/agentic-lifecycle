"""Nothing that a project copies works only with the agents of one lab."""

import re
import tomllib

import pytest
import yaml
from test_validate_lifecycle import ROOT, v

NAMES = re.compile(r"claude|anthropic|openai|chatgpt|\bgpt|codex|gemini|opencode|cursor|copilot|deepseek|\b(opus|sonnet|haiku)\b", re.I)
PAGE = (ROOT / "docs/agent-programs.md").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")


def texts(value, path=()):
    """Every key and every text in a file, with where it stands."""
    if isinstance(value, dict):
        for key, each in value.items():
            yield (*path, key), str(key)
            yield from texts(each, (*path, key))
    elif isinstance(value, list):
        for each in value:
            yield from texts(each, path)
    else:
        yield path, str(value)


def test_the_lifecycle_names_a_program_only_among_the_protected_paths():
    named = {path for path, text in texts(yaml.safe_load((ROOT / "lifecycle.yaml").read_text(encoding="utf-8"))) if NAMES.search(text)}
    assert named == {("artifact_templates", "qa_policy", "protected_paths")}


@pytest.mark.parametrize("name", ["lifecycle-adoption.yaml", "models.toml", "agent.md", "prompteng.toml"])
def test_no_template_names_a_program(name):
    assert not NAMES.search((ROOT / "templates" / name).read_text(encoding="utf-8"))


def test_the_text_for_agents_names_no_program():
    text = re.search(r"^4\. .*?```markdown\n(.*?)```", README, re.S | re.M)[1]
    assert "flow_rules" in text and not NAMES.search(text)


def test_what_the_programs_read_is_protected():
    table = "".join(line for line in PAGE.splitlines(True) if line.startswith("| ") and "`L`" not in line)
    read = set(re.findall(r"`(\.\w+/|\w+\.md|opencode\.json)", table))
    assert {".claude/", ".codex/", ".gemini/", ".opencode/", "AGENTS.md", "GEMINI.md"} <= read <= v.PROTECTED


def test_the_template_for_programs_that_read_toml_is_whole():
    text = re.search(r"```toml\n(.*?)```", PAGE, re.S)[1].replace("\n  ", "\n")
    assert text.count("{mark}") == 1
    agent = tomllib.loads(text)
    assert {"name", "description", "model", "model_reasoning_effort", "developer_instructions"} == set(agent)
