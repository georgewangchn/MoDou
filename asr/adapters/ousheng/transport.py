"""Board git transport — the writeback's publish step (P5).

OuSheng's MCP write gate commits locally and never pushes (single commit of
everything under ``.ousheng/``). Publishing the correction items to the board
remote is MoDou's own responsibility (design baseline §3.3/§3.4(7)):
pull --rebase, then push, never force. A non-fast-forward or rebase conflict
fails loudly — the items already exist locally and re-creating them is
forbidden (at-most-once); a human resolves and pushes.

Precondition: a *clean* writable clone. OuSheng's write path commits all of
``.ousheng/`` in one shot, so any uncommitted local edit would be swept into
MoDou's correction commit — refuse before that can happen.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from asr.envs import hermetic_git_env

__all__ = ["TransportError", "assert_clean_clone", "push_board", "current_branch"]


class TransportError(Exception):
    """Raised when the board clone fails a transport precondition."""


def _git(board: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(board), *args],
        capture_output=True, text=True, env=hermetic_git_env(),
    )


def current_branch(board: Path) -> str:
    proc = _git(board, "rev-parse", "--abbrev-ref", "HEAD")
    if proc.returncode != 0:
        raise TransportError(f"git rev-parse failed: {proc.stderr.strip()[:200]}")
    branch = proc.stdout.strip()
    if branch == "HEAD":
        raise TransportError(
            "board clone is in detached HEAD state; refusing to publish")
    return branch


def assert_clean_clone(board: Path) -> None:
    """Refuse to execute on a dirty clone.

    OuSheng's write gate commits everything under ``.ousheng/`` in a single
    commit, so uncommitted local edits would be swept into MoDou's correction
    commit and pushed under MoDou's name.
    """
    proc = _git(board, "status", "--porcelain")
    if proc.returncode != 0:
        raise TransportError(f"git status failed: {proc.stderr.strip()[:200]}")
    if proc.stdout.strip():
        first = proc.stdout.strip().splitlines()[0]
        raise TransportError(
            "board clone is not clean — uncommitted changes would be swept "
            f"into the correction commit by OuSheng's write gate: {first}")


def push_board(board: Path) -> str:
    """pull --rebase then push the current branch; returns the pushed sha."""
    branch = current_branch(board)
    pull = _git(board, "pull", "--rebase", "origin", branch)
    if pull.returncode != 0:
        raise TransportError(
            "git pull --rebase failed — resolve manually and push; correction "
            "items are already committed locally, never re-create them: "
            + pull.stderr.strip()[:300])
    push = _git(board, "push", "origin", f"HEAD:{branch}")
    if push.returncode != 0:
        raise TransportError(
            "git push failed — items are committed locally; resolve and push "
            "manually, never re-create them: " + push.stderr.strip()[:300])
    sha = _git(board, "rev-parse", "HEAD")
    if sha.returncode != 0:
        raise TransportError(f"git rev-parse failed: {sha.stderr.strip()[:200]}")
    return sha.stdout.strip()
