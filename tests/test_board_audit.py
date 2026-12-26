"""P8 audit-trail tests: dossier sidecar + audit block make assessments
replayable on the dossier + protocol (design baseline §6.4)."""
import asyncio
import hashlib
import json
from unittest.mock import patch

from asr.assurance.assessor import parse_assessor_output
from asr.assurance.pipeline import run_board_assessment
from asr.assurance.store import AssessmentStore
from tests.board_fixture import build_board

ITEM_OUT = ("[EVIDENCE_GAP][HIGH][0.9] subject: BUG-201 | expected: e | actual: a "
            "| evidence: tasks/BUG-201 | recommendation: r\n"
            "VERDICT:\nall_clear: no\ninsufficient: no\nbaseline: ok\n"
            "obligations: 0\ncovered: 0\nseam: na\noutcome: na\n")
DESIGN_OUT = ("VERDICT:\nall_clear: yes\ninsufficient: no\nbaseline: ok\n"
              "obligations: 4\ncovered: 4\nseam: proven\noutcome: proven\n")


def _fake_llm(dossier, workdir):
    text = DESIGN_OUT if dossier.kind == "design" else ITEM_OUT
    r = parse_assessor_output(text, dossier.kind)
    r.prompt_sha256 = "sha256:" + hashlib.sha256(b"prompt").hexdigest()
    r.tokens = {"prompt": 10, "completion": 20, "total": 30}
    return r


def test_audit_block_and_dossier_sidecar(tmp_path):
    board = build_board(tmp_path / "b")
    store = AssessmentStore(tmp_path / "store")
    with patch("asr.assurance.pipeline.assess_dossier", side_effect=_fake_llm):
        report = asyncio.run(run_board_assessment(
            board_dir=board, sample_rate=1.0, store=store))
    a = next(a for a in report.assessments if a.subject == "BUG-201")
    audit = a.scope["audit"]
    assert audit["mode"] == "llm" and audit["model"] is None   # never guessed
    assert audit["prompt_sha256"].startswith("sha256:")
    assert audit["tokens"] == {"prompt": 10, "completion": 20, "total": 30}
    assert "EVIDENCE_GAP" in audit["assessor_raw"]
    sidecar = tmp_path / "store" / audit["dossier_sidecar"]
    rendered = sidecar.read_text()
    assert "===== PAGE tasks/BUG-201 =====" in rendered
    assert audit["dossier_sha256"] == "sha256:" + hashlib.sha256(
        rendered.encode()).hexdigest()
    # the archived JSON carries the same audit block
    data = json.loads((tmp_path / "store" / f"{a.assessment_id}.json").read_text())
    assert data["scope"]["audit"]["dossier_sidecar"] == audit["dossier_sidecar"]


def test_plumbing_mode_audit_is_honest(tmp_path):
    """no-llm runs record mode=plumbing with no prompt — nothing pretend."""
    board = build_board(tmp_path / "b")
    store = AssessmentStore(tmp_path / "store")
    report = asyncio.run(run_board_assessment(
        board_dir=board, no_llm=True, store=store))
    audit = report.assessments[0].scope["audit"]
    assert audit["mode"] == "plumbing"
    assert audit["prompt_sha256"] is None and audit["tokens"] is None
    assert audit["assessor_raw"] == ""


def test_no_store_no_sidecar(tmp_path):
    board = build_board(tmp_path / "b")
    with patch("asr.assurance.pipeline.assess_dossier", side_effect=_fake_llm):
        report = asyncio.run(run_board_assessment(board_dir=board))
    assert report.assessments[0].scope["audit"]["dossier_sidecar"] is None
