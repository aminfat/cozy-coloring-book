---
name: tiktok-edit-export
description: Automated editing and TikTok export with FFmpeg via the studio's tiktok_edit tool - encode Blender frames to vertical 9:16 1080x1920 MP4 H.264 at 30 or 60 fps, perfect loops (ping-pong), slow motion with motion interpolation, multi-clip montage with transitions, text overlays, audio/SFX, probe and contact-sheet QA. Use for "montage automatisé", "export TikTok", "MP4", "FFmpeg", "9:16", "1080x1920", "60 fps", "ajoute de la musique", "ajoute un texte", "ralenti".
---

# Edit & export for TikTok

Tool: `studio edit <cmd>` (= `python3 $STUDIO_HOME/lib/tiktok_edit.py <cmd>`; no Blender needed).
Every output is **H.264 High 4.2, yuv420p, 1080×1920, CRF 17, +faststart** (+ AAC 192 kHz if audio).

| Task | Command |
|---|---|
| Frames → MP4 | `studio encode renders/x/frames out.mp4 --fps 30` |
| Seamless loop (forward+reverse) | `studio encode frames out.mp4 --loop pingpong` |
| Repeat a clip N times | `studio encode frames out.mp4 --loop repeat:3` |
| 2× slow motion with interpolation | `studio encode frames out.mp4 --slowmo 2 --interp` or `studio edit speed in.mp4 out.mp4 --factor 0.5 --interp` |
| Montage with transitions | `studio edit concat out.mp4 a.mp4 b.mp4 c.mp4 --xfade 0.4 --transition fade` (also slideup, circleopen, wipeleft, smoothup, dissolve) |
| Text / hook caption | `studio edit text in.mp4 out.mp4 --text "Ça passe ?" --y 0.12 --size 80 --start 0 --end 2` |
| Music / SFX | `studio edit audio in.mp4 sound.wav out.mp4 --volume 0.8` (trimmed to the video, 0.6 s fade-out) |
| Check specs | `studio edit probe out.mp4` → must print `"tiktok_ok": true` |
| Thumbnail / cover | `studio edit thumb out.mp4 cover.jpg --t 1.2` |
| Visual QA | `studio edit sheet out.mp4 sheet.jpg --n 12` → open it with Read |

## TikTok delivery spec
- 9:16, 1080×1920, 30 fps (default) or 60 fps for very fast motion (render at 60, `--fps 60`).
- 7-15 s performs best for satisfying clips; loops replay automatically - a seamless loop boosts watch time.
- Text: inside the safe area (y between 0.10 and 0.75 of the height), large (≥ 64 px), short, one idea.
- Sound: use only audio the user owns or provides, or synthesise it. Contact frames from the sim tracks
  give exact SFX timestamps (frame / fps). Optional: the ElevenLabs connector can generate a voice-over
  (uses the user's credits - ask first).

## Rules
- Never re-encode an MP4 more than needed: edit from frames when possible (quality).
- Odd sizes, other aspect ratios and 4K sources are scaled/cropped to exactly 1080×1920 by the tool.
- After any edit: `probe` + `sheet`, look at the sheet, then deliver.
- Talking-head / real footage editing (cuts, captions, reframing): use the vendor `reel-editor` skill;
  analysing a reference video: `watch-video`. Remotion/HTML motion graphics: `motion-video`,
  `motionmaxxing`, `cinetic`.
