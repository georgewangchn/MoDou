"""P6 increment-1 tests: execution history + git_commit evidence resolution.

The activity log is the 'Execution + Evidence' record the unified scheme
promises (Final-1.0 §5.5): who created, who moved to done, who authored
evidence. Derived here deterministically — the pre-P6 assessor had to guess
these facts from prose and produced at least one likely false positive on
the real board (model-config-ownership "born-agreed" — its deciding
activity timestamp matches frontmatter decided_at to the microsecond).
"""

from asr.adapters.ousheng.snapshot import load_repo_map, load_snapshot
from asr.assurance.dossier import build_design_dossier, build_item_dossier
from asr.assurance.history import (
    derive_design_provenance,
    derive_item_history,
    parse_ts,
)
from tests.board_fixture import _git, add_activity, build_board


def test_parse_ts_handles_go_nanosecond_fractions():
    assert parse_ts("2026-11-01T10:00:00.100000000+08:00") is not None
    assert parse_ts("2026-11-01T10:00:00+08:00") is not None
    assert parse_ts("not-a-timestamp") is None


def test_activity_loaded_and_skipped_counted(tmp_path):
    board = add_activity(build_board(tmp_path))
    snap = load_snapshot(board)
    assert len(snap.activity) == 8 and snap.activity_skipped == 0
    done = [e for e in snap.activity if e.detail.endswith("-> done")]
    assert {e.actor for e in done} == {"data", "ui"}
    # a board without an activity dir simply has no history (tolerant)
    bare = load_snapshot(build_board(tmp_path / "bare"))
    assert bare.activity == []


def test_item_history_facts(tmp_path):
    board = add_activity(build_board(tmp_path))
    snap = load_snapshot(board)

    legit = derive_item_history(snap.activity, snap.work_items["T-101"])
    # created by data, evidence authored by the *test* seat, done by data:
    # self-done but independently evidenced — the legitimate pattern
    assert legit.created_by == "data" and legit.done_by == "data"
    assert legit.done_by_self is True
    assert legit.evidence_authors == ["test"]
    assert legit.self_evidence == 0 and legit.self_evidence_ratio == 0.0
    assert legit.lead_time_seconds is not None and legit.lead_time_seconds > 0

    selfcert = derive_item_history(snap.activity, snap.work_items["BUG-201"])
    # created and moved to done in ~2 seconds by its own assignee, no
    # evidence: the self-certification pattern, visible as a fact
    assert selfcert.done_by == "ui" and selfcert.done_by_self is True
    assert selfcert.evidence_total == 0 and selfcert.self_evidence_ratio is None
    assert selfcert.lead_time_seconds is not None and selfcert.lead_time_seconds < 10


def test_design_provenance_detects_missing_decide_activity(tmp_path):
    board = add_activity(build_board(tmp_path))
    snap = load_snapshot(board)
    # "layered" has a design_decided activity by pm
    p = derive_design_provenance(snap.activity, snap.designs["layered"])
    assert p.decided_by_tool is True and p.decided_activity_actor == "pm"

    # the real-board born-agreed pattern: frontmatter claims pm decided,
    # the activity log disagrees → authorization-gap candidate, as a fact
    empty = load_snapshot(build_board(tmp_path / "b2"))   # no activity at all
    q = derive_design_provenance(empty.activity, empty.designs["layered"])
    assert q.decided_by_tool is False


def test_dossier_carries_history_pages(tmp_path):
    board = add_activity(build_board(tmp_path))
    snap = load_snapshot(board)
    item = build_item_dossier(snap, snap.work_items["T-101"])
    assert "history/T-101" in item.pages
    assert "evidence_authors" in item.pages["history/T-101"]

    design = build_design_dossier(snap, snap.designs["layered"])
    assert "history/design/layered" in design.pages
    assert "decided_by_tool: true" in design.pages["history/design/layered"]
    for iid in ("T-101", "T-102", "T-103", "T-104"):
        assert f"history/{iid}" in design.pages
    # context page is scope-honest about the history source
    assert "activity_events: 8" in design.pages["context"]

    # boards without activity: no history pages, context says zero
    bare = load_snapshot(build_board(tmp_path / "bare"))
    d2 = build_design_dossier(bare, bare.designs["layered"])
    assert not [p for p in d2.pages if p.startswith("history/")]
    assert "activity_events: 0" in d2.pages["context"]


def test_git_commit_evidence_resolves_via_repo_map(tmp_path):
    """Real-board shape: git_commit locators are SHAs of *code* repos; the
    mapping is the board's own working-tree .ousheng/repos.yaml convention
    (machine-local, git-ignored). With the map present the commit resolves
    (existence + author/date/subject); without it the page stays honestly
    UNRESOLVED with the reason."""
    import subprocess

    board = build_board(tmp_path / "b")
    # a synthetic code repo for system "data" with one known commit
    repo = tmp_path / "datax-data"
    repo.mkdir()
    (repo / "README.md").write_text("code\n")
    env = {"GIT_AUTHOR_NAME": "dev", "GIT_AUTHOR_EMAIL": "d@d",
           "GIT_COMMITTER_NAME": "dev", "GIT_COMMITTER_EMAIL": "d@d",
           "GIT_TERMINAL_PROMPT": "0", "PATH": "/usr/bin:/bin:/usr/local/bin"}
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "feat: T-105 api"],
                   check=True, env=env)
    sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=7", "HEAD"],
                        capture_output=True, text=True, check=True).stdout.strip()

    # point the fixture's T-105 git_commit evidence at the real sha
    item = board / ".ousheng/work/T-105.yaml"
    item.write_text(item.read_text().replace("locator: deadbeef", f"locator: {sha}"))
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "real sha evidence")

    mapping = tmp_path / "repos.yaml"
    mapping.write_text(f"data: {repo}\n")

    snap = load_snapshot(board, repo_map_override=mapping)
    assert snap.repo_map == {"data": str(repo)}
    assert snap.repo_map_source == str(mapping)
    d = build_item_dossier(snap, snap.work_items["T-105"])
    page = d.pages["evidence/T-105/1"]
    assert "resolution: RESOLVED" in page
    assert "feat: T-105 api" in page          # commit subject, not just existence

    # source recorded on the context page for auditability
    assert "repo_map_source" in d.pages["context"]

    # and without a mapping: honestly UNRESOLVED with the reason
    bare_snap = load_snapshot(build_board(tmp_path / "bare"))
    d2 = build_item_dossier(bare_snap, bare_snap.work_items["T-105"])
    assert "resolution: UNRESOLVED" in d2.pages["evidence/T-105/1"]
    assert "code-repo mapping" in d2.pages["evidence/T-105/1"]

    # working-tree convention: repos.yaml read from the board dir itself
    (board / ".ousheng/repos.yaml").write_text(f"data: {repo}\n")   # untracked
    wt = load_snapshot(board)
    assert wt.repo_map == {"data": str(repo)}
    assert load_repo_map(board)[1].endswith("repos.yaml")
