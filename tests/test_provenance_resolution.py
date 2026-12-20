"""Resolution tests for snapshot provenance against reachable Git history."""

import json
import subprocess

import pytest

from snapwright.provenance import (
    provenance_tag,
    reconstruct_baseline,
    resolve_snapshot_provenance,
)


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def repo_with_history(tmp_path):
    repo = tmp_path / "repo"
    assembly = repo / "data/dsl/teams/james/assembly.yaml"
    assembly.parent.mkdir(parents=True)
    assembly.write_text("team_name: James\n")
    (repo / "pyproject.toml").write_text(
        "[project]\nname='fixture'\nversion='0.0.0'\n"
        "[project.scripts]\nsnapwright='fixture:main'\n"
        "[build-system]\nrequires=['setuptools']\nbuild-backend='setuptools.build_meta'\n"
        "[tool.setuptools]\npy-modules=['fixture']\n"
    )
    (repo / "fixture.py").write_text(
        "import json,sys\n"
        "from pathlib import Path\n"
        "def main():\n"
        "    assembly=Path(sys.argv[2]); output=Path(sys.argv[4])\n"
        "    output.parent.mkdir(parents=True,exist_ok=True)\n"
        "    output.write_text(json.dumps({'source': assembly.read_text()}))\n"
    )
    git(repo.parent, "init", "-q", str(repo))
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "first")
    first = git(repo, "rev-parse", "HEAD")
    assembly.write_text("team_name: James\nbuses: {}\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "second")
    return repo, assembly, first


def stamped_snapshot(path, tag):
    path.write_text(json.dumps({"ae_data": {"ch": {"36": {"tags": tag}}}}))


def test_resolves_tag_to_unique_historical_commit_and_path(tmp_path):
    repo, _, first = repo_with_history(tmp_path)
    tag = provenance_tag(first, "data/dsl/teams/james/assembly.yaml")
    snapshot = tmp_path / "returned.snap"
    stamped_snapshot(snapshot, tag)

    match = resolve_snapshot_provenance(snapshot, repo, tmp_path / "cache.json")

    assert match.commit == first
    assert match.assembly_path == "data/dsl/teams/james/assembly.yaml"
    assert (tmp_path / "cache.json").exists()


def test_structurally_invalid_cache_is_discarded(tmp_path):
    repo, _, first = repo_with_history(tmp_path)
    tag = provenance_tag(first, "data/dsl/teams/james/assembly.yaml")
    snapshot = tmp_path / "returned.snap"
    stamped_snapshot(snapshot, tag)
    cache = tmp_path / "cache.json"
    cache.write_text('{"schema": 1}')

    match = resolve_snapshot_provenance(snapshot, repo, cache)

    assert match.commit == first


def test_cache_adds_new_reachable_commits_incrementally(tmp_path):
    repo, assembly, first = repo_with_history(tmp_path)
    first_snapshot = tmp_path / "first.snap"
    stamped_snapshot(
        first_snapshot,
        provenance_tag(first, "data/dsl/teams/james/assembly.yaml"),
    )
    cache = tmp_path / "cache.json"
    resolve_snapshot_provenance(first_snapshot, repo, cache)

    assembly.write_text("team_name: James\nbuses: {}\nmonitors: {}\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "third")
    third = git(repo, "rev-parse", "HEAD")
    third_snapshot = tmp_path / "third.snap"
    stamped_snapshot(
        third_snapshot,
        provenance_tag(third, "data/dsl/teams/james/assembly.yaml"),
    )

    match = resolve_snapshot_provenance(third_snapshot, repo, cache)

    assert match.commit == third


def test_reconstructs_baseline_using_matched_historical_checkout(tmp_path):
    repo, _, first = repo_with_history(tmp_path)
    tag = provenance_tag(first, "data/dsl/teams/james/assembly.yaml")
    snapshot = tmp_path / "returned.snap"
    stamped_snapshot(snapshot, tag)
    match = resolve_snapshot_provenance(snapshot, repo, tmp_path / "cache.json")
    output = tmp_path / "output/baseline.snap"

    reconstruct_baseline(match, repo, output)

    assert json.loads(output.read_text()) == {"source": "team_name: James\n"}


@pytest.mark.parametrize(
    ("tag", "message"),
    [
        ("", "missing provenance"),
        ("not-a-tag", "malformed provenance"),
        ("#sw2-AIVMPKS63JMJK", "unsupported provenance schema"),
        ("#sw1-AAAAAAAAAAAAA", "unknown provenance"),
    ],
)
def test_invalid_or_unknown_tags_fail_visibly(tmp_path, tag, message):
    repo, _, _ = repo_with_history(tmp_path)
    snapshot = tmp_path / "returned.snap"
    stamped_snapshot(snapshot, tag)

    with pytest.raises(ValueError, match=message):
        resolve_snapshot_provenance(snapshot, repo, tmp_path / "cache.json")


def test_ambiguous_key_fails_instead_of_guessing(tmp_path, monkeypatch):
    repo, assembly, _ = repo_with_history(tmp_path)
    tag = "#sw1-AIVMPKS63JMJK"
    snapshot = tmp_path / "returned.snap"
    stamped_snapshot(snapshot, tag)
    monkeypatch.setattr("snapwright.provenance.provenance_tag", lambda *_: tag)

    with pytest.raises(ValueError, match="ambiguous provenance"):
        resolve_snapshot_provenance(snapshot, repo, tmp_path / "cache.json")

    assert assembly.exists()
