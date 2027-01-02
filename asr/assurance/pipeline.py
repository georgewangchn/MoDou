"""Board assessment pipeline — mode C orchestration (shadow, read-only).

Snapshot → grade → dossiers (design two-level + sampled items) → LLM
assessor (or --no-llm plumbing mode) → gates → compose → archive.
Nothing here ever writes to the board; the only output is MODOU-owned
assessment files (default-shadow discipline).
"""
from __future__ import annotations

import hashlib
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from asr.adapters.base import get_adapter

if TYPE_CHECKING:
    from asr.assurance.binding import DecisionBinding

from asr.assurance.assessor import AssessorResult, assess_dossier
from asr.assurance.board_model import (
    BoardSnapshot,  # noqa: F401 — re-exported for typing callers
    content_digest,
    design_digest,
    item_declaration_digest,
    item_evidence_digest,
)
from asr.assurance.compose import (
    Assessment,
    AssessorVerdict,
    GateConfig,
    apply_gates,
    compose_assessment,
    make_fingerprint,
)
from asr.assurance.dossier import (
    PROTOCOL_VERSION,
    Dossier,
    build_design_dossier,
    build_item_dossier,
)
from asr.assurance.grading import grade_board
from asr.assurance.store import AssessmentStore

EXIT_PASS, EXIT_DEVIATION, EXIT_BLOCKED = 0, 1, 2


@dataclass
class BoardAssessReport:
    board: str = ""
    as_of_commit: str = ""
    analyzer_mode: str = "llm"
    tier_coverage: dict = field(default_factory=dict)
    sample_rate: float = 0.0
    assessments: list[Assessment] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    evidence_resolution: dict = field(default_factory=dict)  # resolved/total/via_repo

    def exit_code(self) -> int:
        if any(a.status == "BLOCKED" for a in self.assessments) or self.errors:
            return EXIT_BLOCKED
        if any(a.status in ("DEVIATION", "INCONCLUSIVE") for a in self.assessments):
            return EXIT_DEVIATION
        return EXIT_PASS

    def to_dict(self) -> dict:
        return {
            "board": self.board,
            "as_of_commit": self.as_of_commit,
            "analyzer_mode": self.analyzer_mode,
            "sample_rate": self.sample_rate,
            "tier_coverage": self.tier_coverage,
            "evidence_resolution": self.evidence_resolution,
            "errors": self.errors,
            "assessments": [a.to_dict() for a in self.assessments],
            "exit_code": self.exit_code(),
        }


def _content_versions(snap, kind: str, subject_id: str,
                      rev: str) -> tuple[str, str]:
    """Content-addressed (baseline, evidence) versions for one subject.

    design: baseline = design content digest; evidence = aggregate of the
    bearing items' declaration+evidence digests (the coverage basis moved).
    item: baseline = the item's declaration digest; evidence = its evidence
    digest. Unknown subjects fall back to the pinned board rev — explicit,
    never silent (see _stamp_fingerprints recording the fallback in scope).
    """
    if kind == "design" and subject_id in snap.designs:
        d = snap.designs[subject_id]
        parts = sorted(
            item_declaration_digest(snap.work_items[i]) + ":"
            + item_evidence_digest(snap.work_items[i])
            for i in d.related_items if i in snap.work_items)
        return design_digest(d), content_digest(parts)
    item = snap.work_items.get(subject_id)
    if item is not None:
        return item_declaration_digest(item), item_evidence_digest(item)
    return rev, rev


def _stamp_fingerprints(assessments: list[Assessment], snap, rev: str) -> None:
    """Fingerprint = H(subject, code, baseline version, evidence version).

    Versions are content digests of the subject's own declaration/evidence
    (design baseline §6.2(4)), NOT the board commit — an unrelated commit
    elsewhere on the board must not rotate fingerprints (idempotency gate).
    Audit chain: known subjects get their item revision stamped into the
    finding; unknown subjects degrade to rev-pinned fingerprints and are
    recorded in the assessment scope instead of silently doing so.
    """
    for a in assessments:
        fallbacks: set[str] = set()
        for f in a.findings:
            subject_id = str(f.subject.get("work_item") or a.subject or "")
            item = snap.work_items.get(subject_id)
            if item is not None:
                f.subject.setdefault("revision", item.revision)
            baseline_v, evidence_v = _content_versions(snap, a.kind, subject_id, rev)
            if (baseline_v, evidence_v) == (rev, rev) and item is None \
                    and not (a.kind == "design" and subject_id in snap.designs):
                fallbacks.add(subject_id or "<none>")
            f.fingerprint = make_fingerprint(subject_id, f.code, baseline_v, evidence_v)
        if fallbacks:
            a.scope["fingerprint_fallback_subjects"] = sorted(fallbacks)


