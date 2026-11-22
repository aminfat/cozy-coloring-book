"""<SLUG> - <one-line concept>.

  studio run scene.py -- --sim-only                       # physics check (prints tracks)
  studio run scene.py -- --quality draft --pct 30 --stills 1,30,60   # look-dev stills
  studio run scene.py -- --quality preview                 # final frames + MP4 (1080x1920 H.264)
"""
import studio_lib as S

a = S.args(seconds=5, fps=30)                      # add custom flags: S.args(seconds=5, pressure=4.0)
SLUG = "my_video"

# 1. Scene + set ---------------------------------------------------------------------------------
S.new_scene(seconds=a.seconds, fps=a.fps)
S.world_color("#efe9e1", 0.35)
floor = S.cyclorama("Backdrop", y_wall=3.5)
S.assign(floor, S.mat_backdrop("Backdrop", "#d9cfc2"))
S.collision(floor, friction=0.6, cloth_friction=8.0)          # floor takes part in physics

# 2. Hero objects (tiktok-modeling-textures) -------------------------------------------------------
hero = S.sphere("Hero", radius=0.43, subdiv=4, loc=(0, 0, 2.5))
S.assign(hero, S.mat_translucent("HeroMat", "#e3122b"))

# 3. Physics (tiktok-physics) --------------------------------------------------------------------
S.soft_body_pressure(hero, preset="jelly")
S.smooth_sim(hero)

# 4. Light + camera (tiktok-camera-animation) ----------------------------------------------------
S.studio_lights("softbox", target=(0, 0, 1.0))
cam, tgt = S.vertical_camera(loc=(0, -6.0, 1.9), target=(0, 0, 1.2), lens=45, dof_fstop=4.0)
S.push_in(cam, tgt, amount=0.12)

# 5. Simulate / render / export (tiktok-render-optimize + tiktok-edit-export) --------------------
S.finish(a, SLUG, watch=[hero])
