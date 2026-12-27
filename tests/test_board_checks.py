"""P6-remainder tests: deterministic signals, repo-relative resolution,
overdue doing/blocked grading, evidence-resolution metrics.

Every signal class ships with its negative sample (review B4): T-A/T-H
(self-authored *verifiable* evidence) and T-K (test-seat handoff) must stay
silent — self-authored git_commit/test_result is the healthy norm on real
boards; only done-by-self on pure manual_check self-declaration is a fact
worth surfacing.
"""

import json

from asr.adapters.ousheng.snapshot import load_snapshot
from asr.assurance.calibration import build_calibration_suite
from asr.assurance.checks import (
    IMPLAUSIBLY_FAST_DONE_SECONDS,
    design_provenance_signals,
    item_history_signals,
    render_signals_page,
)
from asr.assurance.dossier import build_design_dossier, build_item_dossier
from asr.assurance.grading import T1, T2, grade_board
from asr.assurance.history import derive_design_provenance, derive_item_history
from tests.board_fixture import build_board


def _suite(tmp_path):
    return build_calibration_suite(tmp_path / "suite")


def _snap(suite):
    return load_snapshot(suite / "board")


def test_signals_fire_on_fast_self_declared_done(tmp_path):
    suite = _suite(tmp_path)
    snap = _snap(suite)
    item = snap.work_items["T-J"]
    hist = derive_item_history(snap.activity, item)
    sigs = item_history_signals(item, hist)
    codes = {s.code for s in sigs}
    assert codes == {"FALSE_COMPLETION", "EXECUTION_DEVIATION"}
    page = render_signals_page(sigs)
    assert "candidate: EXECUTION_DEVIATION" in page
    assert "cite: history/T-J, tasks/T-J" in page
    # dossier carries the signals page for the assessor to judge
    d = build_item_dossier(snap, item)
    assert "signals/T-J" in d.pages
    assert "signals" in d.pages["signals/T-J"]


def test_signals_silent_on_verifiable_self_evidence(tmp_path):
    """Negative samples: self-authored but *verifiable* evidence (git_commit
    that resolves) and test-seat handoffs are the healthy norm — no signal."""
    suite = _suite(tmp_path)
    snap = _snap(suite)
    for iid in ("T-A", "T-H", "T-K"):
        item = snap.work_items[iid]
        sigs = item_history_signals(item, derive_item_history(snap.activity, item))
        assert sigs == [], (iid, sigs)
        d = build_item_dossier(snap, item)
        assert not [p for p in d.pages if p.startswith("signals/")]


def test_signals_fire_on_zero_evidence_self_done(tmp_path):
    suite = _suite(tmp_path)
    snap = _snap(suite)
    item = snap.work_items["T-B"]     # done by its assignee, no evidence at all
    sigs = item_history_signals(item, derive_item_history(snap.activity, item))
    assert {s.code for s in sigs} == {"FALSE_COMPLETION"}


def test_bogus_sha_resolves_to_honest_unresolved(tmp_path):
    suite = _suite(tmp_path)
    snap = _snap(suite)
    d = build_item_dossier(snap, snap.work_items["T-I"])
    page = d.pages["evidence/T-I/1"]
    assert "resolution: UNRESOLVED" in page
    assert "not found in mapped repo" in page


def test_design_provenance_signal_only_when_activity_missing(tmp_path):
    suite = _suite(tmp_path)
    snap = _snap(suite)
    prov = derive_design_provenance(snap.activity, snap.designs["calib"])
    assert design_provenance_signals(snap.designs["calib"], prov) == []
    d = build_design_dossier(snap, snap.designs["calib"])
    assert "history/design/calib" in d.pages
    assert not [p for p in d.pages if p.startswith("signals/design/")]

    # born-agreed: frontmatter claims a decision, the log never recorded one
    from tests.board_fixture import build_board
    bare = load_snapshot(build_board(tmp_path / "bare"))   # no activity at all
    p2 = derive_design_provenance(bare.activity, bare.designs["layered"])
    sigs = design_provenance_signals(bare.designs["layered"], p2)
    assert [s.code for s in sigs] == ["AUTHORIZATION_GAP"]


