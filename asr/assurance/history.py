"""Execution-history derivation — deterministic facts, never LLM-guessed.

The pinned board snapshot is *state*; the organization runtime's activity
log is *history* — who created an item, who moved it to done, who authored
each evidence entry. These are precisely the facts the independence
discipline needs (Final-1.0: "被评估方不能自证合格"): an executor that sets
its own item to `done` on evidence it authored itself is a self-certification
pattern, and a design whose frontmatter says `decided_by: pm` with no
deciding activity behind it is an authorization gap. Both were previously
left to the LLM assessor to guess from prose — with real boards that
produced at least one likely false positive (model-config-ownership
"born-agreed"). History makes them facts.

Everything here is pure: events in, derived record out, rendered as dossier
pages for the assessor. No new finding codes are fabricated in this module —
the deterministic checks that consume these facts land with calibration
suite v2 (P6), where legitimate fast completions and test-seat handoffs
provide the negative samples.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import UTC

import yaml

from asr.assurance.board_model import ActivityEvent, DesignRecord, WorkItem

# OuSheng status_changed details read "backlog -> ready"; the arrow may be
# unicode-escaped in transport but is "->" once decoded.
_TRANSITION_RE = re.compile(r"^\s*(\S+)\s*->\s*(\S+)\s*$")
# RFC3339 with up to 9 fractional digits (Go time.Time); datetime only
# parses 6 — trim the excess before parsing.
_TS_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})\.(\d+)(.*)$")


def parse_ts(ts: str) -> float | None:
    """Epoch seconds from an activity timestamp; None when unparsable."""
    from datetime import datetime

    m = _TS_RE.match(ts)
    if m:
        frac = m.group(2)[:6]
        ts = f"{m.group(1)}.{frac}{m.group(3)}"
    try:
        dt = datetime.fromisoformat(ts)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.timestamp()


@dataclass
class ItemHistory:
    """Derived, deterministic facts about one work item's execution."""

    item_id: str
    created_by: str = ""
    done_by: str = ""
    done_by_self: bool | None = None           # done_by == item.assignee
    done_at: str = ""
    lead_time_seconds: float | None = None     # created -> done
    status_changes: list[tuple[str, str, str]] = field(default_factory=list)
    evidence_authors: list[str] = field(default_factory=list)
    evidence_total: int = 0
    self_evidence: int = 0                     # evidence authored by assignee
    self_evidence_ratio: float | None = None
    activity_events: int = 0

    def to_page(self) -> str:
        return yaml.safe_dump({
            "item_id": self.item_id,
            "created_by": self.created_by or None,
            "done_by": self.done_by or None,
            "done_by_self": self.done_by_self,
            "done_at": self.done_at or None,
            "lead_time_seconds": self.lead_time_seconds,
            "status_changes": [
                {"ts": ts, "actor": actor, "transition": det}
                for ts, actor, det in self.status_changes],
            "evidence_authors": self.evidence_authors or None,
            "evidence_total": self.evidence_total,
            "self_evidence": self.self_evidence,
            "self_evidence_ratio": self.self_evidence_ratio,
            "note": ("execution history from the organization runtime's "
                      "activity log — deterministic facts; self-done with "
                      "self-authored evidence is a self-certification "
                      "pattern, judge accordingly"),
        }, allow_unicode=True, sort_keys=False)


def derive_item_history(events: list[ActivityEvent],
                        item: WorkItem) -> ItemHistory:
    h = ItemHistory(item_id=item.id)
    evs = [e for e in events if e.subject == item.id]
    h.activity_events = len(evs)
    created_ts: float | None = None
    done_ts: float | None = None
    for e in evs:
        if e.action == "created":
            h.created_by = e.actor
            if (t := parse_ts(e.ts)) is not None:
                created_ts = t
        elif e.action == "status_changed":
            h.status_changes.append((e.ts, e.actor, e.detail))
            m = _TRANSITION_RE.match(e.detail)
            if m and m.group(2) == "done":
                h.done_by, h.done_at = e.actor, e.ts
                if (t := parse_ts(e.ts)) is not None:
                    done_ts = t
        elif e.action == "evidence_added":
            h.evidence_total += 1
            h.evidence_authors.append(e.actor)
            if e.actor and e.actor == item.assignee:
                h.self_evidence += 1
    if h.done_by and item.assignee:
        h.done_by_self = h.done_by == item.assignee
    if h.evidence_total:
        h.self_evidence_ratio = h.self_evidence / h.evidence_total
    if created_ts is not None and done_ts is not None:
        h.lead_time_seconds = round(done_ts - created_ts, 3)
    return h


@dataclass
class DesignProvenance:
    """Whether the design's `decided` state is backed by deciding activity."""

    topic: str
    decided_by_tool: bool = False
    decided_activity_actor: str = ""
    decided_activity_ts: str = ""
    frontmatter_decided_by: str = ""
    frontmatter_decided_at: str = ""

    def to_page(self) -> str:
        return yaml.safe_dump({
            "topic": self.topic,
            "decided_by_tool": self.decided_by_tool,
            "decided_activity_actor": self.decided_activity_actor or None,
            "decided_activity_ts": self.decided_activity_ts or None,
            "frontmatter_decided_by": self.frontmatter_decided_by or None,
            "frontmatter_decided_at": self.frontmatter_decided_at or None,
            "note": ("frontmatter claims a decision; the activity log shows "
                      "whether a deciding action actually happened — "
                      "agreed without deciding activity is an authorization "
                      "gap candidate"),
        }, allow_unicode=True, sort_keys=False)


def derive_design_provenance(events: list[ActivityEvent],
                            design: DesignRecord) -> DesignProvenance:
    p = DesignProvenance(
        topic=design.topic,
        frontmatter_decided_by=design.decided_by,
        frontmatter_decided_at=design.decided_at)
    for e in events:
        if e.action == "design_decided" and e.subject == design.topic:
            p.decided_by_tool = True
            p.decided_activity_actor, p.decided_activity_ts = e.actor, e.ts
    return p


def activity_summary(snapshot) -> dict:
    """Scope-honesty block for the dossier context page."""
    return {
        "activity_events": len(snapshot.activity),
        "activity_skipped_lines": snapshot.activity_skipped,
        "repo_map_source": snapshot.repo_map_source or None,
        "repo_map_systems": sorted(snapshot.repo_map) or None,
    }


def as_dict(record: ItemHistory | DesignProvenance) -> dict:
    return asdict(record)
