#!/usr/bin/env python3
"""Assemble video/speclock-demo-nocaps-4k.mp4 (3840x2160, 30 fps, music bed ducked under the voice) from video/shots/*.png and video/audio/S*.mp3.

Each scene's voice is split over its shots in proportion to the voice-over characters each shot covers
(SHOTS below maps shot -> VO.txt line numbers within the scene). The thumbnail is frame 0 for THUMB s,
and every scene ends with GAP s of silence on its last shot. Loudness: two-pass loudnorm to -14 LUFS.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

V = Path(__file__).resolve().parent
SH, AU, TMP = V / "shots", V / "audio", V / "run" / "film"
THUMB, GAP, FPS = 1.0, 0.3, 30
TEMPO = 1.06  # voice speed-up so the film fits 4:40

# scene -> [(shot, [VO line numbers within the scene, 1-based])]
SHOTS = {
    0: [("S0a", [1, 2])],
    1: [("S1a", [1, 2])],
    2: [("S2a", [1, 2, 3])],
    3: [("RUN1", [1, 2, 3])],
    4: [("RUN2", [1, 2, 3])],
    5: [("S5a", [1, 2, 3])],
    6: [("S6a", [1, 2, 3])],
    7: [("S7a", [1]), ("S7b", [2, 3])],
    8: [("S8a", [1, 2]), ("S8b", [3]), ("S8c", [4])],
    9: [("S9a", [1, 2]), ("S9b", [3])],
    10: [("S10a", [1, 2]), ("S10b", [3])],
    11: [("S11a", [1, 2, 3, 4]), ("S11b", [5, 6])],
    12: [("S12a", [1, 2, 3])],
}
RUNWEBM = V / "run" / "real-run.webm"
QUIET_DB = -19  # W46C bed was -9 dB; this is about 10 dB lower (bed-quiet.wav is 0.6 dB hotter than the old bed)


def run(*cmd: str) -> str:
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stderr


def dur(p: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                         check=True, capture_output=True, text=True).stdout
    return float(out)


def vo_lines() -> dict[int, list[str]]:
    scenes: dict[int, list[str]] = {}
    cur = None
    for line in (V / "VO.txt").read_text().splitlines():
        m = re.match(r"## S(\d+)", line)
        if m:
            cur = int(m.group(1)); scenes[cur] = []
        elif line.strip() and cur is not None:
            scenes[cur].append(line.strip())
    return scenes


def main() -> None:
    TMP.mkdir(parents=True, exist_ok=True)
    lines = vo_lines()
    plan = [("thumb", THUMB)]
    audio = [("silence", THUMB)]
    for s, shots in SHOTS.items():
        used = sorted(n for _, ns in shots for n in ns)
        assert used == list(range(1, len(lines[s]) + 1)), f"S{s}: lines {used} vs {len(lines[s])}"
        a = AU / f"S{s}.mp3"
        total = dur(a) / TEMPO
        chars = [sum(len(lines[s][n - 1]) for n in ns) for _, ns in shots]
        for i, (shot, _) in enumerate(shots):
            d = total * chars[i] / sum(chars) + (GAP if i == len(shots) - 1 else 0)
            plan.append((shot, d))
        audio += [(str(a), total), ("silence", GAP)]

    # video: one 1080p clip per shot, frame-exact, then concat
    clips = []
    t = 0.0
    for i, (shot, d) in enumerate(plan):
        n = round((t + d) * FPS) - round(t * FPS)
        t += d
        out = TMP / f"v{i:02d}-{shot}.mp4"
        if shot.startswith("RUN"):
            # the real recording, split over scenes 3 and 4 in proportion to their length, sped up to fit, chip on top
            d3, d4 = (d for sh, d in plan if sh in ("RUN1", "RUN2"))
            full = dur(RUNWEBM)
            seg = full * d3 / (d3 + d4)
            a0, a1 = (0.0, seg) if shot == "RUN1" else (seg, full)
            run("ffmpeg", "-y", "-ss", f"{a0:.3f}", "-t", f"{a1 - a0:.3f}", "-i", str(RUNWEBM), "-loop", "1", "-i", str(SH / "chip.png"),
                "-filter_complex", f"[0:v]setpts=(PTS-STARTPTS)*{d / (a1 - a0):.5f},fps={FPS},scale=3840:2160:flags=lanczos,format=yuv420p[b];"
                "[b][1:v]overlay=0:0:format=auto,format=yuv420p[o]", "-map", "[o]", "-frames:v", str(n), "-c:v", "libx264",
                "-crf", "14", "-preset", "medium", "-r", str(FPS), str(out))
            clips.append(out)
            continue
        run("ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(SH / f"{shot}.png"), "-frames:v", str(n),
            "-vf", "scale=3840:2160:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-profile:v", "high",
            "-crf", "14", "-preset", "medium", "-tune", "stillimage", "-r", str(FPS), str(out))
        clips.append(out)
    (TMP / "v.txt").write_text("".join(f"file '{c}'\n" for c in clips))
    run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(TMP / "v.txt"), "-c", "copy", str(TMP / "video.mp4"))

    # audio: wav segments (48 kHz mono) with silence gaps, concat, two-pass loudnorm to -14 LUFS
    segs = []
    for i, (src, d) in enumerate(audio):
        out = TMP / f"a{i:02d}.wav"
        if src == "silence":
            run("ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{d:.3f}", str(out))
        else:
            run("ffmpeg", "-y", "-i", src, "-af", f"atempo={TEMPO}", "-ar", "48000", "-ac", "1", str(out))
        segs.append(out)
    (TMP / "a.txt").write_text("".join(f"file '{c}'\n" for c in segs))
    run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(TMP / "a.txt"), "-c", "copy", str(TMP / "voice.wav"))
    bed = V / "music/bed-quiet.wav"
    ln = "loudnorm=I=-14:TP=-1.5:LRA=11"
    for name, with_bed in (("speclock-demo-nocaps-4k.mp4", True), ("speclock-demo-voiceonly-nocaps-4k.mp4", False)):
        mix = TMP / "voice.wav"
        if with_bed:
            # bed -> ducked by the voice (sidechain), then summed; voice stays on top
            mix = TMP / "mix.wav"
            run("ffmpeg", "-y", "-i", str(TMP / "voice.wav"), "-i", str(bed), "-filter_complex",
                "[0:a]aresample=48000,asplit=2[v][sc];[1:a]aresample=48000,aformat=channel_layouts=mono,"
                f"volume={QUIET_DB}dB,afade=t=in:d=2[m];[m][sc]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=600:makeup=1[d];"
                "[v][d]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "1", str(mix))
        err = run("ffmpeg", "-i", str(mix), "-af", ln + ":print_format=json", "-f", "null", "-")
        m = json.loads(err[err.rindex("{"):err.rindex("}") + 1])
        ln2 = (f"{ln}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
               f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
        out = V / name
        run("ffmpeg", "-y", "-i", str(TMP / "video.mp4"), "-i", str(mix), "-af", ln2 + ",aresample=48000",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-shortest", "-movflags", "+faststart", str(out))
        print(f"{out.name}: {dur(out):.2f} s, {len(plan)} shots")
    (TMP / "plan.json").write_text(json.dumps(plan, indent=1))


if __name__ == "__main__":
    main()
