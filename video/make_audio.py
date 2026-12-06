#!/usr/bin/env python3
"""Split VO.txt into scenes and voice each scene (voice from VOICE-PICK.txt, else sample 1 Daniel)."""
import re, subprocess, sys
from pathlib import Path
V = Path(__file__).resolve().parent
VOICES = {"1": "onwK4e9ZLuTAKqWW03F9", "2": "Xb7hH8MSUJpSbSDYk0k2", "3": "uxToP8OfBP80bpiDZefg"}
pick = (V / "VOICE-PICK.txt").read_text().strip()[:1] if (V / "VOICE-PICK.txt").exists() else "1"
voice = VOICES.get(pick, VOICES["1"])
scenes = []
for block in (V / "VO.txt").read_text().strip().split("\n\n"):
    lines = block.strip().splitlines()
    sid = lines[0].split()[1]
    scenes.append((sid, " ".join(lines[1:])))
(V / "vo-lines.txt").write_text("\n".join(l for b in (V / "VO.txt").read_text().split("\n\n")
                                         for l in b.strip().splitlines()[1:]) + "\n")
out = V / "audio"; out.mkdir(exist_ok=True)
for sid, text in scenes:
    f = out / f"{sid}.mp3"
    if f.exists() and "--force" not in sys.argv:
        continue
    subprocess.run(["eleven", "tts", text, "--out", str(f), "--voice", voice,
                    "--model", "eleven_multilingual_v2"], check=True)
    print(sid, "ok", flush=True)
print("voice", pick)
