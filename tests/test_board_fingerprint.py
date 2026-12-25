"""P5 regressions: fingerprints are content-addressed (design baseline §6.2(4)).

The pre-P5 stamper pinned the baseline version to the whole-board commit sha
(and ``subject.revision`` was never populated), so ANY unrelated board commit
rotated every fingerprint: watch cycles re-flagged persistent findings as
"new", the writeback idempotency gate never matched (duplicate corrections
every cycle), and trend recurrence/resolution was noise.
"""
import asyncio
from unittest.mock import patch

from asr.assurance.feedback import CorrectionsLedger, WritebackPolicy, plan_writeback
from asr.assurance.pipeline import run_board_assessment
from tests.board_fixture import _git, build_board

ITEM_OUT = ("[EVIDENCE_GAP][HIGH][0.9] subject: BUG-201 | expected: e | actual: a "
            "| evidence: tasks/BUG-201 | recommendation: r\n"
            "VERDICT:\nall_clear: no\ninsufficient: no\nbaseline: ok\n"
            "obligations: 0\ncovered: 0\nseam: na\noutcome: na\n")
DESIGN_OUT = ("VERDICT:\nall_clear: yes\ninsufficient: no\nbaseline: ok\n"
              "obligations: 4\ncovered: 4\nseam: proven\noutcome: proven\n")


async def _fake(dossier, workdir):
    from asr.assurance.assessor import parse_assessor_output
    text = DESIGN_OUT if dossier.kind == "design" else ITEM_OUT
    return parse_assessor_output(text, dossier.kind)


def _run(board):
    with patch("asr.assurance.pipeline.assess_dossier", side_effect=_fake):
        return asyncio.run(run_board_assessment(board_dir=board, sample_rate=1.0))


def _fps(report):
    return {(a.subject, f.code): f.fingerprint
            for a in report.assessments for f in a.findings}


def _add_unrelated_notice(board) -> None:
    (board / ".ousheng/work/N-999.yaml").write_text(
        "schema_version: 2\nid: N-999\ntype: notice\ntitle: unrelated\n"
        "system: data\nstatus: done\nrevision: 1\n")
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "unrelated notice")


def test_fingerprint_stable_across_unrelated_board_commit(tmp_path):
    board = build_board(tmp_path)
    r1 = _run(board)
    _add_unrelated_notice(board)
    r2 = _run(board)
    assert r1.as_of_commit != r2.as_of_commit      # the board moved…
    assert _fps(r1) == _fps(r2)                   # …but the deviation fact didn't


def test_fingerprint_changes_when_subject_evidence_changes(tmp_path):
    board = build_board(tmp_path)
    r1 = _run(board)
    # the subject itself gains evidence → the fact is no longer the same gap
    item = board / ".ousheng/work/BUG-201.yaml"
    item.write_text(item.read_text() +
                    "evidence:\n  - type: document\n    source: dev\n"
                    "    locator: docs/x.md\n    result: passed\n")
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "BUG-201 evidence added")
    r2 = _run(board)
    assert (_fps(r1)["BUG-201", "EVIDENCE_GAP"]
            != _fps(r2)["BUG-201", "EVIDENCE_GAP"])


def test_writeback_idempotency_survives_board_movement(tmp_path):
    """The original bug, end to end: dedup keys on the fact, not the rev."""
    board = build_board(tmp_path)
    r1 = _run(board)
    a1 = next(a for a in r1.assessments if a.subject == "BUG-201").to_dict()
    a1.setdefault("scope", {})["subject_systems"] = {"BUG-201": "ui"}
    led = CorrectionsLedger(tmp_path / "corr.jsonl")
    plan1 = plan_writeback(a1, WritebackPolicy(), led.open_fingerprints(), set())
    assert len(plan1) == 1
    led.append(plan1[0], "OPEN", board="synth-board")

    _add_unrelated_notice(board)
    r2 = _run(board)
    a2 = next(a for a in r2.assessments if a.subject == "BUG-201").to_dict()
    a2.setdefault("scope", {})["subject_systems"] = {"BUG-201": "ui"}
    plan2 = plan_writeback(a2, WritebackPolicy(), led.open_fingerprints(), set())
    assert plan2 == []                      # no duplicate correction item


def test_content_digests_separate_claim_from_evidence(tmp_path):
    """Declaration digest tracks the claim (incl. completion state); evidence
    digest tracks the backing facts — they move independently. CAS tokens
    (revision) and responsibility fields are excluded: bumping revision on an
    unrelated update (report_progress / assign) must NOT rotate fingerprints."""
    from asr.adapters.ousheng.snapshot import load_snapshot
    from asr.assurance.board_model import (
        item_declaration_digest,
        item_evidence_digest,
    )

    snap = load_snapshot(build_board(tmp_path))
    item = snap.work_items["T-101"]
    d0, e0 = item_declaration_digest(item), item_evidence_digest(item)

    item.status = "doing"                  # claim changed…
    assert item_declaration_digest(item) != d0
    assert item_evidence_digest(item) == e0        # …facts untouched

    item.status = "done"
    item.evidence[0].result = "failed"     # facts changed…
    assert item_evidence_digest(item) != e0
    assert item_declaration_digest(item) == d0    # …claim restored

    # CAS token + responsibility churn: neither claim nor facts moved
    item.revision += 7
    item.priority = "P0"
    item.assignee, item.acting_role = "someone-else", "other-role"
    item.detected_by, item.accountable_human = "x", "y"
    assert item_declaration_digest(item) == d0
    assert item_evidence_digest(item) != e0        # evidence edit above stands


def test_finding_subject_records_revision_and_no_silent_fallback(tmp_path):
    """Audit chain: findings carry the subject's item revision; subjects the
    digests could not resolve degrade to rev-pinned fingerprints explicitly
    (recorded in scope), never silently."""
    board = build_board(tmp_path)
    r = _run(board)
    a = next(a for a in r.assessments if a.subject == "BUG-201")
    f = a.findings[0]
    assert f.subject["revision"] == 1
    assert "fingerprint_fallback_subjects" not in a.scope
