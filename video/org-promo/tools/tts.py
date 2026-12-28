#!/usr/bin/env python3
"""逐句 TTS -> audio/voice/，测量时长，生成 audio/narration_timing.json。

时间轴约定（与欧声片一致）：
  场景时长 = head + sum(line_i + gap) - gap + tail
  句 i 的全局起点 = scene_start + head + sum(dur_j + gap for j<i)
输出：
  audio/voice/sNN_lKK.mp3
  audio/narration_timing.json   {fps, scenes:[{id, start, duration, lines:[{t0,t1,file,text}]}], total}
"""
import asyncio, json, subprocess, sys, os
import edge_tts

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(HERE, "narration.json")
VOICE_DIR = os.path.join(HERE, "audio", "voice")
TIMING = os.path.join(HERE, "audio", "narration_timing.json")

def dur_of(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True, check=True).stdout.strip()
    return float(out)

async def synth(text, rate, out):
    if os.path.exists(out) and os.path.getsize(out) > 2000:
        return  # resume: keep existing
    for attempt in range(6):
        try:
            await edge_tts.Communicate(text, voice=VOICE, rate=rate).save(out)
            if os.path.getsize(out) > 2000:
                return
        except Exception:
            if attempt == 5:
                raise
            await asyncio.sleep(3 * (attempt + 1))

async def main():
    global VOICE
    cfg = json.load(open(SCRIPT))
    VOICE = cfg["voice"]
    rate = cfg.get("rate", "+0%")
    gap, head, tail = cfg["gap"], cfg["head"], cfg["tail"]
    os.makedirs(VOICE_DIR, exist_ok=True)

    scenes = []
    tasks = []
    for sc in cfg["scenes"]:
        for i, line in enumerate(sc["lines"]):
            f = os.path.join(VOICE_DIR, f"{sc['id']}_l{i+1:02d}.mp3")
            tasks.append((sc["id"], i, line, f, synth(line, rate, f)))
    await asyncio.gather(*(t[4] for t in tasks))

    # measure & lay out timeline
    t_global = 0.0
    scenes_out = []
    for sc in cfg["scenes"]:
        durs = [dur_of(os.path.join(VOICE_DIR, f"{sc['id']}_l{i+1:02d}.mp3"))
                for i in range(len(sc["lines"]))]
        duration = head + sum(d + gap for d in durs) - gap + tail
        lines = []
        t = t_global + head
        for i, d in enumerate(durs):
            lines.append({
                "t0": round(t, 3), "t1": round(t + d, 3),
                "file": f"audio/voice/{sc['id']}_l{i+1:02d}.mp3",
                "text": sc["lines"][i],
            })
            t += d + gap
        scenes_out.append({
            "id": sc["id"], "start": round(t_global, 3),
            "duration": round(duration, 3),
            "lines": lines,
            "caps": [],  # filled below
        })
        t_global += duration

    # caption windows: line t0-0.15 .. t1+0.35, clipped to scene
    for sc in scenes_out:
        for ln in sc["lines"]:
            sc["caps"].append({
                "t0": max(sc["start"], ln["t0"] - 0.15),
                "t1": min(sc["start"] + sc["duration"] - 0.25, ln["t1"] + 0.35),
            })

    total = round(t_global, 3)
    json.dump({"fps": 30, "total": total, "scenes": scenes_out},
              open(TIMING, "w"), ensure_ascii=False, indent=1)

    print(f"{'scene':6} {'start':>8} {'dur':>7}")
    for sc in scenes_out:
        print(f"{sc['id']:6} {sc['start']:8.2f} {sc['duration']:7.2f}")
    m, s = divmod(int(round(total)), 60)
    print(f"TOTAL {total:.2f}s  =  {m}:{s:02d}")

if __name__ == "__main__":
    asyncio.run(main())
