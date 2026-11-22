"""Studio acceptance test: a translucent red soft ball squeezes through a floating stone ring.

  studio test -- [--seconds 4] [--fps 30] [--quality preview] [--pct 100] [--out DIR] [--sim-only]
Builds the scene, bakes the soft-body/collision simulation, renders 1080x1920 frames with Cycles and
encodes a TikTok-ready MP4 (H.264, yuv420p) with tiktok_edit.
"""
import argparse
import json
import os
import subprocess
import sys
import time

import bpy

import studio_lib as S

ap = argparse.ArgumentParser()
ap.add_argument("--seconds", type=float, default=4.0)
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--quality", default="preview")
ap.add_argument("--pct", type=int, default=0, help="override resolution percentage")
ap.add_argument("--out", default=os.path.join(S.STUDIO_HOME, "renders", "test_ring_ball"))
ap.add_argument("--sim-only", action="store_true")
ap.add_argument("--stills", default="", help="comma frames: render only these stills (look-dev)")
ap.add_argument("--preset", default="jelly")
ap.add_argument("--pressure", type=float, default=None)
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
t0 = time.time()

# --- scene -------------------------------------------------------------------------------------
sc = S.new_scene(seconds=args.seconds, fps=args.fps)
S.world_color("#efe9e1", 0.35)

floor = S.cyclorama("Backdrop", y_wall=3.5)
S.assign(floor, S.mat_backdrop("Backdrop", "#d9cfc2", 0.55))
S.collision(floor, thickness_outer=0.02, friction=0.6, cloth_friction=8.0)

RING_Z = 1.55
ring = S.torus("StoneRing", major=0.58, minor=0.21, major_seg=128, minor_seg=40, loc=(0, 0, RING_Z))
S.add_displace(ring, strength=0.02, scale=0.25)
S.assign(ring, S.mat_stone("Stone", scale=1.4))
S.collision(ring, thickness_outer=0.015, friction=0.15, cloth_friction=2.0)

ball = S.sphere("RedBall", radius=0.43, subdiv=4, loc=(0.03, 0, 2.75))
S.assign(ball, S.mat_translucent("RedJelly", "#e3122b", transmission=0.8, sss=0.3, roughness=0.08))
over = {"pressure": args.pressure} if args.pressure else {}
S.soft_body_pressure(ball, preset=args.preset, **over)
S.smooth_sim(ball, factor=0.8, repeat=8, subsurf=1)   # polish the simulated cage at render time

S.studio_lights("softbox", target=(0, 0, 1.0), scale=1.0)
cam, tgt = S.vertical_camera(loc=(0, -6.0, 1.9), target=(0, 0, 1.3), lens=44, dof_fstop=4.0)
S.push_in(cam, tgt, amount=0.12)   # slow cinematic push-in over the whole clip

# --- simulate ----------------------------------------------------------------------------------
sim_s = S.bake_physics()
deps = bpy.context.evaluated_depsgraph_get()
track = []
for f in range(sc.frame_start, sc.frame_end + 1, 3):
    sc.frame_set(f)
    ev = ball.evaluated_get(bpy.context.evaluated_depsgraph_get())
    zs = [(ev.matrix_world @ v.co).z for v in ev.data.vertices]
    xs = [(ev.matrix_world @ v.co).x for v in ev.data.vertices]
    track.append((f, round(sum(zs) / len(zs), 3), round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3)))
passed = track[-1][1] < RING_Z - 0.3
S.log("ball track (frame, centre z, width, height):", track)
S.log(f"simulation {sim_s:.1f}s  - ball {'passed through' if passed else 'did NOT pass'} the ring")
os.makedirs(args.out, exist_ok=True)
S.save(os.path.join(args.out, "test_scene.blend"))
if args.sim_only:
    S.report(sim_seconds=round(sim_s, 1), passed=passed, track=track)
    sys.exit(0)

# --- render + encode ---------------------------------------------------------------------------
S.render_quality(args.quality)
if args.pct:
    sc.render.resolution_percentage = args.pct
if args.stills:
    for f in map(int, args.stills.split(",")):
        S.render_still(os.path.join(args.out, f"still_{f:04d}.png"), f)
    sys.exit(0)
frames = S.render_frames(os.path.join(args.out, "frames"))
mp4 = os.path.join(args.out, "test_ring_ball_1080x1920.mp4")
edit = os.path.join(os.path.dirname(S.__file__), "tiktok_edit.py")
subprocess.run(["python3", edit, "encode", os.path.join(args.out, "frames"), mp4,
                "--fps", str(args.fps)], check=True)
info = json.loads(subprocess.run(["python3", edit, "probe", mp4], capture_output=True, text=True,
                                 check=True).stdout)
S.report(sim_seconds=round(sim_s, 1), passed=passed, total_seconds=round(time.time() - t0, 1), video=info)
