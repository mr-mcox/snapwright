"""Contract tests for Git-derived snapshot provenance tags."""

import pytest

from snapwright.dsl.renderer import render_assembly
from snapwright.provenance import provenance_for_render, provenance_tag

COMMIT = "0123456789abcdef0123456789abcdef01234567"
ASSEMBLY = "data/dsl/teams/mork/assembly.yaml"
RENDER_ASSEMBLY = "data/dsl/teams/james/assembly.yaml"


def test_provenance_tag_has_stable_v1_encoding():
    assert provenance_tag(COMMIT, ASSEMBLY) == "#sw1-AIVMPKS63JMJK"


def test_provenance_tag_distinguishes_commit_and_assembly():
    original = provenance_tag(COMMIT, ASSEMBLY)

    assert provenance_tag("1" + COMMIT[1:], ASSEMBLY) != original
    assert provenance_tag(COMMIT, "data/dsl/teams/james/assembly.yaml") != original


def test_provenance_tag_normalizes_repository_path_separators():
    assert provenance_tag(COMMIT, ASSEMBLY.replace("/", "\\")) == provenance_tag(
        COMMIT, ASSEMBLY
    )


def test_renderer_stamps_reserved_muted_channel_when_provenance_is_supplied():
    tag = provenance_tag(COMMIT, ASSEMBLY)

    snap = render_assembly(RENDER_ASSEMBLY, provenance=tag)
    carrier = snap["ae_data"]["ch"]["36"]

    assert carrier["tags"] == tag
    assert carrier["mute"] is True
    assert carrier["fdr"] == -144
    assert all(not route["on"] for route in carrier["main"].values())
    assert all(not send["on"] for send in carrier["send"].values())


def test_renderer_rejects_team_placement_on_reserved_channel(monkeypatch):
    from types import SimpleNamespace


    monkeypatch.setattr(
        "snapwright.dsl.renderer.load_assembly",
        lambda _: (SimpleNamespace(channels={36: "Vocal"}), None),
    )

    with pytest.raises(ValueError, match="channel 36 is reserved"):
        render_assembly(RENDER_ASSEMBLY, provenance="#sw1-AIVMPKS63JMJK")

def _git(repo, *args):
    import subprocess

    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _committed_repo(tmp_path):
    repo = tmp_path / "repo"
    assembly = repo / "data/dsl/teams/james/assembly.yaml"
    assembly.parent.mkdir(parents=True)
    assembly.write_text("team_name: James\n")
    (repo / "data/reference").mkdir(parents=True)
    (repo / "data/reference/Init.snap").write_text("{}\n")
    (repo / "snapwright").mkdir()
    (repo / "snapwright/core.py").write_text("# core\n")
    (repo / "pyproject.toml").write_text("[project]\nname='fixture'\n")
    (repo / "uv.lock").write_text("version = 1\n")
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "baseline")
    return repo, assembly


def test_render_provenance_uses_head_and_repository_relative_path(tmp_path):
    repo, assembly = _committed_repo(tmp_path)

    actual = provenance_for_render(assembly)

    assert actual == provenance_tag(
        _git(repo, "rev-parse", "HEAD"), "data/dsl/teams/james/assembly.yaml"
    )


@pytest.mark.parametrize(
    "relative_path",
    [
        "data/dsl/teams/james/assembly.yaml",
        "data/reference/Init.snap",
        "snapwright/core.py",
        "pyproject.toml",
        "uv.lock",
    ],
)
def test_render_provenance_rejects_dirty_render_inputs(tmp_path, relative_path):
    repo, assembly = _committed_repo(tmp_path)
    (repo / relative_path).write_text("dirty\n")
    with pytest.raises(ValueError, match="uncommitted render-affecting") as exc_info:
        provenance_for_render(assembly)
    assert relative_path in str(exc_info.value)


def test_render_provenance_allows_dirty_documentation(tmp_path):
    repo, assembly = _committed_repo(tmp_path)
    docs = repo / "docs/features/example"
    docs.mkdir(parents=True)
    (docs / "bearing.md").write_text("draft\n")

    assert provenance_for_render(assembly).startswith("#sw1-")
