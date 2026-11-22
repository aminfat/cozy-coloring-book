"""Poids : la même bille chromée lâchée sur une tour de planches, de 1 kg à 1 tonne."""
import studio_lib as S
import bpy

TITLE = "Poids"
SEGMENT_SECONDS = 4.0
VARIANTS = [
    {"label": "1 KG", "mass": 1.0},
    {"label": "5 KG", "mass": 5.0},
    {"label": "20 KG", "mass": 20.0},
    {"label": "100 KG", "mass": 100.0},
    {"label": "1 TONNE ???", "mass": 1000.0, "payoff": True},
]
CAPTION = "Combien de kilos pour tout détruire ? Le dernier… 😳 #satisfying"
HASHTAGS = "#3d #blender #physique #satisfaisant #oddlysatisfying #animation3d #destruction #fyp #pourtoi"
COLORS = ["#ff6a3d", "#ffb13b", "#ffd86b", "#ff8a5c"]


def build(v, seconds, fps):
    S.new_scene(seconds=seconds, fps=fps)
    S.world_color("#efd9c4", 0.45)
    floor = S.cyclorama("Backdrop", y_wall=3.2)
    S.assign(floor, S.mat_backdrop("Backdrop", "#e6c9ae", 0.6))
    S.rigid_body(floor, "PASSIVE", shape="MESH", friction=0.8)
    S.rigid_world(substeps=40, iterations=30)

    base = S.cube("Base", (1.6, 1.6, 0.25), (0, 0, 0.125), bevel=0.02)
    S.assign(base, S.mat_concrete("Concrete", base="#d8d4cf", dark="#a9a49e", light="#efece8"))
    S.rigid_body(base, "PASSIVE", shape="BOX", friction=0.8)

    mats = [S.mat_plastic(f"P{i}", c, roughness=0.22, coat=0.5) for i, c in enumerate(COLORS)]
    L, W, H = 0.9, 0.26, 0.14              # jenga-style tower, 7 layers x 3 planks
    z = 0.25 + H / 2
    for layer in range(7):
        for k in (-1, 0, 1):
            if layer % 2 == 0:
                loc, size = (k * (W + 0.01), 0, z), (W, L, H)
            else:
                loc, size = (0, k * (W + 0.01), z), (L, W, H)
            p = S.cube(f"Plank{layer}_{k}", size, loc, bevel=0.01, segments=2)
            S.assign(p, mats[(layer + k) % len(mats)])
            S.rigid_body(p, "ACTIVE", mass=0.4, shape="BOX", friction=0.6, bounce=0.1)
        z += H + 0.002

    ball = S.uv_sphere("Ball", 0.24, 64, 32, (0.3, -0.08, 3.4))   # off-centre hit = torque
    S.assign(ball, S.mat_chrome())
    S.rigid_body(ball, "ACTIVE", mass=v["mass"], shape="SPHERE", friction=0.4, bounce=0.25)

    S.studio_lights("softbox", target=(0, 0, 0.8), warm=True)
    cam, tgt = S.vertical_camera(loc=(3.2, -5.3, 3.1), target=(-0.1, 0, 1.1), lens=34)
    return {"hero": ball}
