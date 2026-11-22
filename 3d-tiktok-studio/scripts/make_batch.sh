#!/usr/bin/env bash
# Render a batch of variable-series TikTok videos sequentially (resumable: rendered frames are kept).
#   bash make_batch.sh OUT_DIR concept1.py concept2.py ...
# Each video -> OUT_DIR/<concept>/<concept>_tiktok_1080x1920.mp4 (+ cover.jpg, sheet.jpg, post.txt)
STUDIO_HOME="${STUDIO_HOME:-$HOME/3d-studio}"
OUT="$1"; shift
mkdir -p "$OUT" "$STUDIO_HOME/logs"
for c in "$@"; do
  name=$(basename "$c" .py)
  echo "[batch] $(date -u +%H:%M) start $name"
  "$STUDIO_HOME/bin/studio" run "$STUDIO_HOME/lib/series.py" -- --concept "$c" --quality tiktok --pct 50 \
    --out "$OUT/$name" > "$STUDIO_HOME/logs/series_$name.log" 2>&1
  if ls "$OUT/$name/"*_tiktok_1080x1920.mp4 >/dev/null 2>&1; then echo "[batch] $(date -u +%H:%M) done $name"
  else echo "[batch] $(date -u +%H:%M) FAILED $name (see logs/series_$name.log)"; fi
done
echo "[batch] finished"
