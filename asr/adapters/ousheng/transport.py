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

__all__ = [
    "TransportError",
    "assert_clean_clone",
    "assert_synced_clone",
    "current_branch",
    "push_board",
]


class TransportError(Exception):
    """Raised when the board clone fails a transport precondition."""


def transport_git_env(network: bool = False) -> dict[str, str]:
    """Env for board git commands.

    Read-only probes keep the hermetic env (no global gitconfig steering).
    Network commands (pull/push) must INHERIT the operator's git config —
    credential helpers, ``url.*.insteadOf``, ``core.sshCommand`` live in the
    global config, and stripping it makes an HTTPS push fail *after* the
    correction items are already committed locally. Only the interactive
    prompt stays disabled: missing credentials fail loud, never hang.
    """
    if not network:
        return hermetic_git_env()
    return {"GIT_TERMINAL_PROMPT": "0"}


def _git(board: Path, *args: str, network: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(board), *args],
        capture_output=True, text=True, env=transport_git_env(network),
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
    """Refuse to execute on a dirty clone — narrowed to what can actually be
    swept into MoDou's correction commit.

    OuSheng's write gate commits everything under ``.ousheng/`` in one shot:
    (a) any *tracked* modification or staged change anywhere would ride that
    commit; (b) an *untracked* file under ``.ousheng/`` would be added by
    ``git add .ousheng``. Untracked files elsewhere (``.DS_Store`` on macOS
    clones, scratch files) are irrelevant to the write gate and must not
    block — real boards carry them routinely. ``.gitignore``d board-local
    files (``me``, ``repos.yaml``) never appear in either check.
    """
    tracked = _git(board, "status", "--porcelain", "--untracked-files=no")
    if tracked.returncode != 0:
        raise TransportError(f"git status failed: {tracked.stderr.strip()[:200]}")
    if tracked.stdout.strip():
        raise TransportError(
            "board clone has uncommitted changes to tracked files — they "
            "would be swept into the correction commit by OuSheng's write "
            f"gate: {tracked.stdout.strip().splitlines()[0]}")
    ours = _git(board, "status", "--porcelain", "--", ".ousheng")
    if ours.returncode != 0:
        raise TransportError(f"git status failed: {ours.stderr.strip()[:200]}")
    if ours.stdout.strip():
        raise TransportError(
            "uncommitted/untracked files under .ousheng/ would be swept into "
            f"the correction commit by OuSheng's write gate: "
            f"{ours.stdout.strip().splitlines()[0]}")


def assert_synced_clone(board: Path) -> None:
    """Refuse to publish a clone that carries local-only commits.

    ``push_board`` pushes ``HEAD:<branch>`` — every commit on the local branch
    goes out under MoDou's action, not just the correction commit. Executing
    on a clone that is already ahead of origin would publish someone else's
    unpushed work. Requires an ``origin/<branch>`` ref to exist (fail-loud when
    the clone was never fetched).
    """
    branch = current_branch(board)
    have = _git(board, "rev-parse", "--verify", "-q", f"refs/remotes/origin/{branch}")
    if have.returncode != 0:
        raise TransportError(
            f"no origin/{branch} ref — fetch the board remote first, or pass "
            "--execute without --push for a local-only writeback")
    count = _git(board, "rev-list", "--count", f"origin/{branch}..HEAD")
    if count.returncode != 0:
        raise TransportError(f"git rev-list failed: {count.stderr.strip()[:200]}")
    if count.stdout.strip() != "0":
        raise TransportError(
            "board clone has local-only commits (ahead of origin) — push would "
            "publish them under MoDou's action; sync or drop them first: "
            f"{count.stdout.strip()} commit(s)")


def push_board(board: Path) -> str:
    """pull --rebase then push the current branch; returns the pushed sha."""
    branch = current_branch(board)
    pull = _git(board, "pull", "--rebase", "origin", branch, network=True)
    if pull.returncode != 0:
        raise TransportError(
            "git pull --rebase failed — resolve manually and push; correction "
            "items are already committed locally, never re-create them: "
            + pull.stderr.strip()[:300])
    push = _git(board, "push", "origin", f"HEAD:{branch}", network=True)
    if push.returncode != 0:
        raise TransportError(
            "git push failed — items are committed locally; resolve and push "
            "manually, never re-create them: " + push.stderr.strip()[:300])
    sha = _git(board, "rev-parse", "HEAD")
    if sha.returncode != 0:
        raise TransportError(f"git rev-parse failed: {sha.stderr.strip()[:200]}")
    return sha.stdout.strip()
