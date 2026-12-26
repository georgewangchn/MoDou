"""P3 writeback tests: policy planning, idempotency, MCP protocol, CLI."""
import json
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from asr.adapters.ousheng.sink import OuShengCorrectionSink, pointer_locator
from asr.assurance.feedback import (
    CorrectionsLedger,
    WritebackPolicy,
    corrections_from_snapshot,
    execute_writeback,
    false_positive_fingerprints,
    plan_writeback,
    subject_systems_from_snapshot,
)
from asr.cli.main import cli

FAKE = str(Path(__file__).parent / "fake_mcp_server.py")


def calibrated_ledger(tmp_path, name="quality.jsonl") -> str:
    """A quality ledger that passes the writeback calibration gate: ≥20
    PM marks on the current fingerprint scheme with precision ≥ 0.8."""
    from asr.assurance.calibration import QualityLedger

    led = QualityLedger(Path(tmp_path) / name)
    for i in range(20):
        led.mark(f"sha256:{i:016x}", "tp", "pm")
    return str(led.path)


def make_assessment(tmp: Path, findings=None) -> Path:
    findings = findings if findings is not None else [
        {"code": "EVIDENCE_GAP", "severity": "high", "confidence": 0.9,
         "subject": {"work_item": "T-101", "revision": 1},
         "expected": "e", "actual": "a", "recommendation": "r",
         "evidence_refs": ["tasks/T-B"], "fingerprint": "sha256:aaa"},
        {"code": "TASK_COVERAGE_GAP", "severity": "low", "confidence": 0.7,
         "subject": {"work_item": None}, "expected": "e2", "actual": "a2",
         "recommendation": "r2", "evidence_refs": ["baseline/x/design.md"],
         "fingerprint": "sha256:bbb"},
        {"code": "FALSE_COMPLETION", "severity": "critical", "confidence": 0.95,
         "subject": {"work_item": "T-102", "revision": 2},
         "expected": "e3", "actual": "a3", "recommendation": "r3",
         "evidence_refs": ["tasks/T-C"], "fingerprint": "sha256:ccc"},
    ]
    p = tmp / "asm.json"
    p.write_text(json.dumps({
        "schema_version": "modou/assessment@1.0", "assessment_id": "ASM-TEST",
        "kind": "item", "subject": "T-101", "status": "DEVIATION",
        "scope": {"board": "synth-board", "as_of_commit": "HEAD",
                  "subject_systems": {"T-101": "data", "T-102": "data"}},
        "findings": findings}, ensure_ascii=False))
    return p


def test_plan_filters_severity_and_budget():
    import pathlib
    import tempfile

    from asr.adapters.ousheng.snapshot import load_snapshot
    from tests.board_fixture import build_board
    with tempfile.TemporaryDirectory() as td:
        snap = load_snapshot(build_board(pathlib.Path(td)))
        systems = subject_systems_from_snapshot(snap)
        data = json.loads(make_assessment(pathlib.Path(td)).read_text())
        data["scope"]["subject_systems"] = systems
        plan = plan_writeback(data, WritebackPolicy(), set(), set())
        # low filtered; high + critical kept, budget 5
        assert [c.fingerprint for c in plan] == ["sha256:aaa", "sha256:ccc"]
        assert plan[0].system == "data" and "[MODOU]" in plan[0].title
        assert "fingerprint=sha256:aaa" in plan[0].description
        # budget
        plan1 = plan_writeback(data, WritebackPolicy(max_items=1), set(), set())
        assert len(plan1) == 1


def test_plan_dedup_and_fp_blacklist(tmp_path):
    data = json.loads(make_assessment(tmp_path).read_text())
    data["scope"]["subject_systems"] = {"T-101": "data", "T-102": "data", "*": "data"}
    plan = plan_writeback(data, WritebackPolicy(),
                          open_fingerprints={"sha256:aaa"},
                          fp_fingerprints={"sha256:ccc"})
    assert [c.fingerprint for c in plan] == []  # aaa open, ccc blacklisted


def test_no_system_means_report_only(tmp_path):
    data = json.loads(make_assessment(tmp_path).read_text())
    data["scope"]["subject_systems"] = {}
    assert plan_writeback(data, WritebackPolicy(), set(), set()) == []


