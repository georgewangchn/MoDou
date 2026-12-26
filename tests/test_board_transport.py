"""P5 transport tests: clean-clone precheck, sync precheck, publish (rebase+push).

OuSheng's MCP write gate commits everything under ``.ousheng/`` in one shot
and never pushes. MoDou must therefore (a) refuse to execute when the gate
could sweep unrelated dirt (tracked edits anywhere / untracked files under
``.ousheng/`` — but NOT harmless untracked files elsewhere, e.g. macOS
``.DS_Store``), (b) refuse to publish a clone already ahead of origin (push
publishes every local commit under MoDou's action), and (c) own the publish
step: pull --rebase, push, never force, never re-create on failure.
"""
import os
import subprocess

import pytest

from asr.adapters.ousheng.transport import (
    TransportError,
    assert_clean_clone,
    assert_synced_clone,
    current_branch,
    push_board,
)
from tests.board_fixture import _git, build_board


def _rev(repo) -> str:
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()


def _branch(repo) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True, text=True, check=True).stdout.strip()


def _add_remote(board) -> None:
    bare = board.parent / "remote.git"
    subprocess.run(["git", "init", "--bare", "-q", str(bare)], check=True)
    _git(board, "remote", "add", "origin", str(bare))
    _git(board, "push", "-q", "origin", f"HEAD:{_branch(board)}")


def test_assert_clean_clone_scoped_to_the_write_gate(tmp_path):
    board = build_board(tmp_path)
    assert_clean_clone(board)                    # fixture commits everything

    # untracked file OUTSIDE .ousheng/ (macOS .DS_Store style): not swept by
    # the gate's `git add .ousheng` — must NOT block
    (board / ".DS_Store").write_text("junk")
    assert_clean_clone(board)

    # untracked file under .ousheng/ — would be swept into the commit
    (board / ".ousheng/scratch.yaml").write_text("x")
    with pytest.raises(TransportError, match=r"under \.ousheng/"):
        assert_clean_clone(board)
    (board / ".ousheng/scratch.yaml").unlink()

    # tracked modification anywhere rides the single-commit gate
    item = board / ".ousheng/work/T-101.yaml"
    item.write_text(item.read_text() + "\n")
    with pytest.raises(TransportError, match="tracked files"):
        assert_clean_clone(board)


def test_push_board_roundtrip(tmp_path):
    board = build_board(tmp_path / "b")
    _add_remote(board)
    bare = board.parent / "remote.git"
    # nothing new — publish is a no-op that still succeeds
    assert push_board(board) == _rev(board)
    # a new local commit reaches the remote
    (board / ".ousheng/work/N-999.yaml").write_text(
        "schema_version: 2\nid: N-999\ntype: notice\ntitle: n\n"
        "system: data\nstatus: done\nrevision: 1\n")
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "correction items")
    sha = push_board(board)
    assert sha == _rev(board) == _rev(bare)


def test_assert_synced_clone(tmp_path):
    board = build_board(tmp_path / "b")

    # no origin ref yet — fail loud, with a local-only escape hatch
    with pytest.raises(TransportError, match="no origin/"):
        assert_synced_clone(board)

    _add_remote(board)
    assert_synced_clone(board)                   # synced: nothing ahead

    # someone's unpushed local commit would be published under MoDou's action
    (board / ".ousheng/work/N-998.yaml").write_text(
        "schema_version: 2\nid: N-998\ntype: notice\ntitle: draft\n"
        "system: data\nstatus: done\nrevision: 1\n")
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "draft")
    with pytest.raises(TransportError, match="local-only commits"):
        assert_synced_clone(board)


def test_push_board_requires_a_remote(tmp_path):
    board = build_board(tmp_path)
    with pytest.raises(TransportError, match="pull --rebase failed"):
        push_board(board)


def test_current_branch_refuses_detached_head(tmp_path):
    board = build_board(tmp_path)
    assert current_branch(board)  # normal clone: a real branch name
    _git(board, "checkout", "-q", "--detach")
    with pytest.raises(TransportError, match="detached HEAD"):
        current_branch(board)


def test_network_env_keeps_operator_git_config():
    """Review F1/R1: pull/push need the operator's credential helper etc. —
    the hermetic env (global gitconfig → /dev/null) is for read-only probes
    only; stripping it made HTTPS push fail after items were committed."""
    from asr.adapters.ousheng.transport import transport_git_env

    hermetic = transport_git_env(network=False)
    assert hermetic["GIT_CONFIG_GLOBAL"] == os.devnull
    network = transport_git_env(network=True)
    assert "GIT_CONFIG_GLOBAL" not in network
    assert network["GIT_TERMINAL_PROMPT"] == "0"
