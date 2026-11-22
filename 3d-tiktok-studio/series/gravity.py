"""Gravité : la même gelée lâchée sur un piédestal de marbre, sur 5 astres."""
import studio_lib as S
import bpy

TITLE = "Gravité"
SEGMENT_SECONDS = 4.0
VARIANTS = [
    {"label": "LUNE", "g": 1.62},
    {"label": "MARS", "g": 3.71},
    {"label": "TERRE", "g": 9.81},
    {"label": "JUPITER", "g": 24.8},
    {"label": "SOLEIL ???", "g": 274.0, "payoff": True},
]
CAPTION = "La même gelée sur 5 planètes… attends le Soleil 🌞 #satisfying"
HASHTAGS = "#3d #blender #physique #gravité #satisfaisant #oddlysatisfying #animation3d #fyp #pourtoi"


def build(v, seconds, fps):
    S.new_scene(seconds=seconds, fps=fps)
    sc = bpy.context.scene
    sc.gravity = (0, 0, -v["g"])
    S.world_color("#e9d6dc", 0.45)
    floor = S.cyclorama("Backdrop", y_wall=3.0)
    S.assign(floor, S.mat_backdrop("Backdrop", "#dcc3cb", 0.6))
    S.collision(floor, friction=0.6, cloth_friction=8)

    marble = S.mat_marble("Marble", base="#8e8a86", dark="#4b4845", light="#b7b2ac", scale=0.8)
    gold = S.mat_gold()
    ped = S.cube("Pedestal", (1.3, 1.3, 0.9), (0, 0, 0.45), bevel=0.02)
    S.assign(ped, marble)
    S.collision(ped, thickness_outer=0.04 if v["g"] > 50 else 0.015, friction=0.5, cloth_friction=5)
    for z in (0.12, 0.86):
        band = S.cube(f"Gold{z}", (1.33, 1.33, 0.025), (0, 0, z))
        S.assign(band, gold)

    ball = S.sphere("Jelly", radius=0.32, subdiv=4, loc=(0, 0, 2.6))
    S.assign(ball, S.mat_translucent("Jelly", "#e3122b", transmission=0.8, sss=0.3, roughness=0.08))
    m = S.soft_body_pressure(ball, "jelly", mass=1.5)
    if v["g"] > 50:   # very fast impact: many more substeps or it tunnels through
        m.settings.quality = 80
        m.collision_settings.collision_quality = 10
    S.smooth_sim(ball)

    S.studio_lights("softbox", target=(0, 0, 0.8), warm=True)
    cam, tgt = S.vertical_camera(loc=(2.6, -4.6, 2.9), target=(0, 0, 1.25), lens=40)
    return {"hero": ball}
