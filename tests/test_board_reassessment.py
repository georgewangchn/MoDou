"""P9 T14/T15: re-verification labels (RESOLVED / STILL_DEVIATED) are a
fingerprint diff against the prior assessment — deterministic facts, never a
status override; an unavailable prior is stated, never assumed clean."""
import asyncio
from unittest.mock import patch

from asr.assurance.assessor import parse_assessor_output
from asr.assurance.pipeline import run_board_assessment
from asr.assurance.store import AssessmentStore
from tests.board_fixture import build_board

FINDING = ("[EVIDENCE_GAP][HIGH][0.9] subject: BUG-201 | expected: e | actual: a "
           "| evidence: tasks/BUG-201 | recommendation: r\n"
           "VERDICT:\nall_clear: no\ninsufficient: no\nbaseline: ok\n"
           "obligations: 0\ncovered: 0\nseam: na\noutcome: na\n")
CLEAR = ("ALL CLEAR\nVERDICT:\nall_clear: yes\ninsufficient: no\nbaseline: ok\n"
         "obligations: 0\ncovered: 0\nseam: na\noutcome: na\n")


def _run(board, store, item_text, **kw):
    async def fake(dossier, workdir):
        text = item_text if dossier.kind == "item" else CLEAR
        return parse_assessor_output(text, dossier.kind)
    with patch("asr.assurance.pipeline.assess_dossier", side_effect=fake):
        return asyncio.run(run_board_assessment(
            board_dir=board, items=["BUG-201"], store=store, **kw))


def _item(report):
    return next(a for a in report.assessments if a.subject == "BUG-201")


def test_reassessment_labels_by_fingerprint(tmp_path):
    board = build_board(tmp_path / "b")
    store = AssessmentStore(tmp_path / "s")

    r1 = _run(board, store, FINDING)
    a1 = _item(r1)
    assert a1.status == "DEVIATION" and len(a1.findings) == 1
    fp = a1.findings[0].fingerprint

    # T14: deviation gone on re-verification → RESOLVED
    r2 = _run(board, store, CLEAR, reassess_of=a1.assessment_id)
    a2 = _item(r2)
    lab = a2.scope["reassessment"]
    assert lab["verdict"] == "RESOLVED"
    assert lab["resolved"] == [fp] and lab["still_deviated"] == [] and lab["new"] == []
    assert a2.status == "PASS" and a2.reassessment_of == a1.assessment_id

    # T15: still present → STILL_DEVIATED (status untouched by the label)
    r3 = _run(board, store, FINDING, reassess_of=a1.assessment_id)
    a3 = _item(r3)
    lab3 = a3.scope["reassessment"]
    assert lab3["verdict"] == "STILL_DEVIATED" and lab3["still_deviated"] == [fp]
    assert a3.status == "DEVIATION"

    # other subjects in the same run are not labelled (prior is single-subject)
    design = next(a for a in r3.assessments if a.kind == "design")
    assert "reassessment" not in design.scope


def test_reassessment_prior_unavailable_is_stated(tmp_path):
    board = build_board(tmp_path / "b")
    r = _run(board, AssessmentStore(tmp_path / "s"), FINDING,
             reassess_of="ASM-DOES-NOT-EXIST")
    assert _item(r).scope["reassessment"]["status"] == "PRIOR_UNAVAILABLE"
