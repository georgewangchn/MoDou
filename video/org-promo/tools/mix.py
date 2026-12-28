#!/usr/bin/env python3
"""按 narration_timing.json 把逐句 mp3 定位拼成整条 narration.wav / narration.mp3。"""
import json, os, subprocess

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMING = json.load(open(os.path.join(HERE, "audio", "narration_timing.json")))
OUT_WAV = os.path.join(HERE, "audio", "narration.wav")

total = TIMING["total"]
inputs, filters, labels = [], [], []
for i, sc in enumerate(TIMING["scenes"]):
    for j, ln in enumerate(sc["lines"]):
        inputs += ["-i", os.path.join(HERE, ln["file"])]
        ms = int(round(ln["t0"] * 1000))
        filters.append(f"[{len(labels)}]adelay={ms}|{ms}[a{len(labels)}]")
        labels.append(f"[a{len(labels)}]")

fc = ";".join(filters) + ";" + "".join(labels) + \
     f"amix=inputs={len(labels)}:normalize=0,apad=whole_dur={total}[out]"

subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs,
                "-filter_complex", fc, "-map", "[out]",
                "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", OUT_WAV], check=True)

mp3 = os.path.join(HERE, "audio", "narration.mp3")
subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", OUT_WAV,
                "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-codec:a", "libmp3lame", "-b:a", "160k", mp3], check=True)
d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=nw=1:nk=1", OUT_WAV], capture_output=True, text=True).stdout
print(f"narration.wav {float(d):.2f}s  -> narration.mp3")