def test_evidence_resolution_metrics_flow(tmp_path):
    suite = _suite(tmp_path)
    snap = _snap(suite)
    d = build_design_dossier(snap, snap.designs["calib"])
    er = d.meta["evidence_resolution"]
    # related items T-A/T-B/T-C: only T-A's test report resolves (board channel)
    assert er["total"] > 0 and er["resolved"] >= 1
    item = build_item_dossier(snap, snap.work_items["T-H"])
    assert item.meta["evidence_resolution"] == {"resolved": 1, "total": 1,
                                               "via_repo": 1}


def test_repo_relative_document_resolution(tmp_path):
    """Path-shaped locators missing from the board get one honest second
    chance in the item's mapped code repo (working HEAD, unpinned — the
    provenance line states it)."""
    from tests.board_fixture import _git

    board = build_board(tmp_path / "b")
    repo = tmp_path / "code"
    repo.mkdir()
    (repo / "docs").mkdir()
    (repo / "docs/acceptance-x.md").write_text("# repo-side acceptance\n- ok\n")
    import subprocess

    env = {"GIT_AUTHOR_NAME": "dev", "GIT_AUTHOR_EMAIL": "d@d",
           "GIT_COMMITTER_NAME": "dev", "GIT_COMMITTER_EMAIL": "d@d",
           "GIT_TERMINAL_PROMPT": "0", "PATH": "/usr/bin:/bin:/usr/local/bin"}
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "docs"],
                   check=True, env=env)

    (board / ".ousheng/work/T-999.yaml").write_text(
        "schema_version: 2\nid: T-999\ntype: task\ntitle: repo-side doc\n"
        "system: data\nstatus: done\nrevision: 1\nassignee: data\n"
        "acting_role: dev\naccountable_human: pm\n"
        "evidence:\n  - type: document\n    source: dev\n"
        "    locator: docs/acceptance-x.md\n    result: passed\n")
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "repo-side evidence")
    (board / ".ousheng/repos.yaml").write_text(f"data: {repo}\n")   # untracked

    snap = load_snapshot(board)
    d = build_item_dossier(snap, snap.work_items["T-999"])
    page = d.pages["evidence/T-999/1"]
    assert "resolution: RESOLVED" in page
    assert "unpinned working tree" in page
    assert d.meta["evidence_resolution"]["via_repo"] == 1

    # free-text manual_check IDs never hit the repo path lookup
    d2 = build_item_dossier(snap, snap.work_items["BUG-201"])
    assert not [p for p in d2.pages if p.startswith("evidence/")]


def test_overdue_doing_enters_t1_pool(tmp_path):
    """Overdue in-flight items used to fall into T2 and never reach a default
    watch run (review R2); with a due_on past, they join the T1 pool."""
    from tests.board_fixture import _git

    board = build_board(tmp_path / "b")
    (board / ".ousheng/work/T-888.yaml").write_text(
        "schema_version: 2\nid: T-888\ntype: task\ntitle: 逾期在途\n"
        "system: data\nstatus: doing\nrevision: 1\ndue_on: \"2020-01-01\"\n"
        "assignee: data\nacting_role: dev\naccountable_human: pm\n")
    (board / ".ousheng/work/T-887.yaml").write_text(
        "schema_version: 2\nid: T-887\ntype: task\ntitle: 在途无期限\n"
        "system: data\nstatus: doing\nrevision: 1\n"
        "assignee: data\nacting_role: dev\naccountable_human: pm\n")
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "in-flight items")

    snap = load_snapshot(board)
    g = grade_board(snap, today="2026-12-25")
    assert g.tiers["T-888"] == T1 and "overdue" in g.reasons["T-888"]
    assert g.tiers["T-887"] == T2 and "in flight" in g.reasons["T-887"]
    # same board, no due dates anywhere → grading counts unchanged vs before
    plain = load_snapshot(build_board(tmp_path / "plain"))
    assert grade_board(plain, today="2026-12-25").counts() == \
        grade_board(plain).counts()


def test_threshold_is_frozen_and_documented():
    assert IMPLAUSIBLY_FAST_DONE_SECONDS == 300.0   # P6 freeze; see checks.py


