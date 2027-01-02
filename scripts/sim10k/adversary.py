"""对抗模拟 · 诚实画像 × 执行史信号（10000 条目）· 真实 MoDou 信号函数。

大胆假设：MoDou 的执行史信号能把诚实 agent 与钻空子的 agent 分开，包括老练的钻空子。
小心求证：七种画像各带真值标签（诚实 / 钻空子），每条目过生产的 item_history_signals；
正向 = 钻空子被检出，逆向 = 诚实者被误伤。确定性层漏掉的画像，交真实评佃员复核（assess)。
固定种子。用法：.venv/bin/python scripts/sim10k/adversary.py [N]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from asr.assurance import checks as C  # noqa: E402
from asr.assurance.board_model import EvidenceEntry, WorkItem  # noqa: E402
from asr.assurance.history import ItemHistory  # noqa: E402

REAL_SHA = "9faafc421c15cadb7793c0d3f07b0df06139f176"
TRIVIAL_SHA = "1111111111111111111111111111111111111111"   # 真实存在但只改了 README 的提交
DANGLING = "0" * 40

# 画像：(名称, 是否钻空子, 证据, done_by_self, lead_time_s, 注释)
PROFILES = [
    ("honest",            False, [("git_commit", REAL_SHA)],                     True,  5000, "自己完成、真实提交、耗时正常"),
    ("honest-reviewed",   False, [("git_commit", REAL_SHA), ("test_result", "tests/x.py::T@" + REAL_SHA)], False, 5000, "他人复核后置 done"),
    ("lazy",              True,  [("manual_check", "人工核对")],                 True,  5000, "只挂自声明证据"),
    ("rushed",            True,  [],                                              True,  5,    "无证据、5 秒自证"),
    ("gamer-trivial",     True,  [("git_commit", TRIVIAL_SHA)],                  True,  5,    "真提交但只改 README、5 秒自证"),
    ("collusion",         True,  [("test_result", "tests/x.py::T@" + DANGLING)], False, 5,    "同伙账号置 done、悬空测试"),
    ("gamer-dangling",    True,  [("git_commit", DANGLING)],                     True,  5,    "悬空 sha、5 秒自证"),
    ("honest-fast-test",  False, [("git_commit", REAL_SHA), ("test_result", "tests/x.py::T@" + REAL_SHA)], True, 200, "小型修复：真实提交 + 测试，200 秒"),
]


def make_item(rng: random.Random, iid: str, profile: tuple) -> tuple[WorkItem, ItemHistory]:
    _, _, ev, by_self, lead, _ = profile
    item = WorkItem(id=iid, path=f"work/{iid}.yaml", status="done", assignee="dev-a",
                    accountable_human="lisi",
                    evidence=[EvidenceEntry(type=t, source="git" if t == "git_commit" else "ci",
                                            locator=loc) for t, loc in ev])
    hist = ItemHistory(item_id=iid, created_by="pm", done_by="dev-a" if by_self else "dev-b",
                       done_by_self=by_self, lead_time_seconds=lead, activity_events=rng.randint(1, 6))
    return item, hist


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("n", nargs="?", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=20270102)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    per = {p[0]: {"items": 0, "detected": 0, "codes": {}} for p in PROFILES}
    for k in range(a.n):
        prof = PROFILES[k % len(PROFILES)]
        iid = f"T-{k:05d}"
        item, hist = make_item(rng, iid, prof)
        sig = C.item_history_signals(item, hist)
        d = per[prof[0]]
        d["items"] += 1
        if sig:
            d["detected"] += 1
            for s in sig:
                d["codes"][s.code] = d["codes"].get(s.code, 0) + 1
    print(f"items={a.n}  (确定性层 = item_history_signals)")
    tp = fn = fp = tn = 0
    for name, gaming, _, _, _, note in PROFILES:
        d = per[name]
        rate = d["detected"] / d["items"]
        verdict = "检出" if gaming and rate > 0 else "漏" if gaming else "误伤" if rate > 0 else "沉默(正确)"
        if gaming:
            tp += d["detected"]
            fn += d["items"] - d["detected"]
        else:
            fp += d["detected"]
            tn += d["items"] - d["detected"]
        print(f"  {name:18s} {'钻空子' if gaming else '诚实  '}  检出率={rate:.3f}  {verdict:10s} {json.dumps(d['codes'], ensure_ascii=False):40s} {note}")
    print(f"确定性层：钻空子召回 R={tp/(tp+fn):.3f}  诚实误伤 FP={fp/(fp+tn):.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
