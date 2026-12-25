"""P5 transport tests: clean-clone precheck + publish (pull --rebase → push).

OuSheng's MCP write gate commits everything under ``.ousheng/`` in one shot
and never pushes. MoDou must therefore (a) refuse to execute on a dirty clone
(uncommitted edits would be swept into the correction commit) and (b) own the
publish step: pull --rebase, push, never force, never re-create on failure.
"""
import subprocess

import pytest

from asr.adapters.ousheng.transport import (
    TransportError,
    assert_clean_clone,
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


def test_assert_clean_clone(tmp_path):
    board = build_board(tmp_path)
    assert_clean_clone(board)              # fixture commits everything
    (board / "uncommitted.txt").write_text("x")
    with pytest.raises(TransportError, match="not clean"):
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
