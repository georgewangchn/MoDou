"""Tests for asr.adapters.ousheng.snapshot (audit channel)."""
from pathlib import Path

import pytest

from asr.adapters.ousheng.snapshot import (
    SnapshotError,
    load_snapshot,
)
from tests.board_fixture import build_board


@pytest.fixture(scope="module")
def board(tmp_path_factory) -> Path:
    return build_board(tmp_path_factory.mktemp("board_snapshot"))


def test_load_snapshot_head(board: Path):
    snap = load_snapshot(board)
    assert snap.rev == "HEAD"
    assert snap.project["id"] == "synth-board"
    assert len(snap.systems["systems"]) == 3
    # 10 work items
    assert len(snap.work_items) == 10
    t101 = snap.work_items["T-101"]
    assert t101.schema_version == 2
    assert t101.status == "done"
    assert t101.evidence[0].type == "document"
    assert t101.evidence[0].locator == "docs/acceptance/T-101.md"


def test_design_frontmatter_parsed(board: Path):
    snap = load_snapshot(board)
    d = snap.designs["layered"]
    assert d.status == "agreed"
    assert d.systems == ["data", "mlake", "ui"]
    assert d.related_items == ["T-101", "T-102", "T-103", "T-104"]
    assert d.decided_by == "pm"
    assert "义务" in d.body


def test_decided_designs_and_t0_closure(board: Path):
    snap = load_snapshot(board)
    assert set(snap.decided_designs) == {"layered"}
    closure = snap.t0_closure()
    assert closure == {"T-101", "T-102", "T-103", "T-104"}


def test_snapshot_pinned_to_rev(board: Path):
    from tests.board_fixture import _git
    # Mutate the worktree after commit; snapshot must still see the old state
    (board / ".ousheng/work/T-101.yaml").write_text("schema_version: 2\nid: T-101\nGARBAGE: true\n")
    snap = load_snapshot(board)  # reads git objects, not the dirty worktree
    assert snap.work_items["T-101"].status == "done"
    _git(board, "checkout", "--", ".ousheng/work/T-101.yaml")


def test_unknown_schema_version_blocks(tmp_path: Path):
    board = build_board(tmp_path)
    bad = board / ".ousheng/work/T-101.yaml"
    bad.write_text(bad.read_text().replace("schema_version: 2", "schema_version: 99", 1))
    from tests.board_fixture import _git
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "bump schema")
    with pytest.raises(SnapshotError, match="schema_version"):
        load_snapshot(board)


def test_broken_yaml_blocks(tmp_path: Path):
    board = build_board(tmp_path)
    (board / ".ousheng/work/BUG-201.yaml").write_text(":\n  - [unclosed")
    from tests.board_fixture import _git
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "break yaml")
    with pytest.raises(SnapshotError, match="parse error|expected"):
        load_snapshot(board)


def test_missing_board_dir(tmp_path: Path):
    with pytest.raises(SnapshotError, match="not found"):
        load_snapshot(tmp_path / "nope")


def test_human_ack_parsed_and_visible(board: Path):
    """breaking+no-ack must be VISIBLE in the dossier (authorization-gap fuel)."""
    from asr.assurance.dossier import build_item_dossier
    snap = load_snapshot(board)
    # T-105 on the synth board: breaking contract without ack
    item = snap.work_items["T-105"]
    assert item.contract.get("breaking") is True
    assert item.human_ack is None
    d = build_item_dossier(snap, item)
    page = d.pages["tasks/T-105"]
    assert "human_ack" in page and "null" in page  # explicit absence, not hidden


def test_resolve_rev_pins_head_to_sha(tmp_path):
    """Regression (sim-lab S5): --as-of HEAD must be recorded as the sha it
    pointed at, never the symbolic name."""
    from asr.adapters.ousheng.snapshot import resolve_rev
    from tests.board_fixture import build_board

    board = build_board(tmp_path / "b")
    sha = resolve_rev(board, "HEAD")
    assert len(sha) == 40 and all(c in "0123456789abcdef" for c in sha)
    assert resolve_rev(board, sha) == sha  # explicit revs pass through


def test_real_board_nested_project_yaml(tmp_path):
    """Regression (P5, real tide-datax board): OuSheng v0.3 project.yaml wraps
    fields under a `project:` key — project["id"] used to come back None and
    report.board silently degraded to the directory name."""
    from tests.board_fixture import _git

    board = build_board(tmp_path)
    (board / ".ousheng/project.yaml").write_text(
        "schema_version: 1\nproject:\n    id: tide-datax\n    name: tide-datax\n")
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "nested project.yaml")
    snap = load_snapshot(board)
    assert snap.project.get("id") == "tide-datax"


def test_malformed_yaml_values_raise_snapshot_error_not_bare_exceptions():
    """万次模糊暴露：PyYAML 把未加引号的 2026-13-45 当隐式日期构造 → 裸 ValueError；
    _parse_work_item 的 int()/列表迭代无护栏 → ValueError/TypeError。契约是 fail-loud 的
    SnapshotError（board-assess 走 BLOCKED），不是未分类异常。"""
    from asr.adapters.ousheng.snapshot import SnapshotError, _load_yaml, _parse_work_item

    with pytest.raises(SnapshotError):
        _load_yaml("due_on: 2026-13-45", "work/T-001.yaml")
    base = {"schema_version": 2, "id": "T-001", "type": "task", "title": "t"}
    for bad in ({"schema_version": "x"}, {"revision": "abc"}, {"depends_on": 5},
                {"related_to": {"a": 1}}, {"evidence": 7}, {"contract": [1]}):
        with pytest.raises(SnapshotError):
            _parse_work_item("work/T-001.yaml", {**base, **bad})
    # 合法形状照常
    assert _parse_work_item("work/T-001.yaml", {**base, "depends_on": ["T-002"], "revision": 3}).revision == 3
