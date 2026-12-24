"""Publishing rights stay in a job that only handles the finished packages, and
every action and build tool is pinned."""

import re
from pathlib import Path

GITHUB = Path(__file__).parent.parent / ".github"
WORKFLOW = re.sub(r"(^|\s)#.*$", "", (GITHUB / "workflows/publish.yml").read_text(encoding="utf-8"), flags=re.M)
HEAD, BUILD, TEST, PUBLISH = re.split(r"^  (?:build|test|publish):\n", WORKFLOW, flags=re.M)


def test_every_action_is_pinned_to_a_commit():
    uses = re.findall(r"uses: (.*)", WORKFLOW)
    assert uses
    for action in uses:
        assert re.fullmatch(r"\S+@[0-9a-f]{40}\s*", action), action


def test_build_and_test_jobs_are_read_only():
    assert "permissions:" not in HEAD
    for job in (BUILD, TEST):
        assert re.search(r"permissions:\n {6}contents: read\n {4}\S", job)
        assert not re.search(r"secrets\.|github\.token", job)


def test_build_job_only_installs_pinned_tools():
    assert re.findall(r"pip install (.*)", BUILD) == ["--require-hashes -r .github/build-requirements.txt"]
    assert "python -m build --no-isolation" in BUILD
    assert "pytest" in TEST
    assert "needs: [build, test]" in PUBLISH


def test_publish_job_takes_the_packages_by_the_id_build_reported():
    assert "artifact_id: ${{ steps.upload.outputs.artifact-id }}" in BUILD
    assert re.search(r"id: upload\n {8}uses: actions/upload-artifact@", BUILD)
    download = re.split(r"^ {6}- ", PUBLISH.split("actions/download-artifact@")[1], flags=re.M)[0]
    assert "artifact-ids: ${{ needs.build.outputs.artifact_id }}" in download
    assert not re.search(r"^ +(name|pattern):", download, flags=re.M)


def test_publish_job_runs_no_project_code():
    assert "id-token: write" in PUBLISH
    assert "actions/checkout" not in PUBLISH
    assert "run:" not in PUBLISH