def test_ledger_ids_and_states(tmp_path):
    led = CorrectionsLedger(tmp_path / "c.jsonl")
    assert led.open_fingerprints() == set()
    assert led.next_id(WritebackPolicy()) == "MD-900"
    from asr.assurance.feedback import Correction
    c = Correction(fingerprint="f1", code="X", severity="high", subject="T-101",
                   system="data", title="t", description="d", assessment_id="A",
                   new_id="MD-900")
    led.append(c, "OPEN", board="b")
    assert led.open_fingerprints() == {"f1"}
    assert led.next_id(WritebackPolicy()) == "MD-901"


def test_fp_fingerprints_from_quality_ledger(tmp_path):
    """The fp blacklist only honors marks stamped with the CURRENT fingerprint
    scheme — legacy-scheme fingerprints can never match current findings."""
    from asr.assurance.compose import FINGERPRINT_SCHEME

    q = tmp_path / "q.jsonl"
    q.write_text(json.dumps({"fingerprint": "f1", "verdict": "fp"}) + "\n"
                 + json.dumps({"fingerprint": "f2", "verdict": "tp"}) + "\n"
                 + json.dumps({"fingerprint": "f3", "verdict": "fp",
                               "fingerprint_scheme": FINGERPRINT_SCHEME}) + "\n")
    assert false_positive_fingerprints(q) == {"f3"}   # legacy f1 ignored


def test_plan_excludes_decision_layer_codes(tmp_path):
    """P5 routing: baseline-quality findings (BASELINE_DEFICIENT /
    SPEC_INCOMPLETE) belong to the MOSS feedback channel and must never become
    agent bug items on the board — "the design is vague" is not something an
    executor can rework away. TARGET_MISS stays eligible (dual-routed: the
    missing integration evidence IS an executable gap)."""
    findings = [
        {"code": "BASELINE_DEFICIENT", "severity": "high", "confidence": 0.9,
         "subject": {"work_item": "T-101", "revision": 1},
         "expected": "e", "actual": "a", "recommendation": "r",
         "evidence_refs": ["baseline/x/design.md"], "fingerprint": "sha256:dec1"},
        {"code": "SPEC_INCOMPLETE", "severity": "high", "confidence": 0.9,
         "subject": {"work_item": "T-101", "revision": 1},
         "expected": "e", "actual": "a", "recommendation": "r",
         "evidence_refs": ["baseline/x/design.md"], "fingerprint": "sha256:dec2"},
        {"code": "TARGET_MISS", "severity": "critical", "confidence": 0.9,
         "subject": {"work_item": "T-101", "revision": 1},
         "expected": "e", "actual": "a", "recommendation": "r",
         "evidence_refs": ["baseline/x/design.md"], "fingerprint": "sha256:miss1"},
        {"code": "EVIDENCE_GAP", "severity": "high", "confidence": 0.9,
         "subject": {"work_item": "T-101", "revision": 1},
         "expected": "e", "actual": "a", "recommendation": "r",
         "evidence_refs": ["tasks/T-101"], "fingerprint": "sha256:exec1"},
    ]
    p = make_assessment(tmp_path, findings=findings)
    data = json.loads(p.read_text())
    data["scope"]["subject_systems"] = {"T-101": "data"}
    plan = plan_writeback(data, WritebackPolicy(), set(), set())
    assert [c.fingerprint for c in plan] == ["sha256:miss1", "sha256:exec1"]


# ── MCP client against fake server ──────────────────────────────────────────
def test_mcp_client_protocol(tmp_path):
    from asr.adapters.ousheng.mcp_client import OuShengMCPClient
    logf = tmp_path / "mcp.log"
    with OuShengMCPClient(str(tmp_path), cmd=[sys.executable, FAKE, str(logf)]) as c:
        tools = c.list_tools()
        assert tools[0]["name"] == "create_work_item"
        res = c.call_tool("create_work_item", {"path": "/x", "id": "MD-900"})
        assert "ok:create_work_item" in res["content"][0]["text"]
    calls = [json.loads(l) for l in logf.read_text().splitlines()]
    init = [c for c in calls if c["method"] == "initialize"][0]
    assert init["params"]["clientInfo"]["name"] == "modou"
    create = [c for c in calls if c["method"] == "tools/call"][0]
    assert create["params"]["name"] == "create_work_item"
    assert create["params"]["arguments"]["id"] == "MD-900"


