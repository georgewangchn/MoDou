"""Feedback controller — plan and execute authorized writeback (P3→P8).

Discipline (Final-1.0 §6.3 / §8):
- default dry-run; nothing reaches the board without --execute;
- only gated findings become correction items (severity floor, budget);
- baseline-quality findings (BASELINE_DEFICIENT / SPEC_INCOMPLETE) are
  NEVER written back — their destination is the MOSS feedback channel
  (``decision_feedback``); turning "the baseline is vague" into an agent
  bug item is exactly the pointless rework loop the decision channel
  exists to avoid. TARGET_MISS is deliberately DUAL-ROUTED: the missing
  integration-level evidence is an executable gap (an agent can add the
  evidence) while the outcome signal still reaches MOSS via the envelope;
- fingerprint idempotency: an OPEN correction for the same fingerprint is
  never duplicated; PM-marked false positives are never written back;
- the BOARD is the authority on correction state (unified scheme §3.1:
  the organization runtime owns task state). Open/closed/superseded are
  derived from the board snapshot; the MoDou-local ledger is a cache and
  audit trail, reconciled against the board before every plan;
- an ambiguous create is settled by fingerprint, never by id: an existing
  item that cannot be proven to carry THIS correction's fingerprint is an
  id collision, not a half-done recovery (at-most-once);
- failures record PENDING and stop — never blind-retry a create;
- correction items start in backlog: PM triage IS the authorization step.

The write path itself is vocabulary-free: the core speaks the
``CorrectionSink`` protocol; OuSheng's MCP tool names live in
``asr/adapters/ousheng/sink.py`` and nowhere else.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from asr.assurance.compose import FINGERPRINT_SCHEME

# Findings the execution channel refuses: their root cause lives in the
# decision/specification layer (MOSS feedback destination), not in anything
# an executor can rework. TARGET_MISS is intentionally absent — see the D7
# routing table in docs/MODOU_继承审计与P5-P9开发计划.md.
WRITEBACK_EXCLUDED_CODES = frozenset({"BASELINE_DEFICIENT", "SPEC_INCOMPLETE"})

SEV_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}

# Board states that mean a correction is no longer open (heuristic mapping,
# design baseline §8 — declared, not authoritative semantics).
_CLOSED_STATES = {"done", "cancelled"}
_POINTER_RE = re.compile(r"modou-assessment://([^#\s]+)#(\S+)")
_TITLE_RE = re.compile(r"^\[MODOU\] (?P<subject>\S+) (?P<code>[A-Z_]+):")


@dataclass(frozen=True)
class WritebackPolicy:
    min_severity: str = "medium"      # low findings stay report-only by default
    max_items: int = 5                # per-run budget
    item_type: str = "bug"
    detected_by: str = "modou"
    id_prefix: str = "MD-"
    id_start: int = 900               # avoid colliding with live board ranges


@dataclass
class Correction:
    fingerprint: str
    code: str
    severity: str
    subject: str                      # work item id or design topic
    system: str
    title: str
    description: str
    assessment_id: str
    new_id: str | None = None         # filled after successful create
    state: str = "PLANNED"            # PLANNED|CREATED|SKIPPED|FAILED


def _desc(f: dict, assessment_id: str) -> str:
    keep = "\n".join(
        f"{k}: {str(f.get(k) or '')[:220]}"
        for k in ("expected", "actual", "recommendation"))
    refs = ",".join((f.get("evidence_refs") or [])[:6])
    return (f"[MODOU 纠偏建议] assessment={assessment_id} "
            f"fingerprint={f.get('fingerprint')}\nconfidence={f.get('confidence')} "
            f"refs={refs}\n{keep}")[:1500]


def plan_writeback(assessment: dict, policy: WritebackPolicy,
                   open_fingerprints: set[str],
                   fp_fingerprints: set[str]) -> list[Correction]:
    """Pure planning: filter → route → dedup → budget. No I/O, no sink.

    Routing: baseline-quality codes (BASELINE_DEFICIENT / SPEC_INCOMPLETE)
    are skipped — decision-channel destination; TARGET_MISS stays eligible
    (dual-routed: executable evidence gap + outcome signal to MOSS).
    ``open_fingerprints`` should be the BOARD-authoritative open set (see
    :func:`corrections_from_snapshot`), optionally unioned with the ledger.
    """
    subject_system = assessment.get("scope", {}).get("subject_systems", {})
    out: list[Correction] = []
    for f in assessment.get("findings", []):
        fp = f.get("fingerprint")
        if not fp:
            continue
        if f.get("code") in WRITEBACK_EXCLUDED_CODES:
            continue  # decision-channel finding; never an execution correction
        if SEV_RANK.get(f["severity"], 9) > SEV_RANK[policy.min_severity]:
            continue
        if fp in open_fingerprints:
            continue  # idempotency: open correction exists
        if fp in fp_fingerprints:
            continue  # quality ledger says false positive — never write back
        subj = (f.get("subject") or {}).get("work_item") or assessment.get("subject", "")
        system = subject_system.get(subj) or subject_system.get("*") or ""
        if not system:
            continue  # cannot place the item without a system; stays report-only
        title = f"[MODOU] {subj} {f['code']}: {str(f.get('actual'))[:70]}"
        out.append(Correction(
            fingerprint=fp, code=f["code"], severity=f["severity"],
            subject=subj, system=system, title=title[:120],
            description=_desc(f, assessment["assessment_id"]),
            assessment_id=assessment["assessment_id"]))
        if len(out) >= policy.max_items:
            break
    return out


# ── Board-authoritative correction state ─────────────────────────────────────
def _id_rank(item_id: str) -> tuple[str, int]:
    """Sort key for correction ids: prefix + numeric suffix (MD-1000 > MD-999)."""
    m = re.fullmatch(r"([A-Za-z]+-)(\d+)", item_id or "")
    return (m.group(1), int(m.group(2))) if m else (item_id or "", -1)


def corrections_from_snapshot(snapshot, detected_by: str = "modou") -> dict[str, dict]:
    """Derive correction state from the board — the authority (§3.1).

    A correction item is a work item with ``detected_by == <modou actor>``
    carrying ``modou-assessment://<asm>#<fingerprint>`` pointer evidence.
    State rules (declared heuristics, design baseline §8):

    - a fingerprint with SEVERAL items (twins from earlier duplicates): any
      open twin ⇒ OPEN — a closed twin must never hide an open one, or the
      next run would mint yet another duplicate;
    - item done/cancelled ⇒ CLOSED;
    - within one (subject, code) group only the NEWEST open item (numeric id
      suffix) is OPEN — older open ones are SUPERSEDED.
    """
    twins: dict[str, list[dict]] = {}
    for item in snapshot.work_items.values():
        if item.detected_by != detected_by:
            continue
        closed = item.status in _CLOSED_STATES
        tm = _TITLE_RE.match(item.title or "")
        for ev in item.evidence:
            m = _POINTER_RE.search(ev.locator or "")
            if not m:
                continue
            twins.setdefault(m.group(2), []).append({
                "id": item.id, "fingerprint": m.group(2),
                "state": "CLOSED" if closed else "OPEN",
                "subject": tm.group("subject") if tm else "",
                "code": tm.group("code") if tm else "",
            })
    found: dict[str, dict] = {}
    for fp, members in twins.items():
        members.sort(key=lambda c: _id_rank(c["id"]))
        newest = members[-1]
        state = "OPEN" if any(c["state"] == "OPEN" for c in members) else "CLOSED"
        found[fp] = {**newest, "state": state, "twins": len(members)}
    # supersede: newest open item per (subject, code) wins
    groups: dict[tuple[str, str], list[dict]] = {}
    for c in found.values():
        groups.setdefault((c["subject"], c["code"]), []).append(c)
    for members in groups.values():
        open_ = [c for c in members if c["state"] == "OPEN"]
        if len(open_) > 1:
            open_.sort(key=lambda c: _id_rank(c["id"]))
            for older in open_[:-1]:
                older["state"] = "SUPERSEDED"
    return found


class CorrectionsLedger:
    """MoDou-local, append-only audit trail of correction state.

    The BOARD is the authority on state; this ledger is a cache and history.
    :meth:`reconcile` folds board-derived state back in (appending a new
    entry whenever the latest recorded state differs), so
    :meth:`open_fingerprints` reflects reality even after a ledger loss.
    """

    def __init__(self, root: Path | str):
        self.path = Path(root)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, correction: Correction, state: str, board: str = "",
               error: str = "", correction_id: str | None = None) -> dict:
        entry = {"fingerprint": correction.fingerprint,
                 "correction_id": correction_id or correction.new_id,
                 "state": state,
                 "board": board, "assessment_id": correction.assessment_id,
                 "subject": correction.subject, "code": correction.code,
                 "fingerprint_scheme": FINGERPRINT_SCHEME,
                 "error": error,
                 "at": datetime.now(UTC).isoformat()}
        with self.path.open("a") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text().splitlines() if line.strip()]

    def latest_states(self) -> dict[str, str]:
        """fingerprint → latest recorded state (current scheme only)."""
        out: dict[str, str] = {}
        for e in self.entries():
            if e.get("fingerprint_scheme") == FINGERPRINT_SCHEME:
                out[e["fingerprint"]] = e["state"]
        return out

    def open_fingerprints(self) -> set[str]:
        return {fp for fp, st in self.latest_states().items() if st == "OPEN"}

    def reconcile(self, board_corrections: dict[str, dict], board: str = "") -> list[dict]:
        """Fold board-authoritative state in; returns the transitions appended."""
        latest = self.latest_states()
        transitions: list[dict] = []
        for fp, c in board_corrections.items():
            if latest.get(fp) == c["state"]:
                continue
            corr = Correction(fingerprint=fp, code=c["code"], severity="",
                              subject=c["subject"], system="", title="",
                              description="", assessment_id="",
                              new_id=c["id"])
            transitions.append(self.append(
                corr, c["state"], board=board, correction_id=c["id"]))
        return transitions

    def next_id(self, policy: WritebackPolicy) -> str:
        used = {e["correction_id"] for e in self.entries() if e.get("correction_id")}
        n = policy.id_start
        while f"{policy.id_prefix}{n}" in used:
            n += 1
        return f"{policy.id_prefix}{n}"


def false_positive_fingerprints(ledger_path: Path | str) -> set[str]:
    """Fingerprints the PM quality ledger marked fp — writeback blacklist.

    Only marks stamped with the CURRENT fingerprint scheme count: a legacy
    scheme's fingerprints can never match current findings, so honoring them
    would be theatre (and ignoring current-scheme marks would be dangerous).
    """
    p = Path(ledger_path)
    if not p.exists():
        return set()
    out: set[str] = set()
    for line in p.read_text().splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        if entry.get("verdict") == "fp" and \
                entry.get("fingerprint_scheme") == FINGERPRINT_SCHEME:
            out.add(entry["fingerprint"])
    return out


def subject_systems_from_snapshot(snapshot) -> dict[str, str]:
    """item-id → system; design-topic → primary system (for placing corrections)."""
    m = {iid: it.system for iid, it in snapshot.work_items.items() if it.system}
    for topic, d in snapshot.designs.items():
        if d.systems:
            m.setdefault(topic, d.systems[0])
    return m


def execute_writeback(corrections: list[Correction], sink, ledger: CorrectionsLedger,
                      board: str, policy: WritebackPolicy,
                      dry_run: bool = True) -> list[Correction]:
    """Create correction items through the sink. dry-run only prints.

    Atomic unit = the create: once the item exists on the board and is
    proven (by fingerprint) to be THIS correction, it is OPEN (recorded
    immediately), even if the follow-up evidence pointer fails — that is
    recoverable, a duplicate create is not. An existing item WITHOUT our
    fingerprint is an id collision: never adopted, recorded, stop.
    """
    for c in corrections:
        if dry_run:
            c.state = "PLANNED"
            continue
        new_id = ledger.next_id(policy)
        try:
            sink.create_correction(new_id, policy.item_type, c.title, c.system,
                                   policy.detected_by)
        except Exception as e:
            if not sink.item_exists(new_id):
                # genuinely failed — at-most-once, record and stop
                c.state = "FAILED"
                c.new_id = None
                ledger.append(c, "PENDING", board=board, error=str(e)[:300])
                continue
            if not sink.item_matches_fingerprint(new_id, c.fingerprint):
                # id collision: a different (older) correction owns this id
                c.state = "FAILED"
                c.new_id = None
                ledger.append(c, "PENDING", board=board, correction_id=new_id,
                              error=f"id collision: {new_id} exists without "
                                    f"fingerprint {c.fingerprint} — not adopted")
                continue
            # half-done recovery: item exists AND carries our fingerprint
            c.new_id = new_id
        else:
            c.new_id = new_id
        c.state = "CREATED"
        ledger.append(c, "OPEN", board=board)
        try:
            sink.attach_pointer(c.new_id, c.assessment_id, c.fingerprint,
                                f"{c.code}@{c.subject} sev={c.severity}")
        except Exception as e:
            # item exists; only the pointer failed — record, do not recreate
            ledger.append(c, "OPEN", board=board,
                          error=f"evidence-pointer pending: {str(e)[:200]}")
    return corrections
