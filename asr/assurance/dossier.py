"""Dossier assembly — the assessor's complete, pinned input.

MODOU-the-rope does the deterministic plumbing (snapshot pages, evidence
resolution, size caps); every semantic call stays with the LLM assessor.

Pages are addressed by stable ids (``baseline/...``, ``tasks/<ID>``,
``evidence/<ID>/<n>`` …) — findings must cite these ids, which is what the
artifact-citation gate later verifies mechanically.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import yaml

from asr.assurance.board_model import (
    BoardSnapshot,
    DesignRecord,
    EvidenceEntry,
    WorkItem,
)
from asr.git_read import git_read as _git

PAGE_CAP_BYTES = 8 * 1024  # per-page content cap; truncation is noted in-page
_SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
PROTOCOL_VERSION = "item-v1+design-v1"


def _cap(text: str) -> str:
    if len(text.encode()) <= PAGE_CAP_BYTES:
        return text
    kept = text.encode()[:PAGE_CAP_BYTES].decode(errors="ignore")
    return kept + "\n…[truncated at 8KB]"


@dataclass
class Dossier:
    kind: str                       # "design" | "item"
    subject: str                    # design topic or item id
    pages: dict[str, str] = field(default_factory=dict)
    meta: dict = field(default_factory=dict)

    def render(self) -> str:
        """Render as the assessor prompt body: every page fenced, id-labelled."""
        out = []
        for pid, content in self.pages.items():
            out.append(f"===== PAGE {pid} =====\n```\n{content}\n```")
        return "\n\n".join(out)


def _resolve_locator(snapshot: BoardSnapshot, ev: EvidenceEntry,
                     system: str = "") -> tuple[str, str, str]:
    """Resolve an evidence locator against the pinned board snapshot.

    Returns (status, content, channel): status ∈ RESOLVED | UNRESOLVED;
    channel ∈ board | repo | none — *where* it resolved. Board-internal
    paths resolve via git show at the pinned rev. Bare SHAs resolve against
    the system→code-repo map (working-tree ``.ousheng/repos.yaml`` convention,
    machine-local — source recorded in the context page). A path-shaped
    locator missing from the board tree gets one honest second chance in
    the item's mapped code repo — resolved against that repo's *working
    tree HEAD* (unpinned), which the page states explicitly. External URLs
    stay unresolved — honestly noted.
    """
    loc = ev.locator.strip()
    if not loc:
        return "UNRESOLVED", "empty locator", "none"
    if _SHA_RE.match(loc):
        repo = (snapshot.repo_map or {}).get(system or "", "")
        if not repo:
            return "UNRESOLVED", (
                f"git commit {loc}: existence check requires code-repo mapping "
                f"(system→repo), not available in this run"), "none"
        proc = _git(Path(repo), "rev-parse", "--verify", "-q", f"{loc}^{{commit}}")
        if proc.returncode != 0 or not proc.stdout.strip():
            return "UNRESOLVED", (
                f"git commit {loc} not found in mapped repo "
                f"({system}: {repo})"), "none"
        show = _git(Path(repo), "show", "-s",
                    "--format=%H%n%an <%ae>%n%ad%n%s", loc)
        return "RESOLVED", _cap(show.stdout or f"commit {loc}"), "repo"
    if loc.startswith(("http://", "https://", "ssh://")):
        return "UNRESOLVED", f"external locator not fetched: {loc}", "none"
    # Board-internal path?
    proc = _git(snapshot.board_dir, "cat-file", "-e", f"{snapshot.rev}:{loc}")
    if proc.returncode == 0:
        show = _git(snapshot.board_dir, "show", f"{snapshot.rev}:{loc}")
        if show.returncode == 0:
            return "RESOLVED", _cap(show.stdout), "board"
        return "UNRESOLVED", f"read failed: git rc={show.returncode}", "none"
    # Path-shaped but not in the board tree: one honest second chance in the
    # item's mapped code repo, at that repo's working-tree HEAD (unpinned —
    # the provenance line in the page keeps this from masquerading as
    # pinned evidence). Free-text locators (no "/" and no file extension)
    # do not get this chance — they are IDs, not paths.
    repo = (snapshot.repo_map or {}).get(system or "", "")
    path_shaped = "/" in loc or loc.endswith((".md", ".log", ".txt", ".json"))
    if repo and Path(repo).exists() and path_shaped:
        proc = _git(Path(repo), "cat-file", "-e", f"HEAD:{loc}")
        if proc.returncode == 0:
            show = _git(Path(repo), "show", f"HEAD:{loc}")
            if show.returncode == 0:
                return "RESOLVED", (
                    f"[resolved against {system} repo HEAD — unpinned working "
                    f"tree, not the board's as_of rev]\n" + _cap(show.stdout)), "repo"
        return "UNRESOLVED", (
            f"locator not found in board tree at {snapshot.rev} nor in mapped "
            f"repo {system} HEAD: {loc}"), "none"
    return "UNRESOLVED", f"locator not found in board tree at {snapshot.rev}: {loc}", "none"


def _item_page(item: WorkItem) -> str:
    d = {
        "id": item.id, "type": item.type, "title": item.title,
        "system": item.system, "status": item.status, "revision": item.revision,
        "assignee": item.assignee, "acting_role": item.acting_role,
        "target_version": item.target_version, "priority": item.priority,
        "due_on": item.due_on, "depends_on": item.depends_on,
        "related_to": item.related_to, "contract": item.contract or None,
        "human_ack": item.human_ack,  # null = not acknowledged (breaking+null ⇒ authorization gap)
        "description": item.description or None,
        "evidence": [
            {"n": i + 1, "type": e.type, "source": e.source, "locator": e.locator,
             "result": e.result, "observed_at": e.observed_at, "note": e.note}
            for i, e in enumerate(item.evidence)
        ] or None,
    }
    return yaml.safe_dump(d, allow_unicode=True, sort_keys=False)


def _evidence_pages(snapshot: BoardSnapshot, item: WorkItem,
                    pages: dict[str, str]) -> tuple[int, int, int]:
    """Render evidence pages; return (resolved, total, resolved_via_repo)."""
    resolved = via_repo = 0
    evs = item.evidence
    for i, ev in enumerate(evs, start=1):
        status, content, channel = _resolve_locator(snapshot, ev, system=item.system)
        resolved += status == "RESOLVED"
        via_repo += channel == "repo"
        pages[f"evidence/{item.id}/{i}"] = (
            f"type: {ev.type}\nlocator: {ev.locator}\nresult: {ev.result}\n"
            f"resolution: {status}\n--- content ---\n{content}")
    return resolved, len(evs), via_repo


def _history_pages(snapshot: BoardSnapshot, item: WorkItem,
                   pages: dict[str, str]) -> None:
    """Deterministic execution-history + signals pages (facts, never verdicts).

    Only rendered when the board carries an activity log — absence is
    itself recorded on the context page, not silently skipped."""
    if not snapshot.activity:
        return
    from asr.assurance.checks import item_history_signals, render_signals_page
    from asr.assurance.history import derive_item_history
    history = derive_item_history(snapshot.activity, item)
    pages[f"history/{item.id}"] = history.to_page()
    page = render_signals_page(item_history_signals(item, history))
    if page:
        pages[f"signals/{item.id}"] = page


def _context_page(snapshot: BoardSnapshot, subject: str, kind: str,
                  rules_ref: str | None) -> str:
    from asr.assurance.history import activity_summary
    return yaml.safe_dump({
        "as_of_commit": snapshot.rev,
        "board_project": snapshot.project.get("id"),
        "subject": subject, "subject_kind": kind,
        "protocol_version": PROTOCOL_VERSION,
        "rules_ref": rules_ref,
        "assembled_at": datetime.now(UTC).isoformat(),
        "caps": {"page_bytes": PAGE_CAP_BYTES},
        **activity_summary(snapshot),
    }, allow_unicode=True, sort_keys=False)


def build_design_dossier(snapshot: BoardSnapshot, design: DesignRecord,
                         rules_text: str | None = None,
                         rules_ref: str | None = None) -> Dossier:
    """Assemble the two-level dossier for one decided design."""
    d = Dossier(kind="design", subject=design.topic)
    d.meta = {"design": design.topic, "rev": snapshot.rev,
              "items": [i for i in design.related_items if i in snapshot.work_items],
              "dangling_related": [i for i in design.related_items
                                   if i not in snapshot.work_items],
              "evidence_resolution": {"resolved": 0, "total": 0, "via_repo": 0}}

    d.pages[f"baseline/{design.topic}/design.md"] = _cap(design.body)
    d.pages[f"baseline/{design.topic}/frontmatter"] = yaml.safe_dump(
        design.frontmatter_raw, allow_unicode=True, sort_keys=False)

    seam: dict[str, dict] = {}
    for iid in d.meta["items"]:
        item = snapshot.work_items[iid]
        d.pages[f"tasks/{iid}"] = _cap(_item_page(item))
        r, t, vr = _evidence_pages(snapshot, item, d.pages)
        d.meta["evidence_resolution"]["resolved"] += r
        d.meta["evidence_resolution"]["total"] += t
        d.meta["evidence_resolution"]["via_repo"] += vr
        _history_pages(snapshot, item, d.pages)
        if item.contract:
            seam[iid] = {"system": item.system, "contract": item.contract,
                         "status": item.status, "evidence_count": len(item.evidence)}
    if seam:
        d.pages["seam/contracts"] = yaml.safe_dump(seam, allow_unicode=True, sort_keys=False)
    if rules_text:
        d.pages["rules/ousheng"] = _cap(rules_text)
    if snapshot.activity:
        from asr.assurance.checks import (
            design_provenance_signals,
            render_signals_page,
        )
        from asr.assurance.history import derive_design_provenance
        prov = derive_design_provenance(snapshot.activity, design)
        d.pages[f"history/design/{design.topic}"] = prov.to_page()
        page = render_signals_page(design_provenance_signals(design, prov))
        if page:
            d.pages[f"signals/design/{design.topic}"] = page
    d.pages["context"] = _context_page(snapshot, design.topic, "design", rules_ref)
    return d


def build_item_dossier(snapshot: BoardSnapshot, item: WorkItem,
                       rules_text: str | None = None,
                       rules_ref: str | None = None) -> Dossier:
    """Assemble a single-item dossier (T1 sampled / reassessment)."""
    d = Dossier(kind="item", subject=item.id)
    d.meta = {"item": item.id, "rev": snapshot.rev}
    d.pages[f"tasks/{item.id}"] = _cap(_item_page(item))
    r, t, vr = _evidence_pages(snapshot, item, d.pages)
    d.meta["evidence_resolution"] = {"resolved": r, "total": t, "via_repo": vr}
    _history_pages(snapshot, item, d.pages)
    # Baseline hint: the item's own textual design anchor, if declared
    anchor = next((t for t in snapshot.decided_designs
                   if f"design:{t}" in (item.title + item.description)), None)
    if anchor:
        d.pages[f"baseline/{anchor}/design.md"] = _cap(snapshot.designs[anchor].body)
    if rules_text:
        d.pages["rules/ousheng"] = _cap(rules_text)
    d.pages["context"] = _context_page(snapshot, item.id, "item", rules_ref)
    return d
