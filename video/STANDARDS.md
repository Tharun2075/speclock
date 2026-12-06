# House video standards (from the owner-approved videos), Off-Hours Ledger v2
Sources: DP = contests/deck-pixels/build/video2 (demo-v5-4k.mp4, owner "I love everything"); RTG = contests/agentware-72-hour-hackathon/video (redtogreen-demo-4k.mp4); SNAP = contests/reactive-omni-buildathon/video (snapline-demo.mp4, "logo on close"); HSK = contests/hsk-chain-horizon-hackathon-seoul/build/video-style; R = ~/.workflow/rules/. All under ~/.workflow/scratch/.

## Captions
C1 Captions burned by `house-captions` as the LAST step, never drawn by hand. (R/demo-video.md caption-style-owner; RTG CAPTION-STYLE.md)
C2 2-4 words on screen per caption, grouped sentence-first, one caption at a time. (RTG CAPTION-STYLE.md; R/video.md)
C3 Boxless Inter 900, size 0.0537 x height, centred, baseline band y 900-1040 of 1080 (lower ~10%). (HSK CAPTION-STYLE.md; house-captions)
C4 Spoken word lit in the BRAND.lock dark accent; other words dark ink; dark-bg outline + soft shadow. (RTG CAPTION-STYLE.md; house-captions brand_colours)
C5 Caption text = the spoken script word for word (numbers as words); trailing , . ; : stripped. (R/demo-video.md caption-script-spoken)
C6 Captions never sit on UI text: the caption band is empty stage, not product pixels. (HSK V2-LAYOUT.md; rehearsal report hook issue)
C7 Clean (caption-free) source kept beside the captioned file. (R/demo-video.md caption-free-source)
## Voice and audio
V1 Voice = owner-picked ElevenLabs voice (here Daniel onwK4e9ZLuTAKqWW03F9, eleven_multilingual_v2), one file per line. (R/demo-video.md voice-owner-picks; DP tools/voice_el.py)
V2 No "AI voice" credit on screen. (owner rule; DP/RTG/SNAP show none)
V3 Quiet own-render music bed (ACE-Step 1.5, MIT) ducked under the voice by sidechain, no drops; provenance in CREDITS.md. (RTG edit/music/SOURCE.md, out/CREDITS.md; DP CREDITS.md)
V4 Loudness -14 LUFS integrated, AAC 48 kHz. (DP check.py; brief)
V5 Transcript check: whisper of the final audio matches the script (pronunciation, no dropped words). (DP check.py; R/video.md)
## Story
S1 Opens straight on a hook line over real footage in the first 3 s, no slow intro. (RTG 0:00 "Two a.m."; DP 0:00; SNAP 0:00)
S2 Arc: hook -> why/problem -> who is hurt -> what it is -> how it works (proof shots) -> results -> who uses it -> close. (RTG STORY.md; SNAP CHAPTERS.md; E/demo/STORY.md)
S3 One honest-limit line (what is backfilled or not yet proven). (SNAP CHAPTERS.md honest-limit beat)
S4 Every spoken number equals the number on screen in that shot. (rehearsal report; R/BEST-ENTRY.md)
S5 Length 2:00-3:00 (approved: 2:36, 2:56, 2:55). (SNAP, RTG, DP ffprobe)
## Picture
P1 4K master 3840x2160 + 1080p copy; H.264 High yuv420p 30 fps; page captures at DPR >= 2, never upscaled 1x. (R/demo-video.md capture-4k; HSK V3-SHOT-RULES.md)
P2 Full-bleed: the product fills the whole 16:9 frame edge to edge. No dark/coloured stage, border, window frame or letterbox around a screen recording; it makes the screen look smaller than it is. Frame (crop/zoom the capture) so the caption band y 900-1040 falls on the page's own empty background. (owner review of OHL v2, 2026-12-01)
P3 Whole components only, >= 24 px margin, no half boxes. (HSK V3-SHOT-RULES.md; R/BEST-ENTRY.md SHOTS)
P4 No visible scrolling: still holds with an optional 3-5% push-in, then cut or crossfade. (HSK V3-SHOT-RULES.md)
P5 No focus rings, placeholders, "coming soon", cursors parked on content. (HSK V2-LAYOUT.md; rehearsal item 9)
P6 Colours only from BRAND.lock (stage, rings, cards, text). (R/brand rule; RTG thumbs.py "colours from lock only")
P7 Terminal/JSON shots cropped tight to the text lines and readable at phone size. (HSK REVIEW-v2.md)
## Logo, close, thumbnail
L1 Logo on close: close card = logo mark + product name + one-line tagline (+ repo URL + MIT), logo motion under 2 s. (SNAP close card 2:30; RTG closing card)
L2 Logo badge on every shot, big enough to see on a phone: logo tile >= 96 px tall at 1080p (>= 192 px at 4K) plus the product name >= 32 px, in a corner the framing keeps empty, never over UI text. A tiny corner wordmark fails. (owner review of OHL v2, 2026-12-01)
L3 Disclaimer card held >= 3 s at the very end (finance entry). (E/demo/STORY.md beat 8)
L4 When the logo tile's own background matches the page background, the tile vanishes and only the small mark reads: put the badge on a contrasting surface tile (#FFFFFF + line border) and measure the MARK, not the tile. (OHL v3 build, 2026-12-01)
T1 Thumbnail PNG 1280x720 + 3840x2160 master, same picture. (RTG brand/thumbnail-1280.png, thumbnail-4k.png)
T2 Thumbnail = logo mark + short headline (<= 6 words) in Inter 900 with accent word, BRAND.lock colours only, readable at phone size. (RTG brand/tools/thumbs.py)
P8 Readable text: every shot frames only the component being voiced; body text >= 22 px tall at 1080p (>= 44 px at 4K); no half-empty frames. (chair review of OHL v2, 2026-12-01)
P9 Every frame is true 4K: title, close and disclaimer cards are rendered natively at 3840x2160 (HTML/SVG at 4K), never a 1080p card scaled up. Check: crop the 4K last frame at 100% and read text edges. (owner review of OHL v2, 2026-12-01)
P10 To reach P8 on web UI, re-capture at a narrow viewport (~1000 CSS px) and DPR 6, clip to the union of the voiced component's DOM boxes, and cap the scaled shot at 85% of frame width; zooming a full-page DPR-2..4 capture runs out of pixels. (OHL v3 build, 2026-12-01)
T3 First frame = thumbnail: the video opens on the thumbnail picture (large logo + product name + hook) for 1-1.5 s while the hook line starts, then cuts to footage. The thumbnail leads with the brand: logo and product name are the largest things on it, the hook line second. (owner review of OHL v2, 2026-12-01)
## Files
F1 Build is a script (voice -> words -> edit -> check) with SHOTLIST.md (middle frame checked per shot) and CREDITS.md. (DP build-v5.sh; HSK V3-SHOT-RULES.md)

P11 Capture from the live page or a freshly pulled copy; no stale/warning chips or old timestamps on screen. (chair review of OHL v3, 2026-12-01)
