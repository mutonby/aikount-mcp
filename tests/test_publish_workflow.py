"""Publishing rights stay in a job that only handles the finished packages, and
every action and build tool is pinned."""

import re
from pathlib import Path

GITHUB = Path(__file__).parent.parent / ".github"
WORKFLOW = re.sub(r"(^|\s)#.*$", "", (GITHUB / "workflows/publish.yml").read_text(encoding="utf-8"), flags=re.M)
HEAD, BUILD, PUBLISH = re.split(r"^  (?:build|publish):\n", WORKFLOW, flags=re.M)


def test_every_action_is_pinned_to_a_commit():
    uses = re.findall(r"uses: (.*)", WORKFLOW)
    assert uses
    for action in uses:
        assert re.fullmatch(r"\S+@[0-9a-f]{40}\s*", action), action


def test_build_job_is_read_only_and_pins_its_tools():
    assert "permissions:" not in HEAD
    assert re.search(r"permissions:\n {6}contents: read\n {4}\S", BUILD)
    assert not re.search(r"secrets\.|github\.token", BUILD)
    # What builds the packages comes from the pinned file, and nothing else is
    # installed until they are uploaded.
    before_upload = BUILD.split("actions/upload-artifact")[0]
    assert re.findall(r"pip install (.*)", before_upload) == ["--require-hashes -r .github/build-requirements.txt"]
    assert "python -m build --no-isolation" in before_upload


def test_publish_job_runs_no_project_code():
    assert "id-token: write" in PUBLISH
    assert "actions/checkout" not in PUBLISH
    assert "run:" not in PUBLISH
