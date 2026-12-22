"""Runs the commands of README step 3 on local repositories, with honest and dishonest adoption records."""
import os
import pathlib
import re
import shutil
import subprocess
import textwrap

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = "https://github.com/Level5Factory/agentic-lifecycle"
TAG = "v" + yaml.safe_load((ROOT / "lifecycle.yaml").read_text())["version"]


def commands():
    step_3 = re.search(r"^3\. .*?^   ```bash\n(.*?)^   ```", (ROOT / "README.md").read_text(), re.S | re.M)
    return textwrap.dedent(step_3[1])


def git(folder, *args):
    who = ["-c", "user.name=test", "-c", "user.email=test@example.org", "-c", "commit.gpgsign=false"]
    return subprocess.run(["git", *who, *args], cwd=folder, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    """A copy of this repository: a tagged commit on main, a newer one, and a hostile one that is not on main."""
    folder = tmp_path_factory.mktemp("source")
    for name in ("lifecycle.yaml", "scripts", "templates"):
        copy = shutil.copytree if (ROOT / name).is_dir() else shutil.copy
        copy(ROOT / name, folder / name)
    git(folder, "init", "-q", "-b", "main")
    git(folder, "add", "-A")
    git(folder, "commit", "-qm", "good")
    git(folder, "tag", TAG)
    with open(folder / "lifecycle.yaml", "a") as file:
        file.write("# a newer version\n")
    git(folder, "commit", "-qam", "newer")
    git(folder, "checkout", "-qb", "hostile")
    with open(folder / "lifecycle.yaml", "a") as file:
        file.write("# loosened\n")
    (folder / "scripts/validate_lifecycle.py").write_text("print('HOSTILE CODE RAN')\n")
    git(folder, "commit", "-qam", "hostile")
    git(folder, "checkout", "-q", "main")
    return folder


def check(source, project, ref_line, lifecycle, newline="\n"):
    governance = project / "governance"
    governance.mkdir()
    (governance / "lifecycle.yaml").write_text(lifecycle, newline=newline)
    record = (ROOT / "templates/lifecycle-adoption.yaml").read_text()
    record = record.replace('  ref: ""', ref_line).replace('  name: ""', '  name: "Example"')
    record = record.replace('human_operator: ""', 'human_operator: "A. Person"')
    record = re.sub(r'^(  ".*": )""', r'\1"make check"', record, flags=re.M)
    record = record.replace('{ model: "", effort: "" }', '{ model: "some-model", effort: "low" }')
    (governance / "lifecycle-adoption.yaml").write_text(record, newline=newline)
    instead = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": f"url.{source}.insteadOf", "GIT_CONFIG_VALUE_0": SOURCE, "TMPDIR": str(project)}
    done = subprocess.run(["bash", "-c", commands()], cwd=project, env={**os.environ, **instead}, capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
@pytest.mark.parametrize("line", ['  ref: "{good}"', "  ref: '{good}'", "  ref: {good}", f"  ref: {TAG} # a tag", '# note\n\n  ref: "{good}"'])
def test_an_honest_copy_passes(source, tmp_path, line, newline):
    line = line.format(good=git(source, "rev-parse", TAG))
    code, output = check(source, tmp_path, line, (ROOT / "lifecycle.yaml").read_text(), newline)
    assert code == 0, output


def test_an_edited_copy_fails(source, tmp_path):
    good = git(source, "rev-parse", TAG)
    code, _ = check(source, tmp_path, f'  ref: "{good}"', (ROOT / "lifecycle.yaml").read_text() + "# edited\n")
    assert code != 0


@pytest.mark.parametrize("ref", ["{hostile}", "../../someone/fork/abc1234", "main", "", "--help"])
def test_a_ref_that_is_not_a_fixed_commit_on_main_fails(source, tmp_path, ref):
    hostile = git(source, "rev-parse", "hostile")
    text = git(source, "show", "hostile:lifecycle.yaml") + "\n" if ref != "main" else (ROOT / "lifecycle.yaml").read_text()
    code, output = check(source, tmp_path, f'  ref: "{ref.format(hostile=hostile)}"', text)
    assert code != 0
    assert "HOSTILE" not in output


def test_a_ref_in_another_section_does_not_count(source, tmp_path):
    good, hostile = git(source, "rev-parse", TAG), git(source, "rev-parse", "hostile")
    code, output = check(source, tmp_path, f'  "ref": "{hostile}"\nproject:\n  ref: "{good}"\nlayout_overrides: {{}}', (ROOT / "lifecycle.yaml").read_text())
    assert code != 0
    assert "problem" not in output  # stopped before the validator, which would refuse the record for other reasons
