---
name: tiktok-series-batch
description: Produce batches of retention-optimised 3D TikTok videos in the "variable series" format (same setup replayed 4-5 times with one escalating parameter - "0% → 100% MOU ???", "1 KG → 1 TONNE ???" - and an extreme payoff at the end). Use for "fais 3 vidéos", "lot de vidéos TikTok", "vidéos dans ce style", "série 0% à 100%", the every-3-days scheduled batch, or any request to keep viewers watching until the end.
---

# Variable-series batches (CLAUDE 3D TIKTOK STUDIO)

Engine: `$STUDIO_HOME/lib/series.py` · batch runner: `$STUDIO_HOME/scripts/make_batch.sh` ·
concepts: `3d-tiktok-studio/series/*.py` · idea bank + rules: `series/IDEAS.md` · history: `series/log.json`.

## Why it retains viewers
One setup, one escalating number in a huge label, hard cuts every ~4 s: the viewer predicts the next
result and stays for the last, most extreme one (red label with "???"). The action starts in the first
0.5 s. Videos are 16-20 s - TikTok replays them, which counts as watch time.

## Make a batch of 3
1. Read `series/log.json` and `series/IDEAS.md`; pick 3 unused ideas with **different solvers/sets**
   (e.g. one soft body, one rigid body, one cloth/gravity) and different background colours.
2. Write each concept as `3d-tiktok-studio/series/<slug>.py` (copy the structure of `softness.py`,
   `weight.py`, `gravity.py`): `TITLE`, `SEGMENT_SECONDS = 4.0`, `VARIANTS` (4-5, last has
   `"payoff": True` and a label ending in `???`), `CAPTION`, `HASHTAGS`, `build(v, seconds, fps)` returning
   `{"hero": obj}`. French labels, CAPITALS, ≤ 14 characters.
3. Copy to `$STUDIO_HOME/series/` and check the escalation:
   `studio run $STUDIO_HOME/lib/series.py -- --concept $STUDIO_HOME/series/<slug>.py --sim-only`
   Read the per-variant `track` / `hits`. Every variant must differ visibly from the previous one
   (height, width, displaced objects...). Add your own metric in a scratch script when needed (see the
   tower test: count planks moved > 0.1 m). Tune until it is monotonic; the payoff must be extreme. The **final shape/state** must change
   between variants (not only fall speed or timing) - a single frame of each variant must tell them apart.
4. Look-dev: `--only 0,4 --stills 1 --quality tiktok --pct 50`, open the PNGs, fix framing (hero centred,
   nothing important in the top 18 % where the label sits or the bottom 20 %).
5. Render all: `nohup bash $STUDIO_HOME/scripts/make_batch.sh $STUDIO_HOME/renders/<batch> c1.py c2.py c3.py
   > $STUDIO_HOME/logs/<batch>.log 2>&1 &` (~5-8 s per 540×960 frame on 4 CPU cores, ≈ 1 h per video;
   output upscaled to 1080×1920 H.264 30 fps with synthesised impact SFX). Wait with a background
   `until` loop on the log, never by sleeping in the foreground.
6. QA each video: `studio edit probe` → `"tiktok_ok": true`; open `sheet.jpg`; check every segment shows its
   label. To fix labels/cut without re-rendering: `studio run $STUDIO_HOME/lib/series.py -- --concept <c.py> --out <dir> --reedit 1`.
7. Deliver: send each MP4 + `cover.jpg` with SendUserFile, and give the caption/hashtags from `post.txt`.
   Append the 3 concepts to `series/log.json`, tick them `[x]` in IDEAS.md, add 3 fresh ideas to the bank,
   commit the concept files + log (never the MP4s) and push.

## Posting advice to give the user
- Post one video per day (3 per batch = one every day until the next batch), 18h-21h local time.
- Add a trending sound in the TikTok app (keeps our SFX underneath at low volume) - trending audio boosts
  reach more than any synthesised track.
- Caption = a question that makes people guess ("Jusqu'à quel point… ?"); pin a comment asking which
  variant they predicted.
- Never repost the same concept; reuse a winning concept with a new set/material after ~2 weeks.