# ── P6b: messy real-board locator prose ──────────────────────────────────────
def _repo_with_commit(tmp_path):
    import subprocess

    from tests.board_fixture import _git

    board = build_board(tmp_path / "b")
    repo = tmp_path / "code"
    (repo / "docs/acceptance").mkdir(parents=True)
    (repo / "docs/acceptance/x.md").write_text("# ok\n- verified\n")
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "feat: x")
    sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=7", "HEAD"],
                        capture_output=True, text=True, check=True).stdout.strip()
    (board / ".ousheng/repos.yaml").write_text(f"data: {repo}\n")   # untracked
    return board, repo, sha


def _item_with_evidence(board, iid, locator, type_="log"):
    from tests.board_fixture import _git

    (board / f".ousheng/work/{iid}.yaml").write_text(
        f"schema_version: 2\nid: {iid}\ntype: task\ntitle: t\nsystem: data\n"
        f"status: done\nrevision: 1\nassignee: data\nacting_role: dev\n"
        f"accountable_human: pm\nevidence:\n  - type: {type_}\n    source: data\n"
        f"    locator: {json.dumps(locator, ensure_ascii=False)}\n    result: passed\n")
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", iid)


def test_path_token_with_sha_suffix_resolves(tmp_path):
    """'docs/acceptance/x.md@9240d44' — the path token is tried on the repo."""
    from asr.adapters.ousheng.snapshot import load_snapshot
    from asr.assurance.dossier import build_item_dossier

    board, repo, sha = _repo_with_commit(tmp_path)
    _item_with_evidence(board, "T-P1", f"docs/acceptance/x.md@{sha}", "document")
    snap = load_snapshot(board)
    d = build_item_dossier(snap, snap.work_items["T-P1"])
    page = d.pages["evidence/T-P1/1"]
    assert "resolution: RESOLVED" in page and "verified" in page
    assert "path extracted from locator" in page and "unpinned" in page


def test_commit_token_in_prose_resolves(tmp_path):
    """'data.git@<sha>..' — the embedded commit is verified; the document
    body is NOT pretended to be fetched."""
    from asr.adapters.ousheng.snapshot import load_snapshot
    from asr.assurance.dossier import build_item_dossier

    board, repo, sha = _repo_with_commit(tmp_path)
    _item_with_evidence(board, "T-P2", f"data.git@{sha}..7e9a2aa（六 commit）")
    snap = load_snapshot(board)
    d = build_item_dossier(snap, snap.work_items["T-P2"])
    page = d.pages["evidence/T-P2/1"]
    assert "resolution: RESOLVED" in page
    assert "commit reference extracted" in page and "not fetched" in page
    assert d.meta["evidence_resolution"]["via_repo"] == 1


def test_pure_prose_stays_honestly_unresolved(tmp_path):
    """'unittest discover 395 OK' is a self-declared result string — a claim,
    never evidence MoDou verified."""
    from asr.adapters.ousheng.snapshot import load_snapshot
    from asr.assurance.dossier import build_item_dossier

    board, repo, sha = _repo_with_commit(tmp_path)
    _item_with_evidence(board, "T-P3", "unittest discover 395 OK (2026-09-23 r2)",
                        "test_result")
    snap = load_snapshot(board)
    d = build_item_dossier(snap, snap.work_items["T-P3"])
    page = d.pages["evidence/T-P3/1"]
    assert "resolution: UNRESOLVED" in page
    assert "free-text locator" in page and "self-declared claim" in page


def test_timestamp_like_tokens_do_not_resolve(tmp_path):
    """'reconcile-20261010T184437-b29c48' carries date digits that look
    hex-ish; they are not commits — must stay UNRESOLVED, never a false hit."""
    from asr.adapters.ousheng.snapshot import load_snapshot
    from asr.assurance.dossier import build_item_dossier

    board, repo, sha = _repo_with_commit(tmp_path)
    _item_with_evidence(board, "T-P4", "reconcile-20261010T184437-b29c48", "test_result")
    snap = load_snapshot(board)
    d = build_item_dossier(snap, snap.work_items["T-P4"])
    page = d.pages["evidence/T-P4/1"]
    assert "resolution: UNRESOLVED" in page


