"""Material & animation smoke test: glass, chrome, gold, plastic, concrete, marble, stone under the
product rig, a 360° orbit loop and rigid bodies.  studio run gallery_check.py -- --stills 1,24 --pct 25"""
import math

import studio_lib as S

a = S.args(seconds=2, fps=24, quality="draft")
S.new_scene(seconds=a.seconds, fps=a.fps)
S.world_color("#cfc8bf", 0.6)
floor = S.floor_disc("Stage", 15)
S.assign(floor, S.mat_backdrop("Backdrop", "#cfc8bf"))
S.rigid_body(floor, "PASSIVE", shape="MESH")

mats = [S.mat_glass("Glass", dispersion=0.02), S.mat_chrome(), S.mat_gold(), S.mat_plastic("Plastic", "#2f7bff"),
        S.mat_concrete(), S.mat_marble(), S.mat_stone(), S.mat_translucent("Jelly", "#ff4fa3")]
objs = []
for i, m in enumerate(mats):
    ang = 2 * math.pi * i / len(mats)
    pos = (1.1 * math.cos(ang), 1.1 * math.sin(ang), 0.35 + (i % 2) * 0.6)
    ob = S.uv_sphere(f"Ball_{m.name}", 0.28, 48, 24, pos) if i % 2 == 0 else S.cube(f"Cube_{m.name}", (0.45,) * 3, pos, bevel=0.04)
    S.assign(ob, m)
    S.rigid_body(ob, "ACTIVE", 1.0, "SPHERE" if i % 2 == 0 else "BOX", bounce=0.3)
    objs.append(ob)
S.studio_lights("product", target=(0, 0, 0.4))
cam, tgt = S.vertical_camera(loc=(0, -5.2, 2.2), target=(0, 0, 0.5), lens=40)
S.orbit(cam, target=(0, 0, 0.5), degrees=360, loop=True)
S.finish(a, "gallery_check", watch=objs[1:2])
