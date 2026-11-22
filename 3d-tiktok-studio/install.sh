#!/usr/bin/env bash
# CLAUDE 3D TIKTOK STUDIO - idempotent installer (Linux/macOS).
#   bash 3d-tiktok-studio/install.sh [--no-bpy] [--no-mcp] [--no-apt] [--skills-only]
# Installs into $STUDIO_HOME (default ~/3d-studio) and ~/.claude/skills. Never deletes a skill
# folder it did not create (marker file .tiktok-studio-installed), never overwrites settings.
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STUDIO_HOME="${STUDIO_HOME:-$HOME/3d-studio}"
SKILLS_DIR="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
BPY_VERSION="5.3.0"
NO_BPY=0 NO_MCP=0 NO_APT=0 SKILLS_ONLY=0
for a in "$@"; do case "$a" in
  --no-bpy) NO_BPY=1;; --no-mcp) NO_MCP=1;; --no-apt) NO_APT=1;; --skills-only) SKILLS_ONLY=1;;
  *) echo "unknown option $a"; exit 1;; esac; done
ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }
MARK=.tiktok-studio-installed
mkdir -p "$STUDIO_HOME"/{vendor,logs,renders,assets} "$SKILLS_DIR"

echo "1. Sources (pinned commits from repos.lock)"
while IFS='|' read -r name url commit license role skills; do
  [[ -z "$name" || "$name" == \#* ]] && continue
  d="$STUDIO_HOME/vendor/$name"
  if [ -d "$d/.git" ] && [ "$(git -C "$d" rev-parse HEAD)" = "$commit" ]; then ok "$name @${commit:0:7}"; continue; fi
  rm -rf "$d"; mkdir -p "$d"
  git -C "$d" init -q && git -C "$d" remote add origin "$url"
  if git -C "$d" fetch -q --depth 1 origin "$commit" && git -C "$d" checkout -q FETCH_HEAD; then ok "$name @${commit:0:7}"
  else warn "$name unavailable ($url) - skipped"; rm -rf "$d"; fi
done < "$SRC/repos.lock"

echo "2. Studio runtime -> $STUDIO_HOME"
cp -R "$SRC/bin" "$SRC/lib" "$SRC/scripts" "$SRC/series" "$STUDIO_HOME/"
cp "$SRC/repos.lock" "$STUDIO_HOME/"
chmod +x "$STUDIO_HOME"/bin/*
[ -f "$STUDIO_HOME/vendor/RoboDrozd_wiggy/Wiggy 0.2.1.blend" ] && \
  cp "$STUDIO_HOME/vendor/RoboDrozd_wiggy/Wiggy 0.2.1.blend" "$STUDIO_HOME/assets/wiggy.blend" && ok "Wiggy XPBD asset"
[ -f "$SRC/../Andika-Regular.ttf" ] && cp "$SRC/../Andika-Regular.ttf" "$STUDIO_HOME/assets/font.ttf"
cp -R "$SRC/skills/tiktok-3d-studio/templates" "$STUDIO_HOME/"
ok "bin/ lib/ scripts/ templates/ assets/"

if [ $SKILLS_ONLY = 0 ]; then
  echo "3. Blender"
  if command -v blender >/dev/null && ! grep -q "TIKTOK STUDIO" "$(command -v blender)" 2>/dev/null; then
    ok "real Blender found: $(blender --version 2>/dev/null | head -1)"
  elif [ $NO_BPY = 0 ]; then
    PY=$(command -v python3.13 || command -v python3)
    "$PY" -c 'import sys; sys.exit(0 if sys.version_info[:2]==(3,13) else 1)' || { warn "bpy $BPY_VERSION needs Python 3.13"; exit 1; }
    [ -x "$STUDIO_HOME/.venv/bin/python" ] || uv venv -q --python "$PY" "$STUDIO_HOME/.venv"
    uv pip install -q --python "$STUDIO_HOME/.venv/bin/python" "bpy==$BPY_VERSION" numpy
    ok "bpy $("$STUDIO_HOME/.venv/bin/python" -c 'import bpy;print(bpy.app.version_string)') (Cycles CPU)"
    BIN=/usr/local/bin; [ -w "$BIN" ] || { BIN="$HOME/.local/bin"; mkdir -p "$BIN"; }
    ln -sf "$STUDIO_HOME/bin/blender" "$BIN/blender" && ok "blender CLI shim -> $BIN/blender"
  fi
  if [ $NO_APT = 0 ] && command -v apt-get >/dev/null && [ "$(id -u)" = 0 ]; then
    apt-get install -y -qq libegl1 libgl1-mesa-dri libgles2 libxkbcommon0 libsm6 libxi6 libxxf86vm1 \
      libxfixes3 libxrender1 >/dev/null 2>&1 && ok "Mesa/EGL (EEVEE software)" || warn "apt Mesa install failed (EEVEE unavailable, Cycles OK)"
  fi
  command -v ffmpeg >/dev/null && ok "$(ffmpeg -hide_banner -version | head -1 | cut -d' ' -f1-3)" || warn "ffmpeg missing"
  ln -sf "$STUDIO_HOME/bin/studio" "${BIN:-/usr/local/bin}/studio" 2>/dev/null || true

  if [ $NO_MCP = 0 ]; then
    echo "4. MCP server 'blender' (blender-mcp 1.8.7, telemetry off)"
    [ -x "$STUDIO_HOME/mcp-venv/bin/python" ] || uv venv -q "$STUDIO_HOME/mcp-venv"
    uv pip install -q --python "$STUDIO_HOME/mcp-venv/bin/python" "$STUDIO_HOME/vendor/teamipc_blender-mcp"
    if command -v claude >/dev/null; then
      if claude mcp get blender >/dev/null 2>&1; then ok "already registered"
      else claude mcp add -s user blender -- "$STUDIO_HOME/bin/blender-mcp-launch" >/dev/null && ok "registered (user scope)"; fi
    else warn "claude CLI not found: add MCP server 'blender' -> $STUDIO_HOME/bin/blender-mcp-launch"; fi
  fi
fi

echo "5. Skills -> $SKILLS_DIR"
install_skill() {  # $1 source dir, $2 skill name
  local dst="$SKILLS_DIR/$2"
  if [ -e "$dst" ] && [ ! -f "$dst/$MARK" ]; then warn "$2 exists and is not ours - left untouched"; return; fi
  rm -rf "$dst"; mkdir -p "$dst"
  (cd "$1" && tar --exclude=.git --exclude=node_modules --exclude='*.mp4' --exclude='*.gif' -cf - .) | tar -xf - -C "$dst"
  echo "$3" > "$dst/$MARK"; n=$((n+1))
}
n=0
for s in "$SRC"/skills/*/; do install_skill "$s" "$(basename "$s")" "tiktok-studio"; done
while IFS='|' read -r name url commit license role skills; do
  [[ -z "$name" || "$name" == \#* || "$skills" == "-" ]] && continue
  base="$STUDIO_HOME/vendor/$name"; [ -d "$base" ] || continue
  for spec in $skills; do
    if [[ "$spec" == .=* ]]; then install_skill "$base" "${spec#.=}" "$name@${commit:0:7}"
    else for s in $base/$spec; do [ -f "$s/SKILL.md" ] && install_skill "$s" "$(basename "$s")" "$name@${commit:0:7}"; done; fi
  done
done < "$SRC/repos.lock"
ok "$n skills installed"

# The blender-mcp (bmcp) skill talks to port 9877 of the headless host; merge, never overwrite.
python3 - "$HOME/.claude/settings.json" <<'EOF'
import json, os, sys
p = sys.argv[1]
d = json.load(open(p)) if os.path.exists(p) else {}
env = d.setdefault("env", {})
env.setdefault("BLENDER_MCP_PORT", "9877")
env.setdefault("STUDIO_HOME", os.path.expanduser("~/3d-studio"))
json.dump(d, open(p, "w"), indent=2)
EOF
ok "settings.json env (BLENDER_MCP_PORT, STUDIO_HOME) merged"
echo "Done. Verify with: bash $STUDIO_HOME/scripts/verify.sh   (restart Claude Code to load new skills)"