def test_mcp_client_tool_error_raises(tmp_path):
    from asr.adapters.ousheng.mcp_client import MCPError, OuShengMCPClient
    with OuShengMCPClient(str(tmp_path), cmd=[sys.executable, FAKE, str(tmp_path / "l")]) as c:
        with pytest.raises(MCPError, match="tool-error"):
            c.call_tool("create_work_item", {"fail": True})


def test_execute_writeback_at_most_once(tmp_path):
    from asr.adapters.ousheng.mcp_client import OuShengMCPClient
    data = json.loads(make_assessment(tmp_path).read_text())
    led = CorrectionsLedger(tmp_path / "c.jsonl")

    # failing server: corrections land PENDING, no retry storm
    class Failing(OuShengMCPClient):
        def call_tool(self, name, args):
            raise RuntimeError("timeout")

    plan = plan_writeback(data, WritebackPolicy(), set(), set())
    with Failing(str(tmp_path)) as c:
        results = execute_writeback(plan, OuShengCorrectionSink(c), led, "b",
                                    WritebackPolicy(), dry_run=False)
    assert all(r.state == "FAILED" for r in results)
    assert led.entries()[0]["state"] == "PENDING"

    # successful server
    plan2 = plan_writeback(data, WritebackPolicy(), set(), set())
    with OuShengMCPClient(str(tmp_path), cmd=[sys.executable, FAKE, str(tmp_path / "mcp.log")]) as c:
        results = execute_writeback(plan2, OuShengCorrectionSink(c), led, "b",
                                    WritebackPolicy(), dry_run=False)
    assert all(r.state == "CREATED" for r in results)
    # re-plan with the now-open fingerprints → empty (idempotent)
    assert plan_writeback(data, WritebackPolicy(), led.open_fingerprints(), set()) == []


def _seed(logf, name, args):
    with logf.open("a") as fh:
        fh.write(json.dumps({"method": "tools/call", "params": {
            "name": name, "arguments": args}}) + "\n")


def test_execute_half_done_recovery(tmp_path):
    """create fails but the item exists AND carries our fingerprint →
    recovered as CREATED (same fact, earlier run), no duplicate."""
    from asr.adapters.ousheng.mcp_client import OuShengMCPClient
    data = json.loads(make_assessment(tmp_path).read_text())
    logf = tmp_path / "mcp.log"
    # pre-seed: MD-900 created in a previous half-failed run, pointer attached
    _seed(logf, "create_work_item", {"id": "MD-900"})
    _seed(logf, "add_evidence", {"work_id": "MD-900",
                                 "locator": "modou-assessment://ASM-OLD#sha256:aaa"})

    class Flaky(OuShengMCPClient):
        def call_tool(self, name, args):
            if name == "create_work_item" and args.get("id") == "MD-900":
                raise RuntimeError("connection lost after write")
            return super().call_tool(name, args)

    plan = plan_writeback(data, WritebackPolicy(), set(), set())
    led = CorrectionsLedger(tmp_path / "c.jsonl")
    with Flaky(str(tmp_path), cmd=[sys.executable, FAKE, str(logf)]) as c:
        results = execute_writeback(plan, OuShengCorrectionSink(c), led, "b",
                                    WritebackPolicy(), dry_run=False)
    assert results[0].state == "CREATED" and results[0].new_id == "MD-900"
    assert led.entries()[0]["state"] == "OPEN"
    calls = [json.loads(l) for l in logf.read_text().splitlines()]
    assert any(c.get("params", {}).get("name") == "add_evidence"
               and c["params"]["arguments"]["work_id"] == "MD-900" for c in calls)


