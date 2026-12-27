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

# Locators on real boards are messy prose: "docs/audits/x.md @ 079da2c（data.git）",
# "data.git@8f62c62..7e9a2aa（六 commit）", "docs/acceptance/T-036.md@9240d44",
# "unittest discover 395 OK". MoDou extracts what is mechanically checkable
# (a path token, a commit-ish token) and leaves pure prose honestly UNRESOLVED.
# A path token STARTS on an ASCII path character (so leading prose such as
# "日志在" is not swallowed — note \w matches CJK in Unicode mode, hence the
# explicit ASCII classes) and may contain CJK afterwards (real filenames do:
# docs/acceptance/T-036-mlake-自测报告.md). It ENDS at end-of-string or at
# any character outside the path set — including CJK directly after the
# extension ("见docs/x.md中": the extension wins) and full-width parens,
# which on real boards wrap prose annotations, not filenames.
_PATH_CHARS = r"A-Za-z0-9_.\-/一-鿿"
_EXT = r"(?:md|log|txt|json|csv|html|pdf|py|sh|ya?ml|sql)"
_PATH_TOKEN_RE = re.compile(
    rf"(?<![A-Za-z0-9_.~/()\-])((?:\.?/)?[A-Za-z0-9_.~-][{_PATH_CHARS}]*?\.{_EXT})"
    rf"(?=$|[^{_PATH_CHARS}]|[一-鿿])", re.UNICODE)
_SHA_TOKEN_RE = re.compile(r"(?<![0-9a-fA-F])([0-9a-f]{7,40})(?![0-9a-fA-F])")


def _extract_path_token(loc: str) -> str:
    m = _PATH_TOKEN_RE.search(loc)
    return m.group(1).removeprefix("./") if m else ""


def _extract_sha_token(loc: str) -> str:
    m = _SHA_TOKEN_RE.search(loc)
    return m.group(1) if m else ""


