"""TikTok style colour looks, built on the colour recipes of the vendored
claude-code-video-editor (tiktok-studio/vendor/cc-video-editor/tools/effects.py).

Each look is a small recipe (float RGB 0..1 -> float RGB 0..1). `register()` adds them to the
vendored effects.LOOKS table, so the vendored `build_graph()` (glow, diffusion, leak, vignette,
grain, sharpen + lut3d) can grade with them exactly like with its own looks.

    python3 tiktok-studio/engine/looks.py            # writes luts/<look>.cube for every look
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
VENDOR_TOOLS = STUDIO / "vendor" / "cc-video-editor" / "tools"
sys.path.insert(0, str(VENDOR_TOOLS))

import effects as fx  # noqa: E402  (vendored, MIT: claude-code-video-editor contributors)

luma, saturate, vibrance, s_curve = fx.luma, fx.saturate, fx.vibrance, fx.s_curve
fade, temperature, tone, gamma = fx.fade, fx.temperature, fx.tone, fx.gamma


def keep_reds(c, desat):
    """Desaturate everything except reds (the phonk / noir accent)."""
    red = np.clip((c[..., 0] - np.maximum(c[..., 1], c[..., 2])) * 4, 0, 1)[..., None]
    return c * red + saturate(c, desat) * (1 - red)


LOOKS = {
    # id: (name, description, recipe)
    "teal_orange": ("Cinematic teal & orange",
                    "Teal shadows, warm skin and highlights, filmic contrast, slightly lifted blacks",
                    lambda c: fade(saturate(s_curve(tone(c, (-0.035, 0.012, 0.055), (0.06, 0.022, -0.05)), 0.12), 0.9), 0.02)),
    "punch": ("Velocity punch", "Hard contrast, vibrant colours, cool whites",
              lambda c: s_curve(vibrance(temperature(c, -0.1), 0.3), 0.18)),
    "phonk_crush": ("Phonk crush", "Crushed blacks, almost monochrome, reds survive",
                    lambda c: tone(s_curve(gamma(keep_reds(c, 0.25), 1.22), 0.24), (0.02, 0.0, 0.03), (0.03, -0.01, -0.02))),
    "gold": ("Luxury gold", "Warm gold highlights, creamy matte blacks, restrained saturation",
             lambda c: saturate(s_curve(fade(tone(temperature(c, 0.4), (0.01, 0.0, -0.012), (0.05, 0.03, -0.04)), 0.03, 0.975), 0.06), 0.85)),
    "clean": ("Podcast clean", "Neutral, true skin tones, a touch of contrast",
              lambda c: s_curve(vibrance(temperature(c, 0.05), 0.1), 0.05)),
    "vivid": ("Travel vivid", "Saturated skies and water, sunny warmth, bright mids",
              lambda c: s_curve(gamma(vibrance(temperature(c, 0.2), 0.45), 0.95), 0.1)),
}


def register():
    """Make the TikTok looks usable by the vendored effects.build_graph()."""
    for lid, look in LOOKS.items():
        fx.LOOKS.setdefault(lid, look)
    return fx


def write_all(out_dir: Path):
    register()
    out_dir.mkdir(parents=True, exist_ok=True)
    for lid in LOOKS:
        fx.write_cube(fx.look_table(lid, 1.0), out_dir / f"{lid}.cube")
        print(f"wrote {out_dir / (lid + '.cube')}")


if __name__ == "__main__":
    write_all(STUDIO / "assets" / "luts")