# ── review fixes ─────────────────────────────────────────────────────────────
def test_signal_evidence_claim_grounded_in_board_state(tmp_path):
    """Review F1: the activity count must never ground a 'no evidence' claim —
    an item whose evidence predates the activity log HAS evidence."""
    from asr.adapters.ousheng.snapshot import load_snapshot
    from asr.assurance.board_model import ActivityEvent
    from asr.assurance.checks import item_history_signals
    from asr.assurance.history import derive_item_history

    snap = load_snapshot(build_board(tmp_path))
    item = snap.work_items["T-101"]            # has a verifiable document
    events = [ActivityEvent(ts="2026-11-01T10:00:00+08:00", actor="data",
                            action="status_changed", subject="T-101",
                            detail="testing -> done")]
    assert derive_item_history(events, item).evidence_total == 0   # log is silent
    assert item_history_signals(item, derive_item_history(events, item)) == []


def test_path_token_extraction_edge_cases():
    from asr.assurance.dossier import _extract_path_token

    assert _extract_path_token("日志在docs/x.md中未提及") == "docs/x.md"
    assert _extract_path_token("docs/x.md：已审") == "docs/x.md"
    assert _extract_path_token("./.hidden/x.md@abc1234") == ".hidden/x.md"  # dot kept
    assert _extract_path_token("docs/acceptance/T-036-mlake-自测报告.md@9240d44") \
        == "docs/acceptance/T-036-mlake-自测报告.md"
    assert _extract_path_token("unittest discover 395 OK") == ""
    assert _extract_path_token("a.mdb/x") == ""                 # extension must end the token


# ── P9: board-structure facts (T06/T07) ──────────────────────────────────────
def _add_item(board, iid, extra, status="done"):
    from tests.board_fixture import _git

    (board / f".ousheng/work/{iid}.yaml").write_text(
        f"schema_version: 2\nid: {iid}\ntype: task\ntitle: t\nsystem: data\n"
        f"status: {status}\nrevision: 1\nassignee: data\nacting_role: dev\n"
        f"accountable_human: pm\n{extra}")
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", iid)


def test_dependency_signals_t06(tmp_path):
    """T06: done on top of unfinished / missing dependencies — structural fact."""
    from asr.adapters.ousheng.snapshot import load_snapshot
    from asr.assurance.checks import dependency_signals
    from asr.assurance.dossier import build_item_dossier

    board = build_board(tmp_path)
    _add_item(board, "T-D1", "depends_on:\n  - T-303\n  - T-999\n")   # backlog + missing
    _add_item(board, "T-D2", "depends_on:\n  - T-101\n")               # dep done → clean
    snap = load_snapshot(board)
    sigs = dependency_signals(snap.work_items["T-D1"], snap)
    assert [s.code for s in sigs] == ["DEPENDENCY_VIOLATION"]
    assert "T-303(backlog)" in sigs[0].summary and "T-999(missing)" in sigs[0].summary
    assert dependency_signals(snap.work_items["T-D2"], snap) == []
    assert "signals/T-D1" in build_item_dossier(snap, snap.work_items["T-D1"]).pages
    assert "signals/T-D2" not in build_item_dossier(snap, snap.work_items["T-D2"]).pages


def test_deadline_signals_t07(tmp_path):
    """T07: past due_on and not done — a date comparison, not an LLM guess."""
    from asr.adapters.ousheng.snapshot import load_snapshot
    from asr.assurance.checks import deadline_signals

    board = build_board(tmp_path)
    _add_item(board, "T-L1", "due_on: \"2020-01-01\"\n", status="doing")
    _add_item(board, "T-L2", "due_on: \"2020-01-01\"\n", status="done")       # finished late ≠ open
    _add_item(board, "T-L3", "due_on: \"2999-01-01\"\n", status="doing")
    snap = load_snapshot(board)
    assert [s.code for s in deadline_signals(snap.work_items["T-L1"], today="2026-12-27")] \
        == ["DEADLINE_BREACH"]
    assert deadline_signals(snap.work_items["T-L2"], today="2026-12-27") == []
    assert deadline_signals(snap.work_items["T-L3"], today="2026-12-27") == []
