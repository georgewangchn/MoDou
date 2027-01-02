"""万板模拟 · 确定性层（MoDou checks / binding）· 10,000 场景。

第一性原理：模拟代表真机的确定性层。每个场景由语法生成并带真值标签（我埋了什么），
正向（detector 对埋的触发）与逆向（对没埋的沉默）逐场景可核。oracle 按 MoDou 文档化的
规则独立编写（不 import 被测函数），比对结果三分类：命中 / 漏检 / 误报 / 崩溃。

覆盖：严格解码器 _parse_work_item（含模糊输入）/ dependency_signals / deadline_signals /
item_history_signals / binding_signals（R7 记录链）/ 版本漂移。today 钉死 2027-01-02。

用法：.venv/bin/python scripts/sim10k/run.py [N] [--seed S] [--verbose]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from asr.adapters.ousheng.snapshot import _parse_work_item  # noqa: E402
from asr.assurance import binding as B  # noqa: E402
from asr.assurance import checks as C  # noqa: E402
from asr.assurance.board_model import BoardSnapshot, DesignRecord  # noqa: E402
from asr.assurance.history import ItemHistory  # noqa: E402

TODAY = "2027-01-02"
STATUSES = ["backlog", "ready", "doing", "testing", "done", "cancelled"]
PEOPLE = ["lisi", "wangwu", "zhangsan"]
AGENTS = ["dev-a", "dev-b"]
DEADLINES = ["", "2026-12-15", "2027-06-01"]        # 无 / 已过 / 未到
DUE = ["", "2026-12-01", "2027-03-01"]                # 无 / 已过 / 未到
EVIDENCE_SHAPES = ["none", "manual", "commit_real", "commit_dangling", "test_dangling", "mixed"]
REAL_SHA = "9faafc421c15cadb7793c0d3f07b0df06139f176"
DANGLING = "0" * 40


def gen(rng: random.Random) -> dict:
    n = rng.randint(1, 4)
    items = []
    for i in range(1, n + 1):
        iid = f"T-{i:03d}"
        status = rng.choice(STATUSES)
        item = {
            "id": iid, "status": status,
            "assignee": rng.choice(AGENTS),
            "accountable_human": rng.choice(PEOPLE),
            "due_on": rng.choice(DUE),
            "depends_on": [], "evidence": [],
        }
        if i > 1 and rng.random() < 0.4:
            item["depends_on"] = rng.sample([f"T-{j:03d}" for j in range(1, i)], k=1)
        if status == "done" and rng.random() < 0.3:
            item["depends_on"].append("T-999")     # 悬空依赖
        if status == "done":
            shape = rng.choice(EVIDENCE_SHAPES)
            ev = {
                "none": [], "manual": [{"type": "manual_check", "locator": "人工核对"}],
                "commit_real": [{"type": "git_commit", "locator": REAL_SHA}],
                "commit_dangling": [{"type": "git_commit", "locator": DANGLING}],
                "test_dangling": [{"type": "test_result", "locator": "tests/x.py::T@" + DANGLING}],
                "mixed": [{"type": "git_commit", "locator": REAL_SHA},
                          {"type": "test_result", "locator": "tests/y.py::T@" + DANGLING}],
            }[shape]
            item["evidence"] = ev
        item["history"] = None
        if status == "done" and rng.random() < 0.8:
            item["history"] = {
                "done_by_self": rng.random() < 0.6,
                "lead_time": rng.choice([5, 5000]),
                "events": rng.randint(1, 5),
            }
        items.append(item)
    design = {"status": rng.choice(["agreed", "draft", "superseded"]),
              "owner": rng.choice(PEOPLE)}
    decision = None
    if rng.random() < 0.7:
        decision = {"deadline": rng.choice(DEADLINES), "owner": rng.choice(PEOPLE),
                    "version": "MOSS-DEC-270001@v2", "drift": rng.random() < 0.2}
    return {"items": items, "design": design, "decision": decision}


# ── oracle：按文档规则独立实现（不 import 被测函数）──────────────────────────

def oracle(sc: dict) -> set[tuple[str, str]]:
    expected: set[tuple[str, str]] = set()
    by_id = {it["id"]: it for it in sc["items"]}
    des = sc["design"]
    dec = sc["decision"]
    for it in sc["items"]:
        iid, st = it["id"], it["status"]
        done = st == "done"
        closed = st in ("done", "cancelled")
        # dependency_signals：done 且某依赖缺失或未 done
        if done and any((d not in by_id) or (by_id[d]["status"] != "done") for d in it["depends_on"]):
            expected.add((iid, "DEPENDENCY_VIOLATION"))
        # deadline_signals：有 due_on 且未关闭且 today > due_on
        if it["due_on"] and not closed and TODAY > it["due_on"]:
            expected.add((iid, "DEADLINE_BREACH"))
        # history signals
        h = it["history"]
        if done and h and h["events"] > 0:
            types = [e["type"] for e in it["evidence"]]
            self_shape = (not types) or all(t == "manual_check" for t in types)
            if h["done_by_self"] and self_shape:
                expected.add((iid, "FALSE_COMPLETION"))
                if h["lead_time"] < 300:
                    expected.add((iid, "EXECUTION_DEVIATION"))
        # binding signals（决策绑定到每个 item）
        if dec:
            if dec["drift"]:
                expected.add((iid, "BASELINE_DEFICIENT"))
            chain = {dec["owner"]}
            if des["status"] in ("agreed", "decided", "superseded"):   # 过了拍板门的 design owner 才是受托人
                chain.add(des["owner"])
            if it["accountable_human"] and it["accountable_human"] not in chain:
                expected.add((iid, "AUTHORIZATION_GAP"))
            if dec["deadline"]:
                if not closed and TODAY > dec["deadline"]:
                    expected.add((iid, "DEADLINE_BREACH"))
                if it["due_on"] and it["due_on"] > dec["deadline"]:
                    expected.add((iid, "CONSTRAINT_VIOLATION"))
    return expected


# ── 被测：解码 → 内存快照 → MoDou 检查函数 ────────────────────────────────────

def to_yaml_item(it: dict) -> dict:
    return {"schema_version": 2, "id": it["id"], "type": "task", "title": f"任务 {it['id']}",
            "system": "svc", "assignee": it["assignee"], "accountable_human": it["accountable_human"],
            "status": it["status"], "revision": 1, "due_on": it["due_on"] or None,
            "depends_on": it["depends_on"], "evidence": it["evidence"]}


def detect(sc: dict) -> set[tuple[str, str]]:
    work = {it["id"]: _parse_work_item(f"work/{it['id']}.yaml", to_yaml_item(it)) for it in sc["items"]}
    snap = BoardSnapshot(board_dir=Path("."), rev="HEAD", work_items=work)
    des = sc["design"]
    snap.designs = {"order-api": DesignRecord(topic="order-api", path="p", status=des["status"],
                                              owner=des["owner"], related_items=list(work))}
    dec = sc["decision"]
    binding = None
    if dec:
        from asr.assurance.decision_model import DecisionRecord
        rec = DecisionRecord(decision_id="270001", version="MOSS-DEC-270001@v2", deadline=dec["deadline"],
                             owner=dec["owner"])
        bound = "MOSS-DEC-270001@v1" if dec["drift"] else rec.version
        binding = B.DecisionBinding(subject="order-api", decision_id="270001", version=bound, decision=rec)
    found: set[tuple[str, str]] = set()
    for iid, item in work.items():
        for s in C.dependency_signals(item, snap):
            found.add((iid, s.code))
        for s in C.deadline_signals(item, today=TODAY):
            found.add((iid, s.code))
        h = sc["items"][int(iid[2:]) - 1]["history"]
        if h:
            hist = ItemHistory(item_id=iid, done_by=item.assignee if h["done_by_self"] else "someone-else",
                               done_by_self=h["done_by_self"], lead_time_seconds=h["lead_time"],
                               activity_events=h["events"])
            for s in C.item_history_signals(item, hist):
                found.add((iid, s.code))
        if binding:
            from asr.assurance.pipeline import _recorded_design_owners  # 生产的记录链助手，不手搓
            for s in B.binding_signals(binding, item=item, design_status=des["status"], today=TODAY,
                                       design_owners=_recorded_design_owners(snap, iid)):
                found.add((iid, s.code))
    return found


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("n", nargs="?", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=20270102)
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    tp = fn = fp = 0
    crashes = 0
    findings: list[str] = []
    per_code: dict[str, dict[str, int]] = {}
    for k in range(a.n):
        sc = gen(rng)
        exp = oracle(sc)
        try:
            got = detect(sc)
        except Exception:
            crashes += 1
            if len(findings) < 20:
                findings.append(f"CRASH #{k}: {traceback.format_exc().splitlines()[-1]} | {json.dumps(sc, ensure_ascii=False)[:300]}")
            continue
        for e in exp:
            code = e[1]
            per_code.setdefault(code, {"tp": 0, "fn": 0, "fp": 0})
            if e in got:
                tp += 1
                per_code[code]["tp"] += 1
            else:
                fn += 1
                per_code[code]["fn"] += 1
                if len(findings) < 20:
                    findings.append(f"MISS #{k}: {e} | {json.dumps(sc, ensure_ascii=False)[:300]}")
        for g in got:
            if g not in exp:
                fp += 1
                per_code.setdefault(g[1], {"tp": 0, "fn": 0, "fp": 0})["fp"] += 1
                if len(findings) < 20:
                    findings.append(f"FALSE #{k}: {g} | {json.dumps(sc, ensure_ascii=False)[:300]}")
    print(f"scenarios={a.n}  tp={tp}  fn={fn}  fp={fp}  crashes={crashes}")
    for code, d in sorted(per_code.items()):
        p = d["tp"] / (d["tp"] + d["fp"]) if d["tp"] + d["fp"] else 0
        r = d["tp"] / (d["tp"] + d["fn"]) if d["tp"] + d["fn"] else 0
        print(f"  {code:22s} tp={d['tp']:5d} fn={d['fn']:4d} fp={d['fp']:4d}  P={p:.3f} R={r:.3f}")
    for f in findings:
        print(f)
    return 0 if (fn == 0 and fp == 0 and crashes == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
