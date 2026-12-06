#!/usr/bin/env python3
"""Record the real MCP client session (ttyd terminal page) as 4K screen video: video/run/real-run.webm."""
import json, socket, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "video/run"
dark = json.load(open(ROOT / "deck/BRAND.lock"))["dark"]
theme = {"background": dark["bg"], "foreground": dark["ink"], "cursor": dark["highlight"], "black": dark["bg"],
         "green": dark["success"], "red": dark["error"], "yellow": dark["warn"], "blue": dark["accent"], "white": dark["ink"],
         "brightBlack": dark["muted"], "selectionBackground": dark["tint"]}
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
srv = subprocess.Popen(["ttyd", "-i", "127.0.0.1", "-p", str(port), "-W", "-t", "fontSize=40", "-t", "fontFamily=Geist Mono, Menlo, monospace",
                        "-t", f"theme={json.dumps(theme)}", "-t", "cursorBlink=false", "-t", "rendererType=dom", "bash", str(ROOT / "video/run_live.sh")])
time.sleep(1.5)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome")
        ctx = br.new_context(viewport={"width": 3840, "height": 2160}, record_video_dir=str(RUN / "rec"), record_video_size={"width": 3840, "height": 2160})
        pg = ctx.new_page(); pg.goto(f"http://127.0.0.1:{port}")
        pg.wait_for_function("document.body.innerText.includes('[run finished]')", timeout=900_000)
        time.sleep(4)
        vid = pg.video; ctx.close(); vid.save_as(str(RUN / "real-run.webm")); br.close()
finally:
    srv.terminate()
print("saved", RUN / "real-run.webm")
