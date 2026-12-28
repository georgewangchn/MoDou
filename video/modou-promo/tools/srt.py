#!/usr/bin/env python3
"""从 narration_timing.json 导出外挂中文字幕 SRT。"""
import json, os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMING = json.load(open(os.path.join(HERE, "audio", "narration_timing.json")))

def ts(sec):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

out = []
i = 0
for sc in TIMING["scenes"]:
    for cap, ln in zip(sc["caps"], sc["lines"]):
        i += 1
        text = ln["text"].replace("test_pass_rate", "test pass rate")
        out.append(f"{i}\n{ts(cap['t0'])} --> {ts(cap['t1'])}\n{text}\n")

path = os.path.join(HERE, "subtitles", "zh-CN.srt")
open(path, "w").write("\n".join(out))
print(f"wrote {path} ({i} cues)")
