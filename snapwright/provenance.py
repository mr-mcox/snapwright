"""Git-derived provenance carried inside rendered Wing snapshots."""

from __future__ import annotations

import base64
import hashlib
import json
import re
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

_SCHEMA_VERSION = 1
_DOMAIN = b"snapwright-provenance-v1\0"
_TAG_RE = re.compile(r"#sw(\d+)-([A-Z2-7]{13})")


def provenance_tag(commit: str, assembly_path: str) -> str:
    """Return the v1 carrier tag for a commit and repository-relative assembly."""
    normalized_path = PurePosixPath(assembly_path.replace("\\", "/")).as_posix()
    digest = hashlib.sha256(
        _DOMAIN + commit.encode("ascii") + b"\0" + normalized_path.encode("utf-8")
    ).digest()[:8]
    payload = base64.b32encode(digest).decode("ascii").rstrip("=")
    return f"#sw{_SCHEMA_VERSION}-{payload}"


_RENDER_INPUTS = (
    "data/dsl",
    "data/reference/Init.snap",
    "snapwright",
    "pyproject.toml",
    "uv.lock",
)


def _git(path: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(path), *args],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.rstrip()


def provenance_for_render(assembly_path: str | Path) -> str:
    """Validate committed render inputs and derive the assembly's HEAD tag."""
    assembly = Path(assembly_path).resolve()
    repo = Path(_git(assembly.parent, "rev-parse", "--show-toplevel"))
    try:
        relative = assembly.relative_to(repo).as_posix()
    except ValueError as exc:
        raise ValueError(f"Assembly is outside Git repository: {assembly}") from exc

    dirty = _git(
        repo,
        "status",
        "--porcelain",
        "--untracked-files=all",
        "--",
        *_RENDER_INPUTS,
    )
    if dirty:
        paths = ", ".join(line[3:] for line in dirty.splitlines())
        raise ValueError(f"uncommitted render-affecting inputs: {paths}")

    commit = _git(repo, "rev-parse", "HEAD")
    return provenance_tag(commit, relative)


@dataclass(frozen=True)
class ProvenanceMatch:
    commit: str
    assembly_path: str


def _read_cache(cache_path: Path) -> dict:
    try:
        cache = json.loads(cache_path.read_text())
        if (
            cache.get("schema") == _SCHEMA_VERSION
            and isinstance(cache.get("scanned"), list)
            and isinstance(cache.get("entries"), dict)
        ):
            return cache
    except (FileNotFoundError, json.JSONDecodeError, AttributeError):
        pass
    return {"schema": _SCHEMA_VERSION, "scanned": [], "entries": {}}


def _update_cache(repo: Path, cache_path: Path) -> dict:
    reachable = set(_git(repo, "rev-list", "--all").splitlines())
    cache = _read_cache(cache_path)
    scanned = set(cache["scanned"]) & reachable
    entries = {
        tag: [item for item in items if item["commit"] in reachable]
        for tag, items in cache["entries"].items()
    }
    entries = {tag: items for tag, items in entries.items() if items}

    for commit in sorted(reachable - scanned):
        paths = _git(
            repo,
            "ls-tree",
            "-r",
            "--name-only",
            commit,
            "--",
            "data/dsl/teams",
        ).splitlines()
        for path in paths:
            if not path.endswith("/assembly.yaml"):
                continue
            tag = provenance_tag(commit, path)
            entries.setdefault(tag, []).append(
                {"commit": commit, "assembly_path": path}
            )
        scanned.add(commit)

    updated = {
        "schema": _SCHEMA_VERSION,
        "scanned": sorted(scanned),
        "entries": entries,
    }
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(updated, indent=2, sort_keys=True) + "\n")
    return updated


def resolve_snapshot_provenance(
    snapshot_path: str | Path,
    repo_path: str | Path,
    cache_path: str | Path,
) -> ProvenanceMatch:
    """Resolve ch36's carrier to one reachable commit and assembly path."""
    snapshot = json.loads(Path(snapshot_path).read_text())
    tag = snapshot.get("ae_data", {}).get("ch", {}).get("36", {}).get("tags", "")
    if not tag:
        raise ValueError("missing provenance tag on channel 36")
    match = _TAG_RE.fullmatch(tag)
    if match is None:
        version = re.match(r"#sw(\d+)-", tag)
        if version and int(version.group(1)) != _SCHEMA_VERSION:
            raise ValueError(f"unsupported provenance schema: sw{version.group(1)}")
        raise ValueError(f"malformed provenance tag: {tag!r}")
    if int(match.group(1)) != _SCHEMA_VERSION:
        raise ValueError(f"unsupported provenance schema: sw{match.group(1)}")

    cache = _update_cache(Path(repo_path).resolve(), Path(cache_path))
    candidates = cache["entries"].get(tag, [])
    if not candidates:
        raise ValueError(f"unknown provenance tag: {tag}")
    if len(candidates) != 1:
        raise ValueError(f"ambiguous provenance tag: {tag}")
    return ProvenanceMatch(**candidates[0])


def reconstruct_baseline(
    match: ProvenanceMatch,
    repo_path: str | Path,
    output_path: str | Path,
) -> Path:
    """Render a baseline with the Snapwright version at its matched commit."""
    repo = Path(repo_path).resolve()
    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    worktrees = output.parent / ".provenance-worktrees"
    worktrees.mkdir(parents=True, exist_ok=True)
    worktree = worktrees / f"{match.commit[:12]}-{uuid.uuid4().hex[:8]}"

    _git(repo, "worktree", "add", "--detach", str(worktree), match.commit)
    try:
        assembly = worktree / match.assembly_path
        subprocess.run(
            [
                "uv",
                "run",
                "--project",
                str(worktree),
                "snapwright",
                "render",
                str(assembly),
                "--output",
                str(output),
            ],
            cwd=worktree,
            check=True,
            capture_output=True,
            text=True,
        )
    finally:
        _git(repo, "worktree", "remove", "--force", str(worktree))
    return output