def _resolve_commit(repo: str, system: str, sha: str) -> tuple[str, str, str]:
    proc = _git(Path(repo), "rev-parse", "--verify", "-q", f"{sha}^{{commit}}")
    if proc.returncode != 0 or not proc.stdout.strip():
        return "UNRESOLVED", (
            f"git commit {sha} not found in mapped repo ({system}: {repo})"), "none"
    show = _git(Path(repo), "show", "-s",
                "--format=%H%n%an <%ae>%n%ad%n%s", sha)
    return "RESOLVED", _cap(show.stdout or f"commit {sha}"), "repo"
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
    channel ∈ board | repo | none — *where* it resolved. Resolution order:

    ① exact — a bare SHA (code repo via the system→repo map) or an exact
       board path at the pinned rev;
    ② path token — real locators are prose like
       ``docs/acceptance/T-036.md@9240d44``: the embedded path is tried on
       the board tree, then on the item's mapped code repo HEAD (unpinned —
       stated on the page);
    ③ commit token — ``data.git@8f62c62..7e9a2aa``: the embedded commit-ish
       token is verified in the mapped repo (commit summary only; the
       document body is not pretended to be fetched);
    ④ nothing mechanically checkable (pure prose such as
       ``unittest discover 395 OK``) → honestly UNRESOLVED. A self-declared
       result string is a claim, never evidence MoDou verified.

    The repo map is the board's working-tree ``.ousheng/repos.yaml``
    convention (machine-local — source recorded in the context page).
    """
    loc = ev.locator.strip()
    if not loc:
        return "UNRESOLVED", "empty locator", "none"
    if loc.startswith(("http://", "https://", "ssh://")):
        return "UNRESOLVED", f"external locator not fetched: {loc}", "none"
    repo = (snapshot.repo_map or {}).get(system or "", "")
    notes: list[str] = []

    # ① exact forms
    if _SHA_RE.match(loc):
        if not repo:
            return "UNRESOLVED", (
                f"git commit {loc}: existence check requires code-repo mapping "
                f"(system→repo), not available in this run"), "none"
        return _resolve_commit(repo, system, loc)
    proc = _git(snapshot.board_dir, "cat-file", "-e", f"{snapshot.rev}:{loc}")
    if proc.returncode == 0:
        show = _git(snapshot.board_dir, "show", f"{snapshot.rev}:{loc}")
        if show.returncode == 0:
            return "RESOLVED", _cap(show.stdout), "board"
        return "UNRESOLVED", f"read failed: git rc={show.returncode}", "none"

    # ② path token embedded in the locator prose
    path_tok = _extract_path_token(loc)
    if path_tok and path_tok != loc:
        notes.append(f"path token {path_tok!r}")
        proc = _git(snapshot.board_dir, "cat-file", "-e",
                    f"{snapshot.rev}:{path_tok}")
        if proc.returncode == 0:
            show = _git(snapshot.board_dir, "show", f"{snapshot.rev}:{path_tok}")
            if show.returncode == 0:
                return "RESOLVED", (
                    f"[path extracted from locator: {loc}; resolved at board "
                    f"rev {snapshot.rev[:10]} — a cited commit suffix in the "
                    f"locator, if any, is NOT applied]\n"
                    + _cap(show.stdout)), "board"
        if repo and Path(repo).exists():
            proc = _git(Path(repo), "cat-file", "-e", f"HEAD:{path_tok}")
            if proc.returncode == 0:
                show = _git(Path(repo), "show", f"HEAD:{path_tok}")
                if show.returncode == 0:
                    return "RESOLVED", (
                        f"[path extracted from locator: {loc}; resolved against "
                        f"{system} repo HEAD — unpinned working tree, not the "
                        f"board's as_of rev]\n" + _cap(show.stdout)), "repo"

    # ③ commit token embedded in the locator prose
    sha_tok = _extract_sha_token(loc)
    if sha_tok and sha_tok != loc:
        if not repo:
            notes.append(f"commit token {sha_tok} needs code-repo mapping")
        else:
            status, content, channel = _resolve_commit(repo, system, sha_tok)
            if status == "RESOLVED":
                return "RESOLVED", (
                    f"[commit reference extracted from locator: {loc}; commit "
                    f"verified, document body not fetched]\n" + content), channel
            notes.append(f"commit token {sha_tok} not found in mapped repo")

    # ④ plain path-shaped locator → the mapped repo (previous behaviour)
    path_shaped = "/" in loc or loc.endswith(
        (".md", ".log", ".txt", ".json"))
    if repo and Path(repo).exists() and path_shaped:
        proc = _git(Path(repo), "cat-file", "-e", f"HEAD:{loc}")
        if proc.returncode == 0:
            show = _git(Path(repo), "show", f"HEAD:{loc}")
            if show.returncode == 0:
                return "RESOLVED", (
                    f"[resolved against {system} repo HEAD — unpinned working "
                    f"tree, not the board's as_of rev]\n" + _cap(show.stdout)), "repo"
        notes.append("not found in board tree nor mapped repo HEAD")
    elif path_shaped:
        notes.append(f"not found in board tree at {snapshot.rev}")
    else:
        notes.append("free-text locator: no path or commit token to check "
                     "(self-declared claim, not verified evidence)")
    reason = "; ".join(notes) if notes else f"not found in board tree at {snapshot.rev}"
    return "UNRESOLVED", f"{reason}: {loc}", "none"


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

    The history page needs an activity log (absence is recorded on the
    context page, not silently skipped); structural signals (unfinished
    dependencies, overdue items) are readable off the board alone."""
    from asr.assurance.checks import (
        deadline_signals,
        dependency_signals,
        item_history_signals,
        render_signals_page,
    )

    signals = dependency_signals(item, snapshot) + deadline_signals(item)
    if snapshot.activity:
        from asr.assurance.history import derive_item_history
        history = derive_item_history(snapshot.activity, item)
        pages[f"history/{item.id}"] = history.to_page()
        signals += item_history_signals(item, history)
    page = render_signals_page(signals)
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
