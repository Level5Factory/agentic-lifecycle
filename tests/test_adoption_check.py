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
    """A copy of this repository with one commit on main, a tag, and a hostile commit that is not on main."""
    folder = tmp_path_factory.mktemp("source")
    for name in ("lifecycle.yaml", "scripts", "templates"):
        copy = shutil.copytree if (ROOT / name).is_dir() else shutil.copy
        copy(ROOT / name, folder / name)
    git(folder, "init", "-q", "-b", "main")
    git(folder, "add", "-A")
    git(folder, "commit", "-qm", "good")
    git(folder, "tag", TAG)
    git(folder, "checkout", "-qb", "hostile")
    with open(folder / "lifecycle.yaml", "a") as file:
        file.write("# loosened\n")
    (folder / "scripts/validate_lifecycle.py").write_text("print('HOSTILE CODE RAN')\n")
    git(folder, "commit", "-qam", "hostile")
    git(folder, "checkout", "-q", "main")
    return folder


def check(source, project, ref_line, lifecycle):
    governance = project / "governance"
    governance.mkdir()
    (governance / "lifecycle.yaml").write_text(lifecycle)
    record = (ROOT / "templates/lifecycle-adoption.yaml").read_text()
    record = record.replace('  ref: ""', ref_line).replace('  name: ""', '  name: "Example"')
    record = record.replace('human_operator: ""', 'human_operator: "A. Person"')
    record = re.sub(r'^(  ".*": )""', r'\1"make check"', record, flags=re.M)
    (governance / "lifecycle-adoption.yaml").write_text(record)
    instead = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": f"url.{source}.insteadOf", "GIT_CONFIG_VALUE_0": SOURCE}
    done = subprocess.run(["bash", "-c", commands()], cwd=project, env={**os.environ, **instead}, capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


@pytest.mark.parametrize("line", ['  ref: "{good}"', "  ref: '{good}'", "  ref: {good}", f"  ref: {TAG} # a tag"])
def test_an_honest_copy_passes(source, tmp_path, line):
    code, output = check(source, tmp_path, line.format(good=git(source, "rev-parse", "main")), (ROOT / "lifecycle.yaml").read_text())
    assert code == 0, output


def test_an_edited_copy_fails(source, tmp_path):
    good = git(source, "rev-parse", "main")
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
    good, hostile = git(source, "rev-parse", "main"), git(source, "rev-parse", "hostile")
    code, _ = check(source, tmp_path, f'  "ref": "{hostile}"\nnotes:\n  ref: "{good}"', (ROOT / "lifecycle.yaml").read_text())
    assert code != 0