_DELEGATING_DESIGN_STATUSES = ("agreed", "decided", "superseded")


def _recorded_design_owners(snap, subject: str) -> set[str]:
    """决策的登记受托人：subject 本身是 design 时的 owner，以及把 subject 列入
    related_items 的 design 的 owner。问责检查以此为记录链（binding_signals ④）。
    只算过了拍板门的 design（agreed / decided / superseded——superseded 曾经过门）；
    draft / withdrawn 没过 human 门，其作者只是提案人，不是受托人（万板模拟 §18 暴露）。"""
    owners: set[str] = set()
    for topic, d in snap.designs.items():
        if d.status not in _DELEGATING_DESIGN_STATUSES or not d.owner:
            continue
        if topic == subject or subject in d.related_items:
            owners.add(d.owner)
    return owners


async def run_board_assessment(
    board_dir: Path | str,
    rev: str = "HEAD",
    designs: list[str] | None = None,
    items: list[str] | None = None,
    sample_rate: float = 0.0,
    rules_file: Path | str | None = None,
    rules_ref: str | None = None,
    no_llm: bool = False,
    workdir: Path | str | None = None,
    gate_cfg: GateConfig | None = None,
    reassess_of: str | None = None,
    store: AssessmentStore | None = None,
    org: str = "ousheng",
    decision_ref: str | None = None,
    feedback_dir: Path | str | None = None,
    ledger_path: Path | str | None = None,
    repo_map: Path | str | None = None,
    bindings_file: Path | str | None = None,
    decision_export: Path | str | None = None,
    decision_runtime: str = "moss",
) -> BoardAssessReport:
    board_dir = Path(board_dir)
    adapter = get_adapter(org)
    rev = adapter.resolve_rev(board_dir, rev)  # pin symbolic HEAD to its sha
    snap = adapter.load_snapshot(
        board_dir, rev,
        repo_map_override=Path(repo_map) if repo_map else None)
    gate_cfg = gate_cfg or GateConfig()

    graded = grade_board(snap, sample_rate=sample_rate)
    rules_text = Path(rules_file).read_text() if rules_file else None

    report = BoardAssessReport(
        board=str(snap.project.get("id") or board_dir.name),
        as_of_commit=rev,
        analyzer_mode="none (plumbing)" if no_llm else "llm",
        tier_coverage=graded.counts(),
        sample_rate=sample_rate,
    )

    # Job list: explicit designs (default: all decided) + explicit items + T1 sample
    design_topics = [t for t in snap.decided_designs
                     if not designs or t in designs]
    missing = [t for t in (designs or []) if t not in snap.designs]
    if missing:
        raise ValueError(f"unknown design topic(s): {missing}")

    jobs: list[tuple[str, Dossier]] = [
        ("design", build_design_dossier(snap, snap.designs[t],
                                        rules_text=rules_text, rules_ref=rules_ref))
        for t in design_topics
    ]
    for iid in items or []:
        if iid not in snap.work_items:
            raise ValueError(f"unknown work item: {iid}")
        jobs.append(("item", build_item_dossier(snap, snap.work_items[iid],
                                                rules_text=rules_text, rules_ref=rules_ref)))
    for iid in sorted(graded.sample_pick):
        jobs.append(("item", build_item_dossier(snap, snap.work_items[iid],
                                                rules_text=rules_text, rules_ref=rules_ref)))

    if not jobs:
        report.errors.append("nothing to assess (no decided designs, items or sample)")
        return report

    # A global --decision-ref is a category error across multiple subjects:
    # it would stamp N different designs/items with one decision anchor.
    # Per-subject binding goes through the registry (--bindings).
    if decision_ref and len(jobs) > 1:
        raise ValueError(
            f"--decision-ref applies to exactly one subject, this run has "
            f"{len(jobs)}; use --bindings for per-subject decision registry")

    # Decision bindings (registry claim, resolved against the export when
    # one is provided; failures are loud, never silent).
    bindings: dict[str, DecisionBinding] = {}
    if bindings_file:
        from asr.assurance.binding import (
            BindingError,
            load_bindings,
            render_decision_page,
            resolve_binding,
        )
        decisions = {}
        if decision_export:
            from asr.adapters.base import AdapterError, get_decision_adapter
            try:
                decisions = get_decision_adapter(decision_runtime).load_decisions(
                    Path(decision_export))
            except AdapterError as e:      # neutral: no runtime vocabulary here
                raise ValueError(f"decision export: {e}") from e
        try:
            registry = load_bindings(bindings_file)
        except BindingError as e:
            raise ValueError(str(e)) from e
        for _, dossier in jobs:
            entry = registry.get(dossier.subject)
            if not entry:
                continue
            b = resolve_binding(entry, dossier.subject,
                                Path(bindings_file), decisions)
            bindings[dossier.subject] = b
            from asr.assurance.binding import binding_signals
            subject_item = snap.work_items.get(dossier.subject)
            dossier.pages[f"decision/{dossier.subject}"] = render_decision_page(
                b, binding_signals(
                    b, item=subject_item,
                    design_status=(snap.designs[dossier.subject].status
                                   if dossier.subject in snap.designs else ""),
                    design_owners=_recorded_design_owners(snap, dossier.subject),
                ))

    # Staging dirs we created ourselves are transient scratch; clean them up
    # on every exit path (a caller-provided --workdir is kept for inspection).
    staging = Path(workdir) if workdir else Path(tempfile.mkdtemp(prefix="modou-assess-"))
    staging.mkdir(parents=True, exist_ok=True)
    try:
        for kind, dossier in jobs:
            baseline_refs = ([{"type": "design", "source": dossier.meta.get("design", ""),
                               "git_rev": rev}] if kind == "design"
                             else [{"type": "item", "source": dossier.subject, "git_rev": rev}])
            bound = bindings.get(dossier.subject)
            if bound is not None:
                # decision layer outranks execution-side baselines (D3);
                # the decision page is in the dossier for the assessor to cite
                baseline_refs.insert(0, {
                    "type": "decision", "layer": "decision",
                    "source": f"{bound.decision_id}@{bound.version}",
                    "provenance": bound.registry_path})
            scope = {"board": report.board, "as_of_commit": rev,
                     "dossier_pages": sorted(dossier.pages),
                     "tier": "T0" if kind == "design" else "T1-sample",
                     "evidence_resolution": dossier.meta.get("evidence_resolution")}
            if bound is not None:
                scope["decision_binding"] = bound.to_scope()

            if no_llm:
                verdict = AssessorVerdict(insufficient_evidence=True)
                result = AssessorResult(verdict, raw_text="", parse_ok=True,
                                        parse_notes=["no-llm plumbing mode: INCONCLUSIVE by construction"])
            else:
                try:
                    result = await assess_dossier(dossier, staging)
                    verdict = result.verdict
                except Exception as e:
                    a = Assessment(assessment_id="", kind=kind, subject=dossier.subject,
                                   scope=scope, baseline_refs=baseline_refs,
                                   reassessment_of=reassess_of)
                    a.assessment_id = _blocked_id()
                    a.status = "BLOCKED"
                    a.assurance = {k: "UNASSESSED" for k in
                                   ("governance", "execution", "deliverable", "outcome")}
                    a.dropped_findings = [{"code": "N/A", "reason": f"assessor error: {e}"}]
                    report.assessments.append(a)
                    continue

            gates = apply_gates(verdict.findings, set(dossier.pages), gate_cfg)
            a = compose_assessment(verdict, kind, dossier.subject, scope,
                                   baseline_refs, gates, reassessment_of=reassess_of)
            if result.parse_notes:
                a.scope["parse_notes"] = result.parse_notes
            # Audit trail (design baseline §6.4): what the assessor was shown
            # (dossier sidecar + hash), what was asked (prompt hash), what it
            # answered (raw output). The model identity is not observable
            # through the opencode backend — recorded as null, never guessed.
            rendered = dossier.render()
            a.scope["audit"] = {
                "protocol_version": PROTOCOL_VERSION,
                "mode": "plumbing" if no_llm else "llm",
                "prompt_sha256": result.prompt_sha256 or None,
                "tokens": result.tokens,
                "model": None,
                "assessor_raw": result.raw_text,
                "parse_ok": result.parse_ok,
                "dossier_sha256": "sha256:" + hashlib.sha256(
                    rendered.encode()).hexdigest(),
                "dossier_sidecar": (f"{a.assessment_id}.dossier.md"
                                    if store else None),
            }
            if store:
                store.save_dossier(a.assessment_id, rendered)
            report.assessments.append(a)
    finally:
        if workdir is None:
            shutil.rmtree(staging, ignore_errors=True)

    _stamp_fingerprints(report.assessments, snap, rev)
    if reassess_of:
        _label_reassessment(report.assessments, reassess_of, store)
    er = report.evidence_resolution
    for a in report.assessments:
        res = (a.scope or {}).get("evidence_resolution") or {}
        er["resolved"] = er.get("resolved", 0) + res.get("resolved", 0)
        er["total"] = er.get("total", 0) + res.get("total", 0)
        er["via_repo"] = er.get("via_repo", 0) + res.get("via_repo", 0)
    if store:
        for a in report.assessments:
            store.save(a)
    if feedback_dir:
        # Decision-feedback channel (MoDou → MOSS, pull-based): one
        # modou/feedback@1.1 envelope per assessment, decision-layer findings
        # only — execution findings keep their MCP-writeback destination.
        from asr.assurance.decision_feedback import build_feedback, write_feedback
        for a in report.assessments:
            bound = bindings.get(a.subject)
            item = snap.work_items.get(a.subject)
            env = build_feedback(
                assessment_id=a.assessment_id, subject=a.subject,
                status=a.status, findings=a.findings,
                kind=a.kind, decision_ref=decision_ref,
                reassessment_of=a.reassessment_of,
                ledger_path=ledger_path,
                execution_completed=("yes" if item is not None and item.status == "done"
                                     else "no" if item is not None else None),
                decision_outcome=a.assurance.get("outcome"),
                decision_binding=(bound.to_envelope() if bound is not None else None),
                scope_limits={"tier": a.scope.get("tier"),
                              "sample_rate": report.sample_rate or None,
                              "evidence_resolution": a.scope.get("evidence_resolution")})
            write_feedback(env, feedback_dir)
    return report


