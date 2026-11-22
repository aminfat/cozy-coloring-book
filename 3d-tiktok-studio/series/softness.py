"""Mou : la même bille traverse (ou pas) un anneau de pierre, de 0 % à 100 % de mollesse."""
import studio_lib as S
import bpy

TITLE = "Mollesse"
SEGMENT_SECONDS = 4.0
# soft-body overrides per softness level (0 % = rigid body)
VARIANTS = [
    {"label": "0% MOU", "rigid": True},
    {"label": "25% MOU", "soft": dict(pressure=6, tension=20, compression=20, internal=1.2, bending=4)},
    {"label": "50% MOU", "soft": dict(pressure=4, tension=8, compression=8, internal=0.3, bending=2)},
    {"label": "75% MOU", "soft": dict(pressure=1.0, tension=2, compression=2, internal=0.12, bending=0.3)},
    {"label": "100% MOU ???", "payoff": True,
     "soft": dict(pressure=0.15, tension=0.4, compression=0.4, internal=0.0, bending=0.01, mass=2.5)},
]
CAPTION = "Jusqu'à quel point elle doit être molle pour passer ? Attends le 100% 🫠 #satisfying"
HASHTAGS = "#3d #blender #softbody #satisfaisant #oddlysatisfying #animation3d #asmr #fyp #pourtoi"


def build(v, seconds, fps):
    S.new_scene(seconds=seconds, fps=fps)
    S.world_color("#d9dde6", 0.45)
    floor = S.cyclorama("Backdrop", y_wall=3.2)
    S.assign(floor, S.mat_backdrop("Backdrop", "#c9cfdb", 0.6))
    S.collision(floor, friction=0.6, cloth_friction=8)

    RING_Z = 1.55
    ring = S.torus("StoneRing", major=0.58, minor=0.21, major_seg=128, minor_seg=40, loc=(0, 0, RING_Z))
    S.add_displace(ring, strength=0.02, scale=0.25)
    S.assign(ring, S.mat_stone("Stone", scale=1.4))
    # gold support posts
    gold = S.mat_gold()
    for x in (-0.58, 0.58):
        post = S.cylinder(f"Post{x}", 0.035, RING_Z, 24, (x, 0, RING_Z / 2 - 0.1))
        S.assign(post, gold)
    ball = S.sphere("Ball", radius=0.43, subdiv=4, loc=(0.03, 0, 2.75))
    S.assign(ball, S.mat_translucent("Jelly", "#2f6bff", transmission=0.8, sss=0.3, roughness=0.08))
    if v.get("rigid"):
        S.rigid_world(substeps=20)
        S.rigid_body(ring, "PASSIVE", shape="MESH", friction=0.4)
        S.rigid_body(floor, "PASSIVE", shape="MESH")
        S.rigid_body(ball, "ACTIVE", mass=2.0, shape="SPHERE", bounce=0.35)
    else:
        S.collision(ring, thickness_outer=0.015, friction=0.15, cloth_friction=2.0)
        o = dict(v["soft"])
        S.soft_body_pressure(ball, "jelly", **o)
        S.smooth_sim(ball)
    S.studio_lights("softbox", target=(0, 0, 1.0))
    cam, tgt = S.vertical_camera(loc=(2.2, -5.6, 2.6), target=(0, 0, 1.3), lens=42)
    return {"hero": ball}
