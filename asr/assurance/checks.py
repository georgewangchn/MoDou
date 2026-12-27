"""Deterministic history checks — frozen-threshold facts, never auto-findings.

Discipline (design baseline §6.1 绳牛切分): MoDou supplies *facts*; the LLM
assessor owns every semantic verdict. These checks render objective activity
facts as dossier ``signals/`` pages with candidate deviation codes — the
assessor must still cite them and judge; nothing here enters an Assessment
by itself. Thresholds are FROZEN (changing one is a documented decision, see
Thresholds in calibration.py for the precedent) and deliberately conservative:
each signal class has a negative sample in calibration suite v2 (legitimate
fast completions, test-seat handoffs) so the LLM layer can be calibrated
against false positives before any of this hardens into judgment.
"""
from __future__ import annotations

from dataclasses import dataclass

from asr.assurance.board_model import DesignRecord, WorkItem
from asr.assurance.history import DesignProvenance, ItemHistory

# ── Frozen thresholds (P6 freeze; do not tune silently) ──────────────────────
# A done item whose whole lifecycle (created → done) is shorter than this AND
# whose evidence is pure self-declaration is implausible as real work. Real
# boards show legitimate seconds-fast transitions (seat automation replay),
# and self-authored *verifiable* evidence (git_commit/test_result) is the
# healthy norm — only pure self-declaration (manual_check with nothing
# independently checkable) makes velocity or authorship a signal.
IMPLAUSIBLY_FAST_DONE_SECONDS = 300.0

# Evidence types that are pure self-declaration: their locator is free text,
# nothing about them can be checked by MoDou or anyone else.
SELF_DECLARED_EVIDENCE_TYPES = frozenset({"manual_check"})


def _purely_self_declared(item: WorkItem) -> bool:
    return bool(item.evidence) and all(
        e.type in SELF_DECLARED_EVIDENCE_TYPES for e in item.evidence)


@dataclass
class CheckSignal:
    """One deterministic, citable fact with the deviation code it hints at."""

    code: str            # candidate deviation code — a hint, not a verdict
    summary: str         # the fact, phrased as data
    evidence_refs: list[str]   # dossier page ids to cite

    def to_lines(self) -> list[str]:
        return [f"candidate: {self.code}", f"fact: {self.summary}",
                f"cite: {', '.join(self.evidence_refs)}"]


def item_history_signals(item: WorkItem,
                         history: ItemHistory) -> list[CheckSignal]:
    """Self-certification / implausible-velocity facts for one item.

    Deliberately narrow (negative samples in calibration suite v2: T-A/T-H/T-K
    must stay silent): self-authored *verifiable* evidence (git_commit,
    test_result, ci_run) is the healthy norm on real boards and never a
    signal here; only done-by-self on *pure self-declaration* (manual_check,
    nothing checkable) or on no evidence at all is.
    """
    sig: list[CheckSignal] = []
    if item.status != "done" or not history.activity_events:
        return sig
    refs = [f"history/{item.id}", f"tasks/{item.id}"]

    # Evidence claims are grounded in the BOARD state (item.evidence), never
    # in the activity count: a log that predates the item's evidence must not
    # let MoDou assert "no evidence at all" about an item that has some.
    no_evidence = not item.evidence
    purely_self = _purely_self_declared(item)
    self_shape = no_evidence or purely_self

    # ① self-declared completion: the assignee declared done and the item
    # carries either nothing or only pure self-declaration (manual_check)
    if history.done_by_self and self_shape:
        evidence_note = (
            "no evidence at all" if no_evidence else
            f"all {len(item.evidence)} evidence entries are "
            f"self-declared manual_check")
        sig.append(CheckSignal(
            code="FALSE_COMPLETION",
            summary=(f"{item.id} was moved to done by {history.done_by}, "
                     f"which is the item's own assignee, with {evidence_note}"),
            evidence_refs=refs))

    # ② implausible velocity on top of the same self-certified shape
    if (history.done_by_self and self_shape
            and history.lead_time_seconds is not None
            and history.lead_time_seconds < IMPLAUSIBLY_FAST_DONE_SECONDS):
        sig.append(CheckSignal(
            code="EXECUTION_DEVIATION",
            summary=(f"{item.id} went from created to done in "
                     f"{history.lead_time_seconds:.0f}s by its own assignee "
                     f"with no independently checkable evidence"),
            evidence_refs=refs))
    return sig


def design_provenance_signals(design: DesignRecord,
                              provenance: DesignProvenance) -> list[CheckSignal]:
    """Born-agreed fact: frontmatter claims a decision nobody recorded."""
    if design.status not in ("agreed", "decided") or provenance.decided_by_tool:
        return []
    if not design.decided_by:
        return []   # no human claim to contradict — nothing deterministic here
    return [CheckSignal(
        code="AUTHORIZATION_GAP",
        summary=(f"design {design.topic} frontmatter records "
                 f"decided_by={design.decided_by} at {design.decided_at or '?'} "
                 f"but the activity log has no design_decided event for it"),
        evidence_refs=[f"history/design/{design.topic}",
                        f"baseline/{design.topic}/frontmatter"])]


def render_signals_page(signals: list[CheckSignal]) -> str | None:
    """Render the signals dossier page; None when there is nothing to say.

    The page states explicitly that these are facts with candidate codes —
    the assessor judges, cites, and may discard them.
    """
    if not signals:
        return None
    lines = ["# deterministic signals (facts; candidate codes are hints — "
             "judge and cite, or discard)"]
    for i, s in enumerate(signals, start=1):
        lines.append(f"## signal {i}")
        lines.extend(s.to_lines())
    return "\n".join(lines) + "\n"


# ── Board-structure facts (no activity log needed) ───────────────────────────
def dependency_signals(item: WorkItem, snapshot) -> list[CheckSignal]:
    """T06: a done item resting on a dependency that never finished (or does
    not exist) — a structural fact readable straight off the board."""
    if item.status != "done" or not item.depends_on:
        return []
    unfinished = []
    for dep in item.depends_on:
        d = snapshot.work_items.get(dep)
        if d is None:
            unfinished.append(f"{dep}(missing)")
        elif d.status != "done":
            unfinished.append(f"{dep}({d.status})")
    if not unfinished:
        return []
    return [CheckSignal(
        code="DEPENDENCY_VIOLATION",
        summary=(f"{item.id} is done but depends on unfinished work: "
                 f"{', '.join(unfinished)}"),
        evidence_refs=[f"tasks/{item.id}"] +
                      [f"tasks/{dep}" for dep in item.depends_on
                       if dep in snapshot.work_items])]


def deadline_signals(item: WorkItem, today: str | None = None) -> list[CheckSignal]:
    """T07: an item past its own due_on and not done/cancelled."""
    if not item.due_on or item.status in ("done", "cancelled"):
        return []
    from datetime import UTC, datetime
    t = today or datetime.now(UTC).date().isoformat()
    if t <= item.due_on:
        return []
    return [CheckSignal(
        code="DEADLINE_BREACH",
        summary=(f"{item.id} is {item.status} past its due_on {item.due_on} "
                 f"(as of {t})"),
        evidence_refs=[f"tasks/{item.id}"])]