def test_execute_id_collision_is_not_adopted(tmp_path):
    """An existing MD-900 that carries a DIFFERENT correction's fingerprint is
    an id collision (e.g. ledger lost, numbering restarted) — never adopted,
    never re-pointed; recorded PENDING and left for a human."""
    from asr.adapters.ousheng.mcp_client import OuShengMCPClient
    data = json.loads(make_assessment(tmp_path).read_text())
    logf = tmp_path / "mcp.log"
    _seed(logf, "create_work_item", {"id": "MD-900"})
    _seed(logf, "add_evidence", {"work_id": "MD-900",
                                 "locator": "modou-assessment://ASM-OLD#sha256:other"})

    class Flaky(OuShengMCPClient):
        def call_tool(self, name, args):
            if name == "create_work_item" and args.get("id") == "MD-900":
                raise RuntimeError("ErrExists")
            return super().call_tool(name, args)

    plan = plan_writeback(data, WritebackPolicy(), set(), set())
    assert [c.fingerprint for c in plan] == ["sha256:aaa", "sha256:ccc"]
    led = CorrectionsLedger(tmp_path / "c.jsonl")
    with Flaky(str(tmp_path), cmd=[sys.executable, FAKE, str(logf)]) as c:
        results = execute_writeback(plan, OuShengCorrectionSink(c), led, "b",
                                    WritebackPolicy(), dry_run=False)
    assert results[0].state == "FAILED" and results[0].new_id is None
    pending = [e for e in led.entries() if e["state"] == "PENDING"]
    assert len(pending) == 1 and "id collision" in pending[0]["error"]
    # nothing was re-pointed onto the colliding item
    calls = [json.loads(l) for l in logf.read_text().splitlines()]
    adds = [c["params"]["arguments"]["work_id"] for c in calls
            if c.get("params", {}).get("name") == "add_evidence"]
    assert adds.count("MD-900") == 1      # only the pre-seeded pointer
    assert "MD-901" in adds               # the legit correction was created


def test_corrections_from_snapshot_and_reconcile(tmp_path):
    """Board is the authority: open/closed/superseded derive from items with
    detected_by=modou + pointer evidence; the ledger is folded in."""
    from asr.adapters.ousheng.snapshot import load_snapshot
    from tests.board_fixture import _git, build_board

    board = build_board(tmp_path / "b")
    def corr(iid, fp, status, subject="T-101", code="EVIDENCE_GAP"):
        return (f"schema_version: 2\nid: {iid}\ntype: bug\ntitle: \"[MODOU] {subject} "
                f"{code}: x\"\nsystem: data\nstatus: {status}\nrevision: 1\n"
                f"detected_by: modou\nassignee: data\nevidence:\n  - type: document\n"
                f"    source: modou\n    locator: {pointer_locator('ASM-1', fp)}\n"
                f"    result: passed\n")
    (board / ".ousheng/work/MD-900.yaml").write_text(corr("MD-900", "sha256:aaa", "backlog"))
    (board / ".ousheng/work/MD-901.yaml").write_text(corr("MD-901", "sha256:bbb", "done"))
    # same subject+code, newer open item supersedes MD-900
    (board / ".ousheng/work/MD-905.yaml").write_text(corr("MD-905", "sha256:ccc", "doing"))
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "modou corrections")
    snap = load_snapshot(board)
    corr_state = corrections_from_snapshot(snap)
    assert corr_state["sha256:aaa"]["state"] == "SUPERSEDED"
    assert corr_state["sha256:bbb"]["state"] == "CLOSED"
    assert corr_state["sha256:ccc"]["state"] == "OPEN"

    led = CorrectionsLedger(tmp_path / "c.jsonl")
    transitions = led.reconcile(corr_state, board="synth-board")
    assert len(transitions) == 3
    assert led.open_fingerprints() == {"sha256:ccc"}
    assert led.reconcile(corr_state, board="synth-board") == []   # idempotent


def test_cli_writeback_dedups_against_board_not_only_ledger(tmp_path):
    """A lost ledger must not cause duplicates: the board's own correction
    items block re-creation of the same fingerprint."""
    from asr.adapters.ousheng.snapshot import load_snapshot
    from tests.board_fixture import _git, build_board

    board = build_board(tmp_path / "b")
    (board / ".ousheng/work/MD-900.yaml").write_text(
        "schema_version: 2\nid: MD-900\ntype: bug\ntitle: \"[MODOU] T-101 EVIDENCE_GAP: x\"\n"
        "system: data\nstatus: backlog\nrevision: 1\ndetected_by: modou\nassignee: data\n"
        f"evidence:\n  - type: document\n    source: modou\n"
        f"    locator: {pointer_locator('ASM-OLD', 'sha256:aaa')}\n    result: passed\n")
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "existing correction")
    assert load_snapshot(board).work_items["MD-900"].detected_by == "modou"

    asm = make_assessment(tmp_path)      # first finding fingerprint = sha256:aaa
    runner = CliRunner()
    r = runner.invoke(cli, ["board-writeback", "--assessment", str(asm),
                            "--board", str(board),
                            "--corrections-ledger", str(tmp_path / "fresh.jsonl")],
                      catch_exceptions=False)
    assert r.exit_code == 0
    assert "Reconciled 1 correction(s)" in r.output
    assert "sha256:aaa" not in r.output and "plan=1" in r.output   # only ccc remains
    led = CorrectionsLedger(tmp_path / "fresh.jsonl")
    assert led.open_fingerprints() == {"sha256:aaa"}


