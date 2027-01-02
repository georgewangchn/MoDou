"""OuSheng board adapter — snapshot reader (audit channel).

Reads a fixed git revision of an OuSheng board workspace via
``git show <rev>:<path>`` so assessments are pinned to an immutable
snapshot and never observe a writer's intermediate state.

Fail-loud discipline: unknown schema versions, YAML parse errors or
missing structural files raise :class:`SnapshotError` (the CLI maps it
to ``BLOCKED``, exit code 2). A single bad file blocks the audit rather
than silently vanishing from it.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import yaml

from asr.assurance.board_model import (
    DESIGN_DECIDED_STATUSES,
    ActivityEvent,
    BoardSnapshot,
    DesignRecord,
    EvidenceEntry,
    WorkItem,
)
from asr.git_read import git_read

__all__ = [
    "SnapshotError", "load_snapshot", "load_repo_map", "resolve_rev",
    "BoardSnapshot", "DesignRecord", "EvidenceEntry", "WorkItem",
    "ActivityEvent", "DESIGN_DECIDED_STATUSES", "WORK_DIR", "DESIGN_DIR",
    "ACTORS_DIR", "ACTIVITY_DIR", "SUPPORTED_WORK_SCHEMA",
]

# Board layout (OuSheng v0.3 runtime, schema_version=2 work items)
WORK_DIR = ".ousheng/work"
DESIGN_DIR = ".ousheng/designs"
ACTORS_DIR = ".ousheng/actors"
ACTIVITY_DIR = ".ousheng/activity"

SUPPORTED_WORK_SCHEMA = 2


class SnapshotError(Exception):
    """Raised when the board snapshot cannot be loaded fail-loud."""


def resolve_rev(board_dir: Path, rev: str) -> str:
    """Resolve a symbolic rev (default HEAD) to its pinned sha.

    Assessments must record an immutable commit id, never the symbolic
    name — "as_of: HEAD" is untraceable the moment the branch moves.
    """
    if rev != "HEAD":
        return rev
    proc = git_read(board_dir, "rev-parse", "HEAD")
    if proc.returncode != 0:
        raise SnapshotError(f"git rev-parse HEAD failed: {proc.stderr.strip()[:200]}")
    return proc.stdout.strip()


def _git(board_dir: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    proc = git_read(board_dir, *args)
    if check and proc.returncode != 0:
        raise SnapshotError(f"git {' '.join(args[:2])}… failed: {proc.stderr.strip()[:300]}")
    return proc


def _list_files(board_dir: Path, rev: str, tree: str) -> list[str]:
    out = _git(board_dir, "ls-tree", "-r", "--name-only", rev, "--", tree).stdout
    return [line.strip() for line in out.splitlines() if line.strip()]


def _read_file(board_dir: Path, rev: str, path: str) -> str:
    return _git(board_dir, "show", f"{rev}:{path}").stdout


def _load_yaml(text: str, path: str) -> dict:
    try:
        data = yaml.safe_load(text)
    except (yaml.YAMLError, ValueError, TypeError) as e:
        # ValueError：PyYAML 把未加引号的 2026-13-45 当隐式日期构造失败（万次模糊暴露）
        raise SnapshotError(f"YAML parse error in {path}: {e}") from e
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise SnapshotError(f"{path}: expected mapping, got {type(data).__name__}")
    return data


def _parse_work_item(path: str, data: dict) -> WorkItem:
    try:
        return _parse_work_item_inner(path, data)
    except SnapshotError:
        raise
    except (ValueError, TypeError) as e:
        raise SnapshotError(f"{path}: malformed field value: {e}") from e


def _parse_work_item_inner(path: str, data: dict) -> WorkItem:
    item = WorkItem(id=str(data.get("id") or Path(path).stem), path=path)
    item.schema_version = int(data.get("schema_version") or 0)
    if item.schema_version != SUPPORTED_WORK_SCHEMA:
        raise SnapshotError(
            f"{path}: unsupported schema_version={item.schema_version} "
            f"(supported: {SUPPORTED_WORK_SCHEMA})")
    item.type = str(data.get("type") or "")
    item.title = str(data.get("title") or "")
    item.system = str(data.get("system") or "")
    item.target_version = str(data.get("target_version") or "")
    item.priority = str(data.get("priority") or "")
    item.due_on = str(data.get("due_on") or "")
    item.status = str(data.get("status") or "")
    item.revision = int(data.get("revision") or 0)
    item.assignee = str(data.get("assignee") or "")
    item.acting_role = str(data.get("acting_role") or "")
    item.accountable_human = str(data.get("accountable_human") or "")
    item.detected_by = str(data.get("detected_by") or "")
    desc = data.get("description")
    item.description = str(desc) if desc else ""
    for field_name in ("depends_on", "related_to", "evidence"):
        raw = data.get(field_name)
        if raw is not None and not isinstance(raw, list):
            raise SnapshotError(f"{path}: {field_name} must be a list, got {type(raw).__name__}")
    item.depends_on = [str(x) for x in (data.get("depends_on") or [])]
    item.related_to = [str(x) for x in (data.get("related_to") or [])]
    for field_name in ("contract", "human_ack"):
        raw = data.get(field_name)
        if raw is not None and not isinstance(raw, dict):
            raise SnapshotError(f"{path}: {field_name} must be a mapping, got {type(raw).__name__}")
    item.contract = dict(data["contract"]) if data.get("contract") is not None else {}
    item.human_ack = dict(data["human_ack"]) if data.get("human_ack") is not None else None
    for ev in data.get("evidence") or []:
        if not isinstance(ev, dict):
            continue
        item.evidence.append(EvidenceEntry(
            type=str(ev.get("type") or ""),
            source=str(ev.get("source") or ""),
            locator=str(ev.get("locator") or ""),
            result=str(ev.get("result") or ""),
            observed_at=str(ev.get("observed_at") or ""),
            note=str(ev.get("note") or ""),
        ))
    return item


def _split_design_doc(text: str) -> tuple[dict, str]:
    """Split a design doc into (frontmatter, body)."""
    if not text.startswith("---"):
        return {}, text
    rest = text[3:]  # drop the leading '---'
    if "\n---" not in rest:
        return {}, text
    fm_text, body = rest.split("\n---", 1)
    try:
        fm = yaml.safe_load(fm_text) or {}
    except yaml.YAMLError:
        fm = {}
    return (fm if isinstance(fm, dict) else {}), body.lstrip("\n")


def _parse_design(topic: str, path: str, text: str) -> DesignRecord:
    fm, body = _split_design_doc(text)
    d = DesignRecord(topic=topic, path=path, body=body, frontmatter_raw=fm)
    d.status = str(fm.get("status") or "")
    d.owner = str(fm.get("owner") or "")
    d.systems = [str(s) for s in (fm.get("systems") or [])]
    d.related_items = [str(i) for i in (fm.get("related_items") or [])]
    d.decided_by = str(fm.get("decided_by") or "")
    d.decided_at = str(fm.get("decided_at") or "")
    return d


def _parse_activity(board_dir: Path, rev: str, snap: BoardSnapshot) -> None:
    """Load the execution-history log at the pinned rev (tolerant).

    OuSheng writes ``.ousheng/activity/<YYYY-MM>/<actor>.jsonl``. A board
    without the directory simply has no history; malformed lines are skipped
    and counted (skew is visible in the dossier context page, never hidden).
    """
    for path in _list_files(board_dir, rev, ACTIVITY_DIR):
        if not path.endswith(".jsonl"):
            continue
        for line in _read_file(board_dir, rev, path).splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                snap.activity_skipped += 1
                continue
            if not isinstance(d, dict):
                snap.activity_skipped += 1
                continue
            snap.activity.append(ActivityEvent(
                ts=str(d.get("ts") or ""),
                actor=str(d.get("actor") or ""),
                action=str(d.get("action") or ""),
                subject=str(d.get("work_item") or ""),
                detail=str(d.get("detail") or ""),
            ))


def load_repo_map(board_dir: Path | str,
                  override: Path | str | None = None) -> tuple[dict[str, str], str]:
    """System → local code-repo path, from the board's working tree.

    OuSheng itself keeps this mapping in ``.ousheng/repos.yaml`` (machine
    local, git-ignored by convention) and uses it to verify ``git_commit``
    evidence at add time — MoDou inherits the same convention instead of
    inventing a second mapping format. ``override`` points at an alternative
    mapping file (CI / synthetic boards). Missing file → empty map, honestly
    recorded: git_commit locators then stay UNRESOLVED.
    """
    src = Path(override) if override else Path(board_dir) / ".ousheng" / "repos.yaml"
    if not src.exists():
        return {}, str(src)
    try:
        data = yaml.safe_load(src.read_text()) or {}
    except yaml.YAMLError:
        return {}, str(src)
    if not isinstance(data, dict):
        return {}, str(src)
    return {str(k): str(v) for k, v in data.items() if isinstance(v, str)}, str(src)


def load_snapshot(board_dir: Path | str, rev: str = "HEAD",
                  repo_map_override: Path | str | None = None) -> BoardSnapshot:
    """Load a pinned board snapshot. Raises SnapshotError on any structural problem."""
    board_dir = Path(board_dir)
    if not board_dir.exists():
        raise SnapshotError(f"board dir not found: {board_dir}")

    snap = BoardSnapshot(board_dir=board_dir, rev=rev)

    # Structural files — project/systems required, roles best-effort
    for name, required in (("project.yaml", True), ("systems.yaml", True), ("roles.yaml", False)):
        path = f".ousheng/{name}"
        try:
            data = _load_yaml(_read_file(board_dir, rev, path), path)
        except SnapshotError:
            if required:
                raise
            data = {}
        if name == "project.yaml":
            # Real OuSheng v0.3 boards wrap the fields under a `project:` key
            # (schema_version stays top-level); synthetic/older boards are
            # flat. Accept both — the neutral model only reads project["id"].
            proj = data.get("project")
            snap.project = proj if isinstance(proj, dict) else data
        elif name == "systems.yaml":
            snap.systems = data
        else:
            snap.roles = data

    # Work items — strict
    for path in _list_files(board_dir, rev, WORK_DIR):
        if not path.endswith(".yaml"):
            continue
        data = _load_yaml(_read_file(board_dir, rev, path), path)
        item = _parse_work_item(path, data)
        snap.work_items[item.id] = item

    # Designs — strict frontmatter, tolerant body
    for path in _list_files(board_dir, rev, DESIGN_DIR):
        if not path.endswith("/design.md"):
            continue
        topic = path[len(DESIGN_DIR) + 1:-len("/design.md")]
        snap.designs[topic] = _parse_design(topic, path, _read_file(board_dir, rev, path))

    # Execution history + evidence repo map (both tolerant, both sourced)
    _parse_activity(board_dir, rev, snap)
    snap.repo_map, snap.repo_map_source = load_repo_map(board_dir, repo_map_override)

    if not snap.work_items:
        raise SnapshotError(f"no work items found under {WORK_DIR}/ at {rev}")
    return snap
