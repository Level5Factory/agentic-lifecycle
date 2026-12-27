"""Nothing that a project copies works only with the agents of one lab."""

import re
import tomllib

import pytest
import yaml
from test_validate_lifecycle import ROOT, v

NAMES = re.compile(r"claude|anthropic|openai|chatgpt|\bgpt|codex|gemini|opencode|cursor|copilot|windsurf|deepseek|mistral|qwen|kimi|llama|grok|\b(opus|sonnet|haiku)\b", re.I)
PAGE = (ROOT / "docs/agent-programs.md").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
LIFE = yaml.safe_load((ROOT / "lifecycle.yaml").read_text(encoding="utf-8"))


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
    assert rule in LIFE["adoption"]["any_agent"]


def test_what_instructs_agents_belongs_to_governance():
    may = LIFE["artifact_templates"]["autonomy_matrix"]["role_permissions"]
    assert LIFE["artifact_layout"][".agents/"]["owner"] == "Governance"
    assert [role for role, each in may.items() if ".agents/" in each["write_paths"]] == ["Governance"]
    assert "You NEVER modify governance/, .github/, .agents/ or any other folder that instructs agents" in LIFE["system_prompts"]["Builder"]["template"]


def test_claude_code_gets_the_text_for_agents():  # it does not read AGENTS.md in every version and session
    assert "write a `CLAUDE.md` with the line `@AGENTS.md`" in README and "`@AGENTS.md` in `CLAUDE.md`" in PAGE


def test_governance_may_write_the_files_for_agents_from_the_start():  # they are needed before 0.3, when the project gets its own permissions
    assert "the folder that each agent program of the project reads is among the WRITE_PATHS of Governance too" in LIFE["flow_rules"]["before_the_first_sign_off"]


def test_gemini_cli_keeps_a_file_that_is_there_already():
    assert '{"context": {"fileName": ["AGENTS.md", "GEMINI.md"]}}' in PAGE


def test_nobody_takes_the_folder_in_the_template_for_one_that_works():
    assert '# files = "your-folder/level-{level}.md"\n' in (ROOT / "templates/models.toml").read_text(encoding="utf-8")


def test_the_example_with_two_programs_is_whole():
    example = tomllib.loads(re.search(r"```toml\n(  \[models\].*?)```", PAGE, re.S)[1].replace("\n  ", "\n").strip(" "))
    assert set(example["models"]) == set(example["agents"]) == {"claude", "codex"}
    assert set(example["models"]["codex"]) == set(LIFE["routing_rubric"]["tiers"])


def test_branches_that_a_tool_cannot_see_to_be_in_use_are_listed():
    assert "in use in a way that the tool cannot see" in " ".join(LIFE["branch_cleanup"]["keep"])
    assert "in use in a way that a tool cannot see" in (ROOT / "templates/lifecycle-adoption.yaml").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["lifecycle-adoption.yaml", "models.toml", "agent.md", "prompteng.toml"])
def test_no_template_names_a_program(name):
    assert not NAMES.search((ROOT / "templates" / name).read_text(encoding="utf-8"))


def test_the_text_for_agents_names_no_program():
    text = re.search(r"^4\. .*?```markdown\n(.*?)```", README, re.S | re.M)[1]
    assert "flow_rules" in text and not NAMES.search(text)


def test_what_the_programs_read_is_protected():
    read = set(re.findall(r"`(\.\w+/|[A-Z][\w.]+\.md|opencode\.jsonc?)", PAGE))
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
