#!/usr/bin/env bash
# CLAUDE 3D TIKTOK STUDIO - health check. Exit code = number of failed checks.
STUDIO_HOME="${STUDIO_HOME:-$HOME/3d-studio}"
SKILLS_DIR="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
PY="$STUDIO_HOME/.venv/bin/python"
fail=0
ok()  { printf '  \033[32mPASS\033[0m %s\n' "$*"; }
ko()  { printf '  \033[31mFAIL\033[0m %s\n' "$*"; fail=$((fail+1)); }
note(){ printf '  \033[33mNOTE\033[0m %s\n' "$*"; }

echo "Skills ($SKILLS_DIR)"
for s in tiktok-3d-studio tiktok-physics tiktok-modeling-textures tiktok-camera-animation tiktok-render-optimize tiktok-edit-export; do
  [ -f "$SKILLS_DIR/$s/SKILL.md" ] && head -5 "$SKILLS_DIR/$s/SKILL.md" | grep -q "^name: $s" && ok "$s" || ko "$s missing/invalid"
done
n=$(grep -l "^name:" "$SKILLS_DIR"/*/SKILL.md 2>/dev/null | wc -l)
dups=$(grep -h "^name:" "$SKILLS_DIR"/*/SKILL.md 2>/dev/null | sort | uniq -d)
[ -z "$dups" ] && ok "$n skills, no duplicate names" || ko "duplicate skill names: $dups"

echo "Blender"
v=$(blender --version 2>/dev/null | head -1); [ -n "$v" ] && ok "blender CLI: $v" || ko "blender CLI"
out=$("$PY" - <<'EOF' 2>/dev/null
import bpy, addon_utils
addon_utils.enable("cycles", default_set=True)
sc = bpy.context.scene
ok = []
for e in ("CYCLES", "BLENDER_EEVEE", "BLENDER_WORKBENCH"):
    try:
        sc.render.engine = e; ok.append(e)
    except TypeError:
        pass
print("ENGINES", ok)
EOF
)
echo "$out" | grep -q CYCLES && ok "bpy + Cycles ($(echo "$out" | grep ENGINES | cut -c9-))" || ko "bpy/Cycles"

echo "Physics (headless bake)"
res=$(cd "$STUDIO_HOME" && "$PY" "$STUDIO_HOME/lib/run_scene.py" "$STUDIO_HOME/scripts/physics_check.py" 2>/dev/null | grep '^@@JSON@@' | cut -c9-)
if [ -n "$res" ]; then
  for k in rigid_body soft_body_pressure soft_body_classic cloth fluid wiggy_xpbd; do
    echo "$res" | python3 -c "import json,sys;d=json.load(sys.stdin)['$k'];print(d)" 2>/dev/null | grep -q "'ok': True" \
      && ok "$k: $(echo "$res" | python3 -c "import json,sys;print(json.load(sys.stdin)['$k']['detail'])")" \
      || ko "$k: $(echo "$res" | python3 -c "import json,sys;print(json.load(sys.stdin).get('$k'))" 2>/dev/null)"
  done
else ko "physics_check did not run"; fi

echo "FFmpeg"
command -v ffmpeg >/dev/null && ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libx264 && ok "$(ffmpeg -version | head -1 | cut -d' ' -f1-3) + libx264" || ko "ffmpeg/libx264"
tmp=$(mktemp -d); ffmpeg -loglevel error -f lavfi -i testsrc2=s=540x960:r=30:d=1 "$tmp/%05d.png" 2>/dev/null
for f in "$tmp"/*.png; do mv "$f" "$tmp/frame_$(basename "$f")"; done
python3 "$STUDIO_HOME/lib/tiktok_edit.py" encode "$tmp" "$tmp/t.mp4" --fps 30 >/dev/null 2>&1 && \
  python3 "$STUDIO_HOME/lib/tiktok_edit.py" probe "$tmp/t.mp4" 2>/dev/null | grep '"tiktok_ok": true' >/dev/null && ok "encode → 1080x1920 H.264 yuv420p" || ko "tiktok encode"
rm -rf "$tmp"

echo "MCP"
if command -v claude >/dev/null; then
  claude mcp get blender 2>/dev/null | grep -q "blender-mcp-launch" && ok "server 'blender' registered" || ko "server 'blender' not registered"
fi
r=$(STUDIO_HOME="$STUDIO_HOME" python3 "$STUDIO_HOME/scripts/mcp_check.py" 2>&1 | tail -1)
echo "$r" | grep -q '^OK' && ok "$r" || ko "MCP round-trip: $r"

echo "Environment notes"
curl -s -o /dev/null -m 8 -w '%{http_code}' https://api.polyhaven.com/types 2>/dev/null | grep -q 200 && ok "Poly Haven reachable" || note "Poly Haven API unreachable (polyhaven-* skills can't download assets)"
[ -n "$MESHY_API_KEY" ] && ok "MESHY_API_KEY set" || note "MESHY_API_KEY not set (image-to-3d skills unavailable)"
nvidia-smi >/dev/null 2>&1 && ok "NVIDIA GPU" || note "no GPU: Cycles renders on CPU"
echo; [ $fail = 0 ] && echo "ALL CHECKS PASSED" || echo "$fail CHECK(S) FAILED"
exit $fail