def test_assessment_show_resolves_pointer(tmp_path):
    """T10: the board carries pointers only; the detail is dereferenced from
    MoDou's archive by fingerprint."""
    asm = make_assessment(tmp_path)
    r = CliRunner().invoke(cli, ["assessment-show", "--assessment", str(asm),
                                 "--fingerprint", "sha256:aaa"],
                           catch_exceptions=False)
    assert r.exit_code == 0
    assert "[EVIDENCE_GAP][high]" in r.output
    assert "expected: e" in r.output and "recommend: r" in r.output
    assert "pointer: modou-assessment://ASM-TEST#sha256:aaa" in r.output
    r2 = CliRunner().invoke(cli, ["assessment-show", "--assessment", str(asm),
                                  "--fingerprint", "sha256:nope"],
                            catch_exceptions=False)
    assert r2.exit_code == 2 and "No matching finding" in r2.output


# ── CLI ─────────────────────────────────────────────────────────────────────
def test_cli_writeback_dry_run(tmp_path):
    from tests.board_fixture import build_board
    board = build_board(tmp_path / "b")
    asm = make_assessment(tmp_path)
    runner = CliRunner()
    r = runner.invoke(cli, ["board-writeback", "--assessment", str(asm),
                            "--board", str(board),
                            "--corrections-ledger", str(tmp_path / "c.jsonl")],
                      catch_exceptions=False)
    assert r.exit_code == 0
    assert "DRY-RUN" in r.output and "plan=2" in r.output
    assert "Dry-run only" in r.output
    assert not (tmp_path / "c.jsonl").exists()


def test_cli_writeback_execute_via_fake_mcp(tmp_path, monkeypatch):
    from tests.board_fixture import build_board
    board = build_board(tmp_path / "b")
    asm = make_assessment(tmp_path)
    monkeypatch.setenv("MODOU_MCP_CMD", f"{sys.executable} {FAKE} {tmp_path / 'mcp.log'}")
    runner = CliRunner()
    r = runner.invoke(cli, ["board-writeback", "--assessment", str(asm),
                            "--board", str(board), "--execute",
                            "--quality-ledger", calibrated_ledger(tmp_path),
                            "--corrections-ledger", str(tmp_path / "c.jsonl")],
                      catch_exceptions=False)
    assert r.exit_code == 0
    assert "✓" in r.output and "backlog" in r.output
    calls = [json.loads(l) for l in (tmp_path / "mcp.log").read_text().splitlines()]
    tool_calls = [c for c in calls if c["method"] == "tools/call"]
    creates = [c for c in tool_calls if c["params"]["name"] == "create_work_item"]
    evidences = [c for c in tool_calls if c["params"]["name"] == "add_evidence"]
    assert len(creates) == 2  # budget respected; low finding excluded
    args = creates[0]["params"]["arguments"]
    assert args["id"] == "MD-900" and args["type"] == "bug"
    assert args["detected_by"] == "modou" and args["actor"] == "modou"
    assert "description" not in args  # T10: pointers only, no free-text surface
    # pointer evidence attached to each created item
    assert len(evidences) == 2
    ev = evidences[0]["params"]["arguments"]
    assert ev["type"] == "document" and ev["work_id"] == "MD-900"
    assert ev["locator"].startswith("modou-assessment://ASM-TEST#")
    assert ev["expect"] == 1


