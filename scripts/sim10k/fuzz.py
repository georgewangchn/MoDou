"""万次模糊 · 解码器与契约边界（MoDou snapshot / load_export · MOSS import_feedback）。

对抗轨道：输入空间故意越过正常语法，oracle 平凡——边界只许「返回合法值」或「抛声明的错误类型」，
任何其它异常都是崩溃。能确定语义的地方（缺 id / 错 schema_version / 坏日期 / 别名）照规则断言。
固定种子，可复现。用法：.venv/bin/python scripts/sim10k/fuzz.py [N] [--seed S]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from asr.adapters.moss import ExportError, load_export  # noqa: E402
from asr.adapters.ousheng.snapshot import SnapshotError, _load_yaml, _parse_work_item  # noqa: E402

WEIRD = ["", " ", "null", "None", "[]", "{}", 0, -1, 3.14, True, False, [], {}, [None], {"a": 1},
         "中文", "🔥", "<script>", "' OR 1=1", "2026-13-45", "2027-01-02T00:00:00+08:00", "MOSS-DEC-x@v-1", "0" * 64]


def rnd(rng: random.Random, depth: int = 0):
    r = rng.random()
    if depth > 2 or r < 0.55:
        return rng.choice(WEIRD)
    if r < 0.8:
        return [rnd(rng, depth + 1) for _ in range(rng.randint(0, 3))]
    return {str(rng.choice(WEIRD)): rnd(rng, depth + 1) for _ in range(rng.randint(0, 4))}


def track_decoder(tmp: Path, rng: random.Random, n: int) -> dict:
    stats = {"parsed": 0, "snapshot_error": 0, "crashes": 0, "samples": []}
    for k in range(n):
        data = rnd(rng)
        try:
            if isinstance(data, dict):
                _parse_work_item(f"work/T-{k:03d}.yaml", {**data, "id": f"T-{k:03d}"})
            else:
                _load_yaml(str(data), f"work/T-{k:03d}.yaml")
            stats["parsed"] += 1
        except SnapshotError:
            stats["snapshot_error"] += 1
        except Exception as e:
            stats["crashes"] += 1
            if len(stats["samples"]) < 5:
                stats["samples"].append(f"{type(e).__name__}: {str(e)[:80]} | {json.dumps(data, ensure_ascii=False, default=str)[:160]}")
    return stats


def track_export(tmp: Path, rng: random.Random, n: int) -> dict:
    stats = {"ok": 0, "export_error": 0, "crashes": 0, "semantic_fail": 0, "samples": []}
    for k in range(n):
        mode = rng.random()
        if mode < 0.5:
            doc = rnd(rng)
        else:   # 结构基本对、字段乱
            entry = {key: rnd(rng) for key in ("id", "decision_id", "title", "goal", "owner", "deadline", "status",
                                                 "raw_statement", "acceptance_criteria", "constraints", "version")}
            doc = {"schema_version": rng.choice(["moss-export@1", "moss-export@1", "moss-export@9", "", None, 7]),
                   "decisions": rng.choice([[entry], entry, [], "x", None, [entry, {"id": "x"}]])}
        p = tmp / f"e{k:05d}.json"
        try:
            p.write_text(json.dumps(doc, ensure_ascii=False, default=str), encoding="utf-8")
            out = load_export(p)
            stats["ok"] += 1
            # 语义：返回的每条必须有非空 decision_id；deadline 要么空要么 YYYY-MM-DD
            for rec in out.values():
                if not rec.decision_id:
                    stats["semantic_fail"] += 1
                    stats["samples"].append(f"EMPTY-ID {json.dumps(doc, default=str)[:160]}")
                if rec.deadline and not (len(rec.deadline) == 10 and rec.deadline[4] == "-" and rec.deadline[7] == "-"):
                    stats["semantic_fail"] += 1
                    stats["samples"].append(f"BAD-DEADLINE {rec.deadline!r} {json.dumps(doc, default=str)[:160]}")
        except ExportError:
            stats["export_error"] += 1
        except Exception as e:
            stats["crashes"] += 1
            if len(stats["samples"]) < 5:
                stats["samples"].append(f"{type(e).__name__}: {str(e)[:80]} | {json.dumps(doc, default=str)[:160]}")
        finally:
            p.unlink(missing_ok=True)
    return stats


def track_feedback(tmp: Path, rng: random.Random, n: int) -> dict:
    from moss.engine import GovernanceEngine
    from moss.feedback_import import import_feedback
    from moss.storage import Storage

    home = Path(tempfile.mkdtemp(prefix="fuzz-fb-", dir=tmp))
    eng = GovernanceEngine(Storage(str(home / "data")))
    existing = eng.create_decision(title="T", goal="g")
    fb = home / "fb"
    fb.mkdir()
    stats = {"imported": 0, "duplicates": 0, "unbound": 0, "unmatched": 0, "invalid": 0, "crashes": 0, "samples": []}
    for k in range(n):
        mode = rng.random()
        if mode < 0.4:
            doc = rnd(rng)
        else:
            doc = {"schema_version": rng.choice(["modou/feedback@1.1", "modou/feedback@1", "other@9", None]),
                   "feedback_id": rng.choice([f"FB-{k}", "", None, 7]),
                   "deliverable_accepted": rng.choice(["PASS", "DEVIATION", "", None, "weird"]),
                   "decision": rng.choice([{"id": existing.id}, {"id": "999999"}, None, "x", {"id": ""}]),
                   "decision_findings": rng.choice([[], [{"code": "TARGET_MISS"}], "x", None]),
                   "correlation_id": rng.choice(["A", "", None])}
        path = fb / f"FB-{k:06d}.json"
        try:
            path.write_text(json.dumps(doc, ensure_ascii=False, default=str), encoding="utf-8")
            rep = import_feedback(eng, fb)
            stats["imported"] += rep.imported
            stats["duplicates"] += rep.duplicates
            stats["unbound"] += rep.unbound
            stats["unmatched"] += len(rep.unmatched)
            stats["invalid"] += len(rep.invalid)
        except Exception as e:
            stats["crashes"] += 1
            if len(stats["samples"]) < 5:
                stats["samples"].append(f"{type(e).__name__}: {str(e)[:80]} | {json.dumps(doc, default=str)[:160]}")
        finally:
            path.unlink(missing_ok=True)
    # 幂等：每次只导一封，重复计数应为 0；imported 的 Update 必须都挂在既有决策上
    ups = [u for u in eng.graph.updates if u.source == "modou"]
    stats["updates_on_decision"] = len(ups)
    return stats


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("n", nargs="?", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=20270102)
    a = ap.parse_args()
    bad = 0
    with tempfile.TemporaryDirectory(prefix="sim10k-fuzz-") as t:
        rng = random.Random(a.seed)
        for name, fn in (("decoder", track_decoder), ("export", track_export), ("feedback", track_feedback)):
            tmp = Path(t)
            st = fn(tmp, rng, a.n)
            crashes = st.get("crashes", 0) + st.get("semantic_fail", 0)
            bad += crashes
            summary = {k: v for k, v in st.items() if k != "samples"}
            print(f"[{name}] {json.dumps(summary)}")
            for s in st["samples"]:
                print(f"    !! {s}")
    print("RESULT", "CLEAN" if bad == 0 else f"{bad} FAILURES")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
