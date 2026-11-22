---
name: tiktok-camera-animation
description: Vertical 9:16 camera work and animation for 3D TikTok videos in Blender 5.3 with studio_lib - framing and safe zones, lenses, cinematic moves (push-in, dolly, orbit, crane, zoom, handheld), procedural animation, perfect infinite loops, slow motion, satisfying timing and smooth transitions. Use for "mouvement de caméra", "plan cinématique", "boucle infinie", "loop", "slow motion", "ralenti", "animation procédurale", "transition fluide", "turntable".
---

# Camera & animation for 9:16

`import studio_lib as S`. Resolution is 1080×1920 (set by `S.new_scene`).

## Camera setup
`cam, tgt = S.vertical_camera(loc, target, lens=45, dof_fstop=4.0)` - camera tracks the empty `tgt`.
Move `tgt` to re-aim; animate `cam` for moves. Sensor fit AUTO = the 36 mm sensor spans the **height**.
| Lens | Use |
|---|---|
| 24-28 mm | dramatic scale, close objects loom (big hero from low angle) |
| 35-50 mm | default product / physics shots (natural perspective) |
| 85-100 mm | macro details, compressed background, strong bokeh (f/2-2.8) |
Framing: hero 40-60 % of frame height, centred horizontally, its action in the middle band. Keep key
action out of the top 10 % and bottom 20 % (TikTok captions/UI). Leave headroom for falling objects.

## Moves (all eased, keyframed with Blender 5 slotted actions)
| Move | Call | Feel |
|---|---|---|
| Slow push-in | `S.push_in(cam, tgt, amount=0.12)` | tension, focus (default for physics clips) |
| Dolly to a point | `S.dolly(cam, (x, y, z), start, end)` | reveal / follow |
| Crane up | `S.crane(cam, rise=2)` | reveal scale |
| Orbit / turntable | `S.orbit(cam, target, degrees=360, loop=True)` | product hero; 360° + cyclic = perfect loop. Use `S.floor_disc()` + matching `world_color`, NOT the cyclorama (it only covers the front) |
| Zoom (lens) | `S.lens_zoom(cam, 85)` | vertigo / dolly-zoom with `dolly` (see `animation-direction`) |
| Handheld | `S.handheld_shake(cam, 0.01)` | organic realism (subtle!) |
Never overshoot the camera; offset camera/hero/focus keys by 3-8 frames so nothing resolves on the same
frame; hold 0.5-1 s at the hero frame. For lens math, forced perspective and the 11-move catalogue, load
`animation-direction` (its `scripts/anim_lib.py` runs headless with the `blender` shim).

## Object animation
- Keys: `S.key(ob, "location"|"rotation_euler"|"scale", frame, value, interp="BEZIER"|"LINEAR"|"SINE",
  easing="EASE_IN_OUT")`; continuous spin `S.spin(ob, "Z", turns=1, loop=True)`.
- Squash & stretch accent for rigid heroes: `S.bounce_scale(ob, impact_frame, squash=0.8)`.
- Procedural motion: F-curve modifiers (`S.make_cyclic`, NOISE via `handheld_shake`), drivers, or
  Geometry Nodes (see `blender-animation`, `blender-geometry-nodes`).

## Perfect infinite loops
1. Last frame must equal the first: animate over `frame_end + 1` and make curves cyclic (`orbit`/`spin`
   do this when `loop=True`).
2. Physics rarely loops: either (a) cut on a matching state, (b) use `--loop pingpong` in the encoder
   (forward + reversed), or (c) fake the motion with keyed animation.
3. Check: the encoder's contact sheet first and last tiles must match.
See also vendor `perfect-loop` / `turntable` skills (kevinbadi) for alternative rigs.

## Slow motion
| Method | When |
|---|---|
| Simulation time scale (`settings.time_scale = 0.25`, rigid `time_scale`) + longer frame range | best quality, true detail |
| Render at 60/120 fps, play at 30 (`S.new_scene(fps=120)` then `studio encode --fps 30`) | camera/keyed animation |
| `studio encode ... --slowmo 2 --interp` (FFmpeg motion interpolation) | quick 2× fix; artefacts on thin/transparent shapes |
Speed ramps (fast → slow at impact → fast): split renders and `studio edit speed`, then `concat`.

## Transitions
Prefer in-camera transitions: whip pan (fast `dolly` + `S.motion_blur(True)`), match cut on shape/colour,
object wipes past lens. FFmpeg transitions (`studio edit concat --transition fade|slideup|circleopen`)
for multi-shot edits - see `tiktok-edit-export`.