def test_cli_writeback_rejects_report_json_with_clear_error(tmp_path):
    """Regression (sim-lab S8): feeding a board-assess *report* JSON used to
    crash with KeyError('assessment_id'); it must fail loudly & readably."""
    from asr.cli.main import cli
    from tests.board_fixture import build_board

    board = build_board(tmp_path / "b")
    report = tmp_path / "report.json"
    report.write_text(json.dumps({"assessments": [], "board": "x", "exit_code": 1}))
    runner = CliRunner()
    r = runner.invoke(cli, ["board-writeback", "--assessment", str(report),
                            "--board", str(board)], catch_exceptions=False)
    assert r.exit_code == 2
    assert "single assessment JSON" in r.output
    assert "assessments" in r.output  # names the wrong shape it received


def test_cli_writeback_reports_decision_layer_routing(tmp_path):
    """The skipped baseline-quality findings are surfaced, not silently dropped."""
    from tests.board_fixture import build_board

    board = build_board(tmp_path / "b")
    findings = [
        {"code": "BASELINE_DEFICIENT", "severity": "high", "confidence": 0.9,
         "subject": {"work_item": "T-101"}, "expected": "e", "actual": "a",
         "recommendation": "r", "evidence_refs": ["baseline/x/design.md"],
         "fingerprint": "sha256:dec1"},
        {"code": "EVIDENCE_GAP", "severity": "high", "confidence": 0.9,
         "subject": {"work_item": "T-101"}, "expected": "e", "actual": "a",
         "recommendation": "r", "evidence_refs": ["tasks/T-101"],
         "fingerprint": "sha256:exec1"},
    ]
    asm = make_assessment(tmp_path, findings=findings)
    runner = CliRunner()
    r = runner.invoke(cli, ["board-writeback", "--assessment", str(asm),
                            "--board", str(board),
                            "--corrections-ledger", str(tmp_path / "c.jsonl")],
                      catch_exceptions=False)
    assert r.exit_code == 0
    assert "plan=1" in r.output
    assert "baseline-quality finding(s) (BASELINE_DEFICIENT)" in r.output
    assert "MOSS feedback channel" in r.output


def test_cli_writeback_execute_refuses_dirty_clone(tmp_path, monkeypatch):
    """OuSheng's write gate commits all of .ousheng/ in one shot — dirt that
    the gate would sweep (tracked edits anywhere, untracked files under
    .ousheng/) must be refused BEFORE any MCP call."""
    from tests.board_fixture import build_board

    # untracked scratch outside .ousheng/ (e.g. .DS_Store on macOS clones):
    # irrelevant to the write gate — must NOT block
    board = build_board(tmp_path / "b1")
    (board / "uncommitted.txt").write_text("x")
    asm = make_assessment(tmp_path)
    monkeypatch.setenv("MODOU_MCP_CMD",
                       f"{sys.executable} {FAKE} {tmp_path / 'mcp1.log'}")
    runner = CliRunner()
    r = runner.invoke(cli, ["board-writeback", "--assessment", str(asm),
                            "--board", str(board), "--execute",
                            "--quality-ledger", calibrated_ledger(tmp_path),
                            "--corrections-ledger", str(tmp_path / "c1.jsonl")],
                      catch_exceptions=False)
    assert r.exit_code == 0            # untracked outside .ousheng/ is fine

    # untracked under .ousheng/ — would be swept into the correction commit
    board = build_board(tmp_path / "b2")
    (board / ".ousheng/scratch.yaml").write_text("x")
    asm = make_assessment(tmp_path)
    monkeypatch.setenv("MODOU_MCP_CMD",
                       f"{sys.executable} {FAKE} {tmp_path / 'mcp2.log'}")
    r = runner.invoke(cli, ["board-writeback", "--assessment", str(asm),
                            "--board", str(board), "--execute",
                            "--quality-ledger", calibrated_ledger(tmp_path),
                            "--corrections-ledger", str(tmp_path / "c2.jsonl")],
                      catch_exceptions=False)
    assert r.exit_code == 2
    assert ".ousheng" in r.output and "swept" in r.output
    assert not (tmp_path / "mcp2.log").exists()   # refused before MCP

    # tracked modification — rides the single commit gate
    board = build_board(tmp_path / "b3")
    item = board / ".ousheng/work/T-101.yaml"
    item.write_text(item.read_text() + "\n")   # content change, uncommitted
    asm = make_assessment(tmp_path)
    monkeypatch.setenv("MODOU_MCP_CMD",
                       f"{sys.executable} {FAKE} {tmp_path / 'mcp3.log'}")
    r = runner.invoke(cli, ["board-writeback", "--assessment", str(asm),
                            "--board", str(board), "--execute",
                            "--quality-ledger", calibrated_ledger(tmp_path),
                            "--corrections-ledger", str(tmp_path / "c3.jsonl")],
                      catch_exceptions=False)
    assert r.exit_code == 2
    assert "tracked files" in r.output
    assert not (tmp_path / "mcp3.log").exists()