def _label_reassessment(assessments: list[Assessment], reassess_of: str,
                        store: AssessmentStore | None) -> None:
    """T14/T15: compare against the prior assessment BY FINGERPRINT.

    A prior finding whose fingerprint is gone = RESOLVED; still present =
    STILL_DEVIATED; never seen before = new. Labels are facts about the
    fingerprint diff, not a status — the status stays whatever compose
    derived. Only the subject matching the prior assessment is labelled;
    an unavailable prior is stated, never assumed clean.
    """
    prior = store.load(reassess_of) if store else None
    for a in assessments:
        if prior is None:
            a.scope["reassessment"] = {
                "of": reassess_of, "status": "PRIOR_UNAVAILABLE"}
            continue
        if a.subject != prior.get("subject"):
            continue
        prev = {f.get("fingerprint") for f in prior.get("findings", [])
                if f.get("fingerprint")}
        cur = {f.fingerprint for f in a.findings if f.fingerprint}
        resolved, still = sorted(prev - cur), sorted(prev & cur)
        a.scope["reassessment"] = {
            "of": reassess_of,
            "prior_status": prior.get("status"),
            "prior_as_of_commit": (prior.get("scope") or {}).get("as_of_commit"),
            "resolved": resolved,
            "still_deviated": still,
            "new": sorted(cur - prev),
            # verdict only when the prior actually had findings to resolve
            "verdict": ("STILL_DEVIATED" if still
                        else "RESOLVED" if prev else None),
        }


def _blocked_id() -> str:
    from asr.assurance.compose import new_assessment_id
    return new_assessment_id()