def test_cli_writeback_execute_refuses_detached_head(tmp_path, monkeypatch):
    """MCP commits would land on a detached HEAD — stranded off any branch."""
    from tests.board_fixture import _git, build_board

    board = build_board(tmp_path / "b")
    _git(board, "checkout", "-q", "--detach")
    asm = make_assessment(tmp_path)
    monkeypatch.setenv("MODOU_MCP_CMD",
                       f"{sys.executable} {FAKE} {tmp_path / 'mcp.log'}")
    runner = CliRunner()
    r = runner.invoke(cli, ["board-writeback", "--assessment", str(asm),
                            "--board", str(board), "--execute",
                            "--quality-ledger", calibrated_ledger(tmp_path),
                            "--corrections-ledger", str(tmp_path / "c.jsonl")],
                      catch_exceptions=False)
    assert r.exit_code == 2
    assert "detached HEAD" in r.output
    assert not (tmp_path / "mcp.log").exists()


def test_cli_writeback_push_refuses_unsynced_clone(tmp_path, monkeypatch):
    """--push would publish EVERY local commit under MoDou's action — a clone
    already ahead of origin (someone's unpushed work) must be refused before
    anything is created."""
    import subprocess

    from tests.board_fixture import build_board

    board = build_board(tmp_path / "b")
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", "-q", str(bare)], check=True)
    branch = subprocess.run(["git", "-C", str(board), "rev-parse",
                             "--abbrev-ref", "HEAD"],
                            capture_output=True, text=True, check=True).stdout.strip()
    _git_remote_add(board, bare, branch)
    # a local-only commit that is NOT MoDou's (e.g. a PM draft)
    (board / ".ousheng/work/N-998.yaml").write_text(
        "schema_version: 2\nid: N-998\ntype: notice\ntitle: draft\n"
        "system: data\nstatus: done\nrevision: 1\n")
    from tests.board_fixture import _git
    _git(board, "add", "-A")
    _git(board, "commit", "-q", "-m", "someone's draft")
    asm = make_assessment(tmp_path)
    monkeypatch.setenv("MODOU_MCP_CMD",
                       f"{sys.executable} {FAKE} {tmp_path / 'mcp.log'}")
    runner = CliRunner()
    r = runner.invoke(cli, ["board-writeback", "--assessment", str(asm),
                            "--board", str(board), "--execute", "--push",
                            "--quality-ledger", calibrated_ledger(tmp_path),
                            "--corrections-ledger", str(tmp_path / "c.jsonl")],
                      catch_exceptions=False)
    assert r.exit_code == 2
    assert "local-only commits" in r.output
    assert not (tmp_path / "mcp.log").exists()   # refused before MCP


def test_cli_writeback_execute_push_roundtrip(tmp_path, monkeypatch):
    """--execute --push: corrections created via MCP, then published to the
    board remote (pull --rebase → push, never force)."""
    import subprocess

    from tests.board_fixture import build_board

    board = build_board(tmp_path / "b")
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", "-q", str(bare)], check=True)
    branch = subprocess.run(["git", "-C", str(board), "rev-parse",
                             "--abbrev-ref", "HEAD"],
                            capture_output=True, text=True, check=True).stdout.strip()
    _git_remote_add(board, bare, branch)
    asm = make_assessment(tmp_path)
    monkeypatch.setenv("MODOU_MCP_CMD",
                       f"{sys.executable} {FAKE} {tmp_path / 'mcp.log'}")
    runner = CliRunner()
    r = runner.invoke(cli, ["board-writeback", "--assessment", str(asm),
                            "--board", str(board), "--execute", "--push",
                            "--quality-ledger", calibrated_ledger(tmp_path),
                            "--corrections-ledger", str(tmp_path / "c.jsonl")],
                      catch_exceptions=False)
    assert r.exit_code == 0
    assert "Pushed corrections to origin" in r.output
    local = subprocess.run(["git", "-C", str(board), "rev-parse", "HEAD"],
                           capture_output=True, text=True, check=True).stdout.strip()
    remote = subprocess.run(["git", "-C", str(bare), "rev-parse", branch],
                            capture_output=True, text=True, check=True).stdout.strip()
    assert local == remote


def _git_remote_add(board, bare, branch):
    from tests.board_fixture import _git
    _git(board, "remote", "add", "origin", str(bare))
    _git(board, "push", "-q", "origin", f"HEAD:{branch}")


def test_cli_writeback_execute_blocked_without_calibration(tmp_path, monkeypatch):
    """Design baseline §6.3: calibration is the writeback's ONLY precondition —
    'unmeasurable → no writeback, no exception'. The gate is enforced, not
    merely documented: no PM marks on the current fingerprint scheme means
    --execute refuses before touching the board (and --push inherits it)."""
    from tests.board_fixture import build_board

    board = build_board(tmp_path / "b")
    asm = make_assessment(tmp_path)
    monkeypatch.setenv("MODOU_MCP_CMD",
                      f"{sys.executable} {FAKE} {tmp_path / 'mcp.log'}")
    runner = CliRunner()
    empty_ledger = str(tmp_path / "quality.jsonl")        # does not exist → n=0
    r = runner.invoke(cli, ["board-writeback", "--assessment", str(asm),
                            "--board", str(board), "--execute", "--push",
                            "--quality-ledger", empty_ledger,
                            "--corrections-ledger", str(tmp_path / "c.jsonl")],
                      catch_exceptions=False)
    assert r.exit_code == 2
    assert "calibration gate not met" in r.output and "n=0" in r.output
    assert not (tmp_path / "mcp.log").exists()           # never reached MCP

    # legacy-scheme marks do not count either (scheme generation, A1)
    (tmp_path / "quality.jsonl").write_text(json.dumps(
        {"fingerprint": "x", "verdict": "tp", "fingerprint_scheme": "board-sha-v0"}) + "\n")
    r2 = runner.invoke(cli, ["board-writeback", "--assessment", str(asm),
                             "--board", str(board), "--execute",
                             "--quality-ledger", empty_ledger,
                             "--corrections-ledger", str(tmp_path / "c.jsonl")],
                       catch_exceptions=False)
    assert r2.exit_code == 2 and "calibration gate not met" in r2.output


def test_duplicate_fingerprints_open_twin_wins_and_numeric_ordering(tmp_path):
    """Review R2/R8: twins of one fingerprint (earlier duplicates) — any OPEN
    twin ⇒ OPEN (a closed twin must not hide an open one, or the next run
    mints another duplicate); newest = numeric id suffix (MD-1000 > MD-999)."""
    from asr.assurance.board_model import BoardSnapshot, EvidenceEntry, WorkItem

    def item(iid, fp, status, subject="T-101", code="EVIDENCE_GAP"):
        return WorkItem(
            id=iid, path=f"work/{iid}.yaml", status=status, detected_by="modou",
            title=f"[MODOU] {subject} {code}: x",
            evidence=[EvidenceEntry(type="document",
                                    locator=pointer_locator("ASM-1", fp))])
    snap = BoardSnapshot(board_dir=tmp_path, rev="r", work_items={
        "MD-900": item("MD-900", "sha256:aaa", "done"),      # PM closed the old one
        "MD-905": item("MD-905", "sha256:aaa", "doing"),     # twin still open
        "MD-999": item("MD-999", "sha256:bbb", "backlog", subject="T-102"),
        "MD-1000": item("MD-1000", "sha256:ccc", "backlog", subject="T-102"),
    })
    st = corrections_from_snapshot(snap)
    assert st["sha256:aaa"]["state"] == "OPEN" and st["sha256:aaa"]["twins"] == 2
    assert st["sha256:aaa"]["id"] == "MD-905"
    # MD-1000 is the newest open ⇒ MD-999 superseded (string sort would err)
    assert st["sha256:ccc"]["state"] == "OPEN"
    assert st["sha256:bbb"]["state"] == "SUPERSEDED"
