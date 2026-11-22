"""studio_lib - CLAUDE 3D TIKTOK STUDIO building blocks for Blender 5.2+ (verified on 5.3, bpy module).

Import inside any scene script run by `studio run` (or the blender shim / MCP execute_blender_code):
    import studio_lib as S
    S.new_scene(seconds=5, fps=30)
    ...
Every function uses the data API (works headless, no 3D View needed) and returns the object/data it
creates. Units: metres, seconds. Vertical TikTok frame = 1080 x 1920.
"""
from __future__ import annotations

import json
import math
import os
import time

import bpy
from mathutils import Vector

STUDIO_HOME = os.environ.get("STUDIO_HOME", os.path.expanduser("~/3d-studio"))
TIKTOK_RES = (1080, 1920)


def log(*a):
    print("[studio]", *a, flush=True)


# --------------------------------------------------------------------------------------------
# Scene
# --------------------------------------------------------------------------------------------
def new_scene(seconds: float = 5.0, fps: int = 30, res=TIKTOK_RES, engine: str = "CYCLES",
              samples: int = 64, look: str = "Medium High Contrast", seed: int = 0):
    """Empty scene, vertical 9:16, AgX color, Cycles CPU (GPU if available)."""
    import addon_utils
    addon_utils.enable("cycles", default_set=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps, sc.render.fps_base = fps, 1.0
    sc.frame_start, sc.frame_end = 1, max(1, round(seconds * fps))
    sc.unit_settings.system = "METRIC"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = look
    except TypeError:
        pass
    world = bpy.data.worlds.new("World")
    sc.world = world
    set_engine(engine, samples=samples)
    sc.cycles.seed = seed
    return sc


def set_engine(engine="CYCLES", samples=64, denoise=True, gpu=True):
    sc = bpy.context.scene
    sc.render.engine = engine
    if engine == "CYCLES":
        sc.cycles.samples = samples
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = 0.02
        sc.cycles.use_denoising = denoise
        try:
            sc.cycles.denoiser = "OPENIMAGEDENOISE"
        except TypeError:
            pass
        sc.cycles.device = "CPU"
        if gpu:
            try:
                prefs = bpy.context.preferences.addons["cycles"].preferences
                for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
                    try:
                        prefs.compute_device_type = kind
                    except TypeError:
                        continue
                    prefs.get_devices()
                    devs = [d for d in prefs.devices if d.type != "CPU"]
                    if devs:
                        for d in prefs.devices:
                            d.use = True
                        sc.cycles.device = "GPU"
                        break
            except Exception:
                pass
    elif engine == "BLENDER_EEVEE":
        sc.eevee.taa_render_samples = samples
    return sc


def collection(name):
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    return col


def link(ob, col=None):
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def smooth(ob, angle=None):
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def apply_transform(ob):
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob],
                                   selected_editable_objects=[ob]):
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return ob


# --------------------------------------------------------------------------------------------
# Modeling (bmesh based, procedural)
# --------------------------------------------------------------------------------------------
def _mesh_object(name, bm, loc=(0, 0, 0), rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.rotation_euler = loc, rot
    return link(ob)


def torus(name="Ring", major=1.0, minor=0.25, major_seg=96, minor_seg=32, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Torus/ring. Hole radius = major - minor."""
    import bmesh
    bm = bmesh.new()
    verts = []
    for i in range(major_seg):
        u = 2 * math.pi * i / major_seg
        ring = []
        for j in range(minor_seg):
            v = 2 * math.pi * j / minor_seg
            r = major + minor * math.cos(v)
            ring.append(bm.verts.new((r * math.cos(u), r * math.sin(u), minor * math.sin(v))))
        verts.append(ring)
    for i in range(major_seg):
        for j in range(minor_seg):
            a, b = verts[i][j], verts[(i + 1) % major_seg][j]
            c, d = verts[(i + 1) % major_seg][(j + 1) % minor_seg], verts[i][(j + 1) % minor_seg]
            bm.faces.new((a, b, c, d))
    ob = _mesh_object(name, bm, loc, rot)
    return smooth(ob)


def sphere(name="Sphere", radius=0.5, subdiv=4, loc=(0, 0, 0)):
    """Icosphere (even triangles: best for soft body / cloth)."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    return smooth(_mesh_object(name, bm, loc))


def uv_sphere(name="UVSphere", radius=0.5, segments=64, rings=32, loc=(0, 0, 0)):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius)
    return smooth(_mesh_object(name, bm, loc))


def cube(name="Cube", size=(1, 1, 1), loc=(0, 0, 0), bevel=0.0, segments=4):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    ob = _mesh_object(name, bm, loc)
    ob.scale = size
    apply_transform(ob)
    if bevel:
        add_bevel(ob, bevel, segments)
    return ob


def cylinder(name="Cylinder", radius=0.5, depth=1.0, segments=64, loc=(0, 0, 0)):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=depth)
    return _mesh_object(name, bm, loc)


def plane(name="Plane", size=10.0, loc=(0, 0, 0), subdiv=0):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=max(1, subdiv + 1), y_segments=max(1, subdiv + 1), size=size / 2)
    return _mesh_object(name, bm, loc)


def cyclorama(name="Backdrop", width=24.0, depth=14.0, height=12.0, radius=3.0, segments=24, y_wall=5.0):
    """Infinite studio backdrop: floor (z=0) curving up into a wall at y=y_wall (camera looks +Y)."""
    import bmesh
    bm = bmesh.new()
    prof = [(-depth, 0.0), (y_wall - radius, 0.0)]  # (y, z)
    for k in range(1, segments + 1):
        a = (math.pi / 2) * k / segments
        prof.append((y_wall - radius + radius * math.sin(a), radius - radius * math.cos(a)))
    prof.append((y_wall, height))
    rows = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-width / 2, width / 2)]
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    ob = _mesh_object(name, bm)
    if ob.data.polygons[0].normal.z < 0:
        ob.data.flip_normals()
    return smooth(ob)


def floor_disc(name="Stage", radius=15.0, segments=128):
    """Round floor for orbit / turntable shots (a cyclorama only covers the front). Pair with a world
    colour close to the floor colour so the horizon melts away."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=segments, radius=radius)
    return _mesh_object(name, bm)


def add_bevel(ob, width=0.02, segments=4):
    m = ob.modifiers.new("Bevel", "BEVEL")
    m.width, m.segments, m.limit_method = width, segments, "ANGLE"
    return m


def add_subsurf(ob, levels=2, render_levels=None):
    m = ob.modifiers.new("Subsurf", "SUBSURF")
    m.levels, m.render_levels = levels, render_levels or levels
    return m


def add_displace(ob, strength=0.05, scale=1.5, noise="VORONOI", detail=2):
    """Organic/rocky surface via procedural texture displacement (needs dense mesh)."""
    tex = bpy.data.textures.new(f"{ob.name}_disp", type=noise if noise != "NOISE" else "CLOUDS")
    if hasattr(tex, "noise_scale"):
        tex.noise_scale = scale
    if hasattr(tex, "noise_depth"):
        tex.noise_depth = detail
    m = ob.modifiers.new("Displace", "DISPLACE")
    m.texture, m.strength, m.texture_coords = tex, strength, "OBJECT"
    return m


def array_circle(ob, count=12, radius=2.0, axis="Z"):
    """Instance `ob` around a circle (procedural radial array)."""
    pivot = bpy.data.objects.new(f"{ob.name}_pivot", None)
    link(pivot)
    pivot.rotation_euler[{"X": 0, "Y": 1, "Z": 2}[axis]] = 2 * math.pi / count
    ob.location.x += radius
    m = ob.modifiers.new("RadialArray", "ARRAY")
    m.count, m.use_relative_offset, m.use_object_offset, m.offset_object = count, False, True, pivot
    return m


# --------------------------------------------------------------------------------------------
# Materials (Principled BSDF, Blender 5.x socket names)
# --------------------------------------------------------------------------------------------
def _mat(name):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    return m, nt, bsdf


def _set(bsdf, **kw):
    for k, v in kw.items():
        bsdf.inputs[k.replace("_", " ")].default_value = v


def assign(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return mat


def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, a)


def _rgba(c):
    return hex_rgba(c) if isinstance(c, str) else (tuple(c) + (1.0,))[:4] if len(c) == 3 else tuple(c)


def mat_plastic(name="GlossyPlastic", color="#ff3355", roughness=0.25, coat=0.6):
    m, nt, b = _mat(name)
    _set(b, Base_Color=_rgba(color), Roughness=roughness, Coat_Weight=coat, Coat_Roughness=0.05)
    return m


def mat_metal(name="Metal", color="#d8d8d8", roughness=0.3):
    m, nt, b = _mat(name)
    _set(b, Base_Color=_rgba(color), Metallic=1.0, Roughness=roughness)
    return m


def mat_chrome(name="Chrome"):
    return mat_metal(name, "#f2f2f2", 0.03)


def mat_gold(name="Gold"):
    return mat_metal(name, "#ffc35a", 0.15)


def mat_glass(name="Glass", color="#ffffff", roughness=0.0, ior=1.45, dispersion=0.0):
    m, nt, b = _mat(name)
    _set(b, Base_Color=_rgba(color), Roughness=roughness, IOR=ior, Transmission_Weight=1.0)
    if dispersion:
        _set(b, Transmission_Dispersion_Scale=dispersion)
    return m


def mat_translucent(name="Translucent", color="#e0102a", transmission=0.85, roughness=0.12,
                    sss=0.25, ior=1.4, coat=0.5):
    """Jelly / gummy / candy look: coloured transmission + a touch of subsurface + clear coat."""
    m, nt, b = _mat(name)
    c = _rgba(color)
    _set(b, Base_Color=c, Roughness=roughness, IOR=ior, Transmission_Weight=transmission,
         Subsurface_Weight=sss, Subsurface_Radius=(c[0] * 0.6 + 0.05, c[1] * 0.6 + 0.02, c[2] * 0.6 + 0.02),
         Subsurface_Scale=0.08, Coat_Weight=coat, Coat_Roughness=0.03)
    return m


def mat_emission(name="Glow", color="#66ccff", strength=8.0):
    m, nt, b = _mat(name)
    _set(b, Base_Color=_rgba(color), Emission_Color=_rgba(color), Emission_Strength=strength)
    return m


def mat_clay(name="Clay", color="#d9d4cc"):
    m, nt, b = _mat(name)
    _set(b, Base_Color=_rgba(color), Roughness=0.8)
    return m


def _procedural_rock(name, base, dark, light, scale, roughness, bump, crack=0.0):
    """Shared procedural stone/concrete network: Noise + Voronoi -> color ramp, roughness, bump."""
    m, nt, b = _mat(name)
    N, L = nt.nodes, nt.links
    coord = N.new("ShaderNodeTexCoord")
    mapping = N.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    L.new(coord.outputs["Object"], mapping.inputs["Vector"])
    noise = N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.0
    noise.inputs["Detail"].default_value = 12.0
    noise.inputs["Roughness"].default_value = 0.62
    L.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    vor = N.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 2.2
    warp = N.new("ShaderNodeMix")
    warp.data_type = "VECTOR"
    warp.inputs["Factor"].default_value = 0.25
    L.new(mapping.outputs["Vector"], warp.inputs[4])
    L.new(noise.outputs["Color"], warp.inputs[5])
    L.new(warp.outputs[1], vor.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = _rgba(dark)
    ramp.color_ramp.elements[1].color = _rgba(light)
    ramp.color_ramp.elements.new(0.5).color = _rgba(base)
    L.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    L.new(ramp.outputs["Color"], mix.inputs[6])
    crack_ramp = N.new("ShaderNodeValToRGB")
    crack_ramp.color_ramp.elements[0].position = 0.0
    crack_ramp.color_ramp.elements[1].position = 0.025
    L.new(vor.outputs["Distance"], crack_ramp.inputs["Fac"])
    L.new(crack_ramp.outputs["Color"], mix.inputs[7])
    mix.inputs["Factor"].default_value = crack
    L.new(mix.outputs[2], b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = roughness - 0.15
    rr.inputs["To Max"].default_value = min(1.0, roughness + 0.15)
    L.new(noise.outputs["Fac"], rr.inputs["Value"])
    L.new(rr.outputs["Result"], b.inputs["Roughness"])
    bmp = N.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump
    bmp.inputs["Distance"].default_value = 0.02
    hmix = N.new("ShaderNodeMath")
    hmix.operation = "MULTIPLY_ADD"
    hmix.inputs[1].default_value = 0.35
    L.new(vor.outputs["Distance"], hmix.inputs[0])
    L.new(noise.outputs["Fac"], hmix.inputs[2])
    L.new(hmix.outputs["Value"], bmp.inputs["Height"])
    L.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_stone(name="Stone", base="#57514a", dark="#221f1c", light="#7d756a", scale=1.0, cracks=0.45):
    return _procedural_rock(name, base, dark, light, scale, roughness=0.8, bump=0.6, crack=cracks)


def mat_marble(name="Marble", base="#e9e6e1", dark="#9a958d", light="#ffffff", scale=0.6):
    m = _procedural_rock(name, base, dark, light, scale, roughness=0.18, bump=0.05, crack=0.3)
    return m


def mat_concrete(name="Concrete", base="#9c9a96", dark="#6e6c69", light="#bdbbb6", scale=2.5):
    return _procedural_rock(name, base, dark, light, scale, roughness=0.85, bump=0.25, crack=0.15)


def mat_backdrop(name="Backdrop", color="#e8e4de", roughness=0.6):
    m, nt, b = _mat(name)
    _set(b, Base_Color=_rgba(color), Roughness=roughness)
    return m


# --------------------------------------------------------------------------------------------
# Lighting
# --------------------------------------------------------------------------------------------
def world_color(color="#1a1a1e", strength=1.0):
    w = bpy.context.scene.world
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = _rgba(color)
    bg.inputs["Strength"].default_value = strength
    return w


def area_light(name, loc, target=(0, 0, 0), power=500.0, size=2.0, color=(1, 1, 1), shape="RECTANGLE",
               size_y=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.color, ld.shape = power, color[:3], shape
    ld.size = size
    if size_y:
        ld.size_y = size_y
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = loc
    look_at(ob, target)
    return ob


def studio_lights(style="softbox", target=(0, 0, 0.5), scale=1.0, warm=False):
    """Three-point studio rigs. styles: softbox (soft, even), product (crisp reflections for glass/chrome),
    dramatic (dark, strong rim), top (single overhead softbox)."""
    t = Vector(target)
    k = scale
    W = (1.0, 0.93, 0.85) if warm else (1, 1, 1)
    C = (0.85, 0.92, 1.0)
    rigs = {
        "softbox": [("Key", (3.5, -3.0, 4.0), 900, 3.0, W), ("Fill", (-4.0, -2.5, 2.5), 300, 4.0, C),
                    ("Rim", (0.5, 4.0, 3.5), 600, 2.0, W)],
        "product": [("Key", (2.5, -3.5, 3.0), 400, 1.0, W), ("Strip_L", (-3.0, -0.5, 2.0), 300, 0.4, C),
                    ("Strip_R", (3.0, 1.5, 2.0), 300, 0.4, W), ("Top", (0, 0, 5.0), 250, 4.0, W)],
        "dramatic": [("Key", (3.0, -1.5, 3.5), 1200, 1.0, W), ("Rim", (-2.5, 3.5, 2.5), 1500, 0.8, C)],
        "top": [("Top", (0, 0, 5.0), 1500, 5.0, W), ("Bounce", (0, -5.0, 1.0), 150, 5.0, C)],
    }
    out = []
    for name, loc, power, size, col in rigs[style]:
        size_y = size * 6 if name.startswith("Strip") else None
        out.append(area_light(name, t + Vector(loc) * k, t, power * k * k, size * k, col,
                              "RECTANGLE", size_y * k if size_y else None))
    return out


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


# --------------------------------------------------------------------------------------------
# Camera & animation
# --------------------------------------------------------------------------------------------
def vertical_camera(loc=(0, -6, 1.5), target=(0, 0, 0.5), lens=50.0, dof_fstop=0.0, sensor=36.0):
    """Camera aimed at an empty target ('<name>_Target'); framing is 9:16 from scene resolution."""
    cd = bpy.data.cameras.new("Camera")
    cd.lens, cd.sensor_width, cd.sensor_fit = lens, sensor, "AUTO"
    cam = link(bpy.data.objects.new("Camera", cd))
    cam.location = loc
    tgt = link(bpy.data.objects.new("Camera_Target", None))
    tgt.location = target
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    if dof_fstop:
        cd.dof.use_dof, cd.dof.focus_object, cd.dof.aperture_fstop = True, tgt, dof_fstop
    bpy.context.scene.camera = cam
    return cam, tgt


def key(ob, path, frame, value=None, interp="BEZIER", easing="AUTO", index=-1):
    if value is not None:
        setattr(ob, path, value)
    ob.keyframe_insert(path, frame=frame, index=index)
    set_interp(ob, interp, easing)


def _fcurves(idblock):
    ad = idblock.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []  # Blender 5.x slotted actions
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def set_interp(ob, interp="BEZIER", easing="AUTO"):
    for fc in _fcurves(ob):
        for kp in fc.keyframe_points:
            kp.interpolation = interp
            kp.easing = easing


def make_cyclic(ob):
    """Seamless loop: cycle modifier on every F-curve (first key must equal last key)."""
    for fc in _fcurves(ob):
        if not any(m.type == "CYCLES" for m in fc.modifiers):
            fc.modifiers.new("CYCLES")


def orbit(cam, target=(0, 0, 0.5), degrees=360.0, start=1, end=None, radius=None, height=None,
          linear=True, loop=True):
    """Orbit the camera around target by parenting it to a rotating pivot (perfect loop when 360)."""
    sc = bpy.context.scene
    end = end or sc.frame_end + (1 if loop else 0)
    piv = link(bpy.data.objects.new("Orbit_Pivot", None))
    piv.location = target
    if radius is not None or height is not None:
        d = cam.location - Vector(target)
        r = radius or Vector((d.x, d.y)).length
        cam.location = Vector(target) + Vector((0, -r, height if height is not None else d.z))
    cam.parent = piv
    cam.location = cam.location - Vector(target)
    key(piv, "rotation_euler", start, (0, 0, 0))
    key(piv, "rotation_euler", end, (0, 0, math.radians(degrees)))
    set_interp(piv, "LINEAR" if linear else "BEZIER")
    if loop and abs(degrees) % 360 == 0:
        make_cyclic(piv)
    return piv


def dolly(cam, to, start=1, end=None, easing="EASE_IN_OUT"):
    """Move the camera position (push-in, pull-out, crane...) with eased bezier keys."""
    end = end or bpy.context.scene.frame_end
    key(cam, "location", start)
    key(cam, "location", end, Vector(to))
    set_interp(cam, "SINE", easing)


def push_in(cam, tgt, amount=0.35, start=1, end=None):
    end = end or bpy.context.scene.frame_end
    to = cam.location.lerp(tgt.location, amount)
    dolly(cam, to, start, end)


def crane(cam, rise=2.0, start=1, end=None):
    dolly(cam, cam.location + Vector((0, 0, rise)), start, end)


def lens_zoom(cam, lens_to, start=1, end=None):
    end = end or bpy.context.scene.frame_end
    key(cam.data, "lens", start)
    key(cam.data, "lens", end, lens_to)


def handheld_shake(ob, strength=0.01, scale=12.0):
    """Subtle procedural noise on location (organic camera)."""
    ob.keyframe_insert("location", frame=1)
    for fc in _fcurves(ob):
        if fc.data_path == "location":
            n = fc.modifiers.new("NOISE")
            n.strength, n.scale, n.phase = strength * 2, scale, fc.array_index * 10.0


def spin(ob, axis="Z", turns=1.0, start=1, end=None, loop=True):
    end = end or bpy.context.scene.frame_end + 1
    idx = {"X": 0, "Y": 1, "Z": 2}[axis]
    r0 = list(ob.rotation_euler)
    key(ob, "rotation_euler", start, r0)
    r1 = list(r0)
    r1[idx] += 2 * math.pi * turns
    key(ob, "rotation_euler", end, r1)
    set_interp(ob, "LINEAR")
    if loop:
        make_cyclic(ob)


def bounce_scale(ob, frame, squash=0.75, dur=6):
    """Squash & stretch accent at an impact frame (for rigid hero objects use sparingly)."""
    s = Vector(ob.scale)
    key(ob, "scale", frame - 1, s)
    key(ob, "scale", frame, Vector((s.x / squash ** 0.5, s.y / squash ** 0.5, s.z * squash)))
    key(ob, "scale", frame + dur, s)


def motion_blur(on=True, shutter=0.5):
    sc = bpy.context.scene
    sc.render.use_motion_blur, sc.render.motion_blur_shutter = on, shutter


# --------------------------------------------------------------------------------------------
# Physics
# --------------------------------------------------------------------------------------------
def collision(ob, thickness_outer=0.02, friction=0.5, damping=0.1, cloth_friction=5.0):
    m = ob.modifiers.new("Collision", "COLLISION")
    cs = ob.collision
    cs.thickness_outer, cs.cloth_friction = thickness_outer, cloth_friction
    cs.friction_factor = friction
    cs.damping = damping
    cs.use_culling = False
    return m


# Calibrated on a 0.43 m icosphere (subdiv 4) at 30 fps. The internal springs carry the volume:
# without them the ball deflates, with values > ~1 it behaves like a rigid ball.
SOFT_PRESETS = {
    #            pressure, tension, compression, bending, mass, internal, quality, damping
    "jelly":    (4.0, 8.0, 8.0, 2.00, 2.0, 0.30, 12, 2.0),   # squeezes through holes, wobbles, recovers
    "squishy":  (0.8, 0.6, 0.6, 0.01, 2.5, 0.15, 15, 3.0),   # stress-ball: big flattening, slow recovery
    "balloon":  (3.0, 5.0, 5.0, 0.20, 0.4, 0.10, 10, 4.0),   # light, round, bouncy
    "rubber":   (2.0, 10.0, 10.0, 2.00, 1.0, 1.50, 10, 6.0),  # firm bounce, small squash
    "stress":   (1.2, 2.0, 2.0, 0.10, 1.5, 0.50, 12, 3.0),   # medium squash
}


def soft_body_pressure(ob, preset="jelly", frame_end=None, self_collision=False, **override):
    """Pressurised soft body (cloth solver + pressure + internal springs): the 'squishy ball' look -
    deforms, squeezes through holes, compresses and recovers its volume. Best on an icosphere."""
    p = dict(zip(("pressure", "tension", "compression", "bending", "mass", "internal", "quality", "damping"),
                 SOFT_PRESETS[preset]))
    p.update(override)
    m = ob.modifiers.new("SoftBody", "CLOTH")
    s, c = m.settings, m.collision_settings
    s.quality = int(p["quality"])
    s.mass = p["mass"]
    s.air_damping = 1.0
    s.tension_stiffness = s.compression_stiffness = p["tension"]
    s.compression_stiffness = p["compression"]
    s.shear_stiffness = p["tension"]
    s.bending_stiffness = p["bending"]
    s.tension_damping = s.compression_damping = s.shear_damping = p["damping"]
    s.use_pressure = True
    s.uniform_pressure_force = p["pressure"]
    s.pressure_factor = 1.0
    s.use_internal_springs = p["internal"] > 0
    s.internal_tension_stiffness = s.internal_compression_stiffness = p["internal"]
    s.internal_spring_max_length = 0.0
    c.collision_quality = 4
    c.distance_min = 0.008
    c.use_self_collision = self_collision
    c.self_distance_min = 0.006
    _cache(m.point_cache, frame_end)
    return m


def smooth_sim(ob, factor=0.8, repeat=8, subsurf=1):
    """Post-simulation polish: volume-preserving Laplacian smoothing (removes collision dents and
    cage facets) + render subdivision. Add AFTER the physics modifier."""
    m = ob.modifiers.new("SimSmooth", "LAPLACIANSMOOTH")
    m.lambda_factor, m.iterations, m.use_volume_preserve = factor, repeat, True
    m.use_normalized = True
    if subsurf:
        add_subsurf(ob, levels=0, render_levels=subsurf)
    return m


def soft_body_classic(ob, stiffness=0.5, mass=1.0, goal=False, friction=0.5, frame_end=None):
    """Blender's classic Soft Body (springs). Good for wobbly jelly with a goal (shape memory)."""
    m = ob.modifiers.new("SoftBodyClassic", "SOFT_BODY")
    s = ob.soft_body
    s.mass, s.friction = mass, friction
    s.use_goal = goal
    if goal:
        s.goal_default, s.goal_spring, s.goal_friction = 0.6, 0.5, 2.0
    s.use_edges, s.use_stiff_quads = True, True
    s.pull = s.push = stiffness
    s.bend = stiffness * 2
    s.use_self_collision = False
    s.use_edge_collision = s.use_face_collision = True
    s.step_min, s.step_max = 10, 300
    _cache(m.point_cache, frame_end)
    return m


CLOTH_PRESETS = {
    #        mass, tension, compression, shear, bending, air
    "silk":   (0.15, 5, 5, 5, 0.05, 1.0),
    "cotton": (0.3, 15, 15, 15, 0.5, 1.0),
    "denim":  (1.0, 40, 40, 40, 10, 1.0),
    "leather": (0.4, 80, 80, 80, 150, 1.0),
    "rubber": (3.0, 15, 15, 15, 25, 1.0),
}


def cloth(ob, preset="cotton", pin_group=None, self_collision=True, frame_end=None):
    mass, ten, comp, shear, bend, air = CLOTH_PRESETS[preset]
    m = ob.modifiers.new("Cloth", "CLOTH")
    s, c = m.settings, m.collision_settings
    s.quality, s.mass, s.air_damping = 8, mass, air
    s.tension_stiffness, s.compression_stiffness, s.shear_stiffness, s.bending_stiffness = ten, comp, shear, bend
    if pin_group:
        s.vertex_group_mass = pin_group
    c.collision_quality, c.distance_min = 3, 0.006
    c.use_self_collision, c.self_distance_min = self_collision, 0.004
    _cache(m.point_cache, frame_end)
    return m


def rigid_world(substeps=20, iterations=20, frame_end=None):
    sc = bpy.context.scene
    if not sc.rigidbody_world:
        with bpy.context.temp_override(scene=sc):
            bpy.ops.rigidbody.world_add()
    rw = sc.rigidbody_world
    if rw.collection is None:
        rw.collection = bpy.data.collections.new("RigidBodyWorld")
    rw.substeps_per_frame, rw.solver_iterations = substeps, iterations
    _cache(rw.point_cache, frame_end)
    return rw


def rigid_body(ob, kind="ACTIVE", mass=1.0, shape="CONVEX_HULL", friction=0.5, bounce=0.2,
               animated=False, margin=0.001):
    rw = rigid_world()
    if ob.name not in rw.collection.objects:
        rw.collection.objects.link(ob)
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        if not ob.rigid_body:
            bpy.ops.rigidbody.object_add()
    rb = ob.rigid_body
    rb.type, rb.mass, rb.collision_shape = kind, mass, shape
    rb.friction, rb.restitution, rb.kinematic = friction, bounce, animated
    rb.use_margin, rb.collision_margin = True, margin
    return rb


def fluid_domain(ob, resolution=96, kind="LIQUID", frame_end=None, cache_dir=None):
    """Mantaflow domain (LIQUID or GAS). Bake is slow on CPU: keep resolution <= 128 for previews."""
    m = ob.modifiers.new("Fluid", "FLUID")
    m.fluid_type = "DOMAIN"
    d = m.domain_settings
    d.domain_type, d.resolution_max = kind, resolution
    d.cache_type = "ALL"
    d.cache_directory = cache_dir or os.path.join(STUDIO_HOME, "cache", "fluid_" + ob.name)
    d.cache_frame_start = bpy.context.scene.frame_start
    d.cache_frame_end = frame_end or bpy.context.scene.frame_end
    if kind == "LIQUID":
        d.use_mesh = True
    ob.display_type = "WIRE"
    return m


def fluid_flow(ob, kind="LIQUID", behavior="INFLOW", velocity=(0, 0, 0)):
    m = ob.modifiers.new("Fluid", "FLUID")
    m.fluid_type = "FLOW"
    f = m.flow_settings
    f.flow_type, f.flow_behavior = kind, behavior
    if any(velocity):
        f.use_initial_velocity, f.velocity_coord = True, velocity
    return m


def fluid_effector(ob):
    m = ob.modifiers.new("Fluid", "FLUID")
    m.fluid_type = "EFFECTOR"
    return m


def wiggy(ob, softness=0.2, mass=6.0, colliders=(), gravity=True, preserve_volume=0.5, zone=1.0, **inputs):
    """XPBD jiggle (RoboDrozd Wiggy GN asset, Blender 5.2+). The object (or its animation) moves; the soft
    zone lags, overshoots and swings back. zone: float weight (1 = whole mesh) or vertex-group name."""
    path = os.path.join(STUDIO_HOME, "assets", "wiggy.blend")
    if "Wiggy 0.2.1" not in bpy.data.node_groups:
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.node_groups = ["Wiggy 0.2.1"]
    ng = bpy.data.node_groups["Wiggy 0.2.1"]
    m = ob.modifiers.new("Wiggy", "NODES")
    m.node_group = ng
    vals = {"Softness": softness, "Mass": mass, "Gravity": gravity, "Preserve Volume": preserve_volume}
    vals.update({k.replace("_", " "): v for k, v in inputs.items()})
    for i, col in enumerate(colliders[:4], 1):
        vals[f"Collider {i}"] = col
    if isinstance(zone, str):
        set_gn_input(m, "Zone", attribute=zone)
    else:
        vals["Zone"] = float(zone)
    for k, v in vals.items():
        set_gn_input(m, k, v)
    return m


def set_gn_input(mod, name, value=None, attribute=None):
    """Set a Geometry Nodes modifier input by its interface name (Blender 5.2+ `properties.inputs` API,
    falls back to the 4.x/5.0 IDProperty API). First socket with that name wins."""
    ident = next((it.identifier for it in mod.node_group.interface.items_tree
                  if it.item_type == "SOCKET" and it.in_out == "INPUT" and it.name == name), None)
    if ident is None:
        return False
    props = getattr(mod, "properties", None)
    if props is not None and hasattr(props, "inputs"):
        sock = getattr(props.inputs, ident)
        if attribute is not None:
            sock.type, sock.attribute_name = "ATTRIBUTE", attribute
        else:
            try:
                sock.value = value
            except TypeError:
                sock.value = type(sock.value)(value)
        return True
    if attribute is not None:
        mod[ident + "_use_attribute"], mod[ident + "_attribute_name"] = True, attribute
    else:
        mod[ident] = value
    return True


def _cache(pc, frame_end=None):
    sc = bpy.context.scene
    pc.frame_start = sc.frame_start
    pc.frame_end = frame_end or sc.frame_end


def bake_physics(verbose=True):
    """Bake every point cache (cloth, soft body, rigid body, particles) by stepping the timeline -
    the robust headless method (works without a 3D View). Returns seconds spent."""
    sc = bpy.context.scene
    t = time.time()
    with bpy.context.temp_override(scene=sc):
        try:
            bpy.ops.ptcache.free_bake_all()
        except Exception:
            pass
    for f in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(f)
        if verbose and (f % 10 == 0 or f == sc.frame_end):
            log(f"sim frame {f}/{sc.frame_end}  ({time.time() - t:.1f}s)")
    with bpy.context.temp_override(scene=sc):
        try:
            bpy.ops.ptcache.bake_all(bake=True)
        except Exception as e:
            log("bake_all note:", e)
    sc.frame_set(sc.frame_start)
    return time.time() - t


def bake_fluids():
    sc = bpy.context.scene
    for ob in sc.objects:
        for m in ob.modifiers:
            if m.type == "FLUID" and m.fluid_type == "DOMAIN":
                with bpy.context.temp_override(scene=sc, object=ob, active_object=ob):
                    bpy.ops.fluid.bake_all()


# --------------------------------------------------------------------------------------------
# Render
# --------------------------------------------------------------------------------------------
QUALITY = {
    # samples, percentage, max bounces, transmission bounces, caustics
    "draft":   (16, 50, 6, 8, False),
    "tiktok":  (16, 50, 6, 8, False),   # series production: 540x960 + OIDN, upscaled to 1080x1920
    "preview": (32, 100, 8, 10, False),
    "final":   (128, 100, 12, 16, True),
    "glass":   (256, 100, 16, 32, True),
}


def render_quality(preset="preview", motion_blur_on=False, persistent=True):
    sc = bpy.context.scene
    samples, pct, maxb, transb, caustics = QUALITY[preset]
    sc.render.resolution_percentage = pct
    if sc.render.engine == "CYCLES":
        cy = sc.cycles
        cy.samples = samples
        cy.max_bounces, cy.transmission_bounces, cy.transparent_max_bounces = maxb, transb, transb
        cy.glossy_bounces = min(maxb, 8)
        cy.caustics_reflective = cy.caustics_refractive = caustics
        cy.blur_glossy = 0.5 if not caustics else 0.0
        sc.render.use_persistent_data = persistent
    motion_blur(motion_blur_on)


def render_frames(out_dir, start=None, end=None, step=1, fmt="PNG"):
    """Render an image sequence (resumable: existing frames are skipped). Returns list of paths."""
    sc = bpy.context.scene
    os.makedirs(out_dir, exist_ok=True)
    sc.render.image_settings.file_format = fmt
    if fmt == "PNG":
        sc.render.image_settings.color_mode = "RGB"
        sc.render.image_settings.color_depth = "8"
    paths, t0 = [], time.time()
    frames = list(range(start or sc.frame_start, (end or sc.frame_end) + 1, step))
    for i, f in enumerate(frames):
        p = os.path.join(out_dir, f"frame_{f:05d}.png")
        paths.append(p)
        if os.path.exists(p) and os.path.getsize(p) > 0:
            continue
        sc.frame_set(f)
        sc.render.filepath = p
        tf = time.time()
        bpy.ops.render.render(write_still=True)
        el = time.time() - t0
        log(f"render {i + 1}/{len(frames)} frame {f}  {time.time() - tf:.1f}s  "
            f"(eta {el / (i + 1) * (len(frames) - i - 1) / 60:.1f} min)")
    return paths


def render_still(path, frame=None):
    sc = bpy.context.scene
    if frame:
        sc.frame_set(frame)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def save(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path))
    return path


def report(**extra):
    sc = bpy.context.scene
    d = {"blender": bpy.app.version_string, "engine": sc.render.engine,
         "resolution": [sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage],
         "fps": sc.render.fps, "frames": [sc.frame_start, sc.frame_end],
         "objects": len(sc.objects), "materials": len(bpy.data.materials)}
    d.update(extra)
    print("@@JSON@@" + json.dumps(d, default=str), flush=True)
    return d


# --------------------------------------------------------------------------------------------
# Standard scene-script driver
# --------------------------------------------------------------------------------------------
def args(**defaults):
    """Parse the standard scene flags after '--':
    --seconds --fps --quality draft|preview|final|glass --pct N --stills 1,30,60 --sim-only
    --out DIR --loop none|pingpong --slowmo X. Extra keyword defaults become extra --flags."""
    import argparse
    import sys
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=defaults.pop("seconds", 5.0))
    ap.add_argument("--fps", type=int, default=defaults.pop("fps", 30))
    ap.add_argument("--quality", default=defaults.pop("quality", "preview"))
    ap.add_argument("--pct", type=int, default=0)
    ap.add_argument("--stills", default="")
    ap.add_argument("--sim-only", action="store_true")
    ap.add_argument("--loop", default=defaults.pop("loop", "none"))
    ap.add_argument("--slowmo", type=float, default=defaults.pop("slowmo", 1.0))
    ap.add_argument("--out", default=defaults.pop("out", None))
    for k, v in defaults.items():
        ap.add_argument("--" + k.replace("_", "-"), type=type(v), default=v)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return ap.parse_args(argv)


def track(ob, step=3):
    """[(frame, centre_z, width_x, height_z)] of an evaluated (simulated) object."""
    sc, out = bpy.context.scene, []
    for f in range(sc.frame_start, sc.frame_end + 1, step):
        sc.frame_set(f)
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        pts = [ev.matrix_world @ v.co for v in ev.data.vertices] or [ev.matrix_world.translation]
        zs, xs = [p.z for p in pts], [p.x for p in pts]
        out.append((f, round(sum(zs) / len(zs), 3), round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3)))
    sc.frame_set(sc.frame_start)
    return out


def finish(a, slug, watch=(), has_physics=True):
    """Bake → (sim report) → stills or frames → MP4 → probe. Call at the end of a scene script."""
    import subprocess
    import sys
    out = a.out or os.path.join(STUDIO_HOME, "renders", slug)
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    sim = bake_physics() if has_physics else 0.0
    tracks = {ob.name: track(ob) for ob in watch}
    for n, t in tracks.items():
        log(f"track {n} (frame, z, width, height): {t}")
    save(os.path.join(out, f"{slug}.blend"))
    if a.sim_only:
        return report(sim_seconds=round(sim, 1), tracks=tracks)
    render_quality(a.quality)
    if a.pct:
        bpy.context.scene.render.resolution_percentage = a.pct
    if a.stills:
        paths = [render_still(os.path.join(out, f"still_{int(f):04d}.png"), int(f)) for f in a.stills.split(",")]
        return report(stills=paths)
    render_frames(os.path.join(out, "frames"))
    mp4 = os.path.join(out, f"{slug}_1080x1920.mp4")
    edit = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tiktok_edit.py")
    cmd = ["python3", edit, "encode", os.path.join(out, "frames"), mp4, "--fps", str(a.fps), "--loop", a.loop]
    if a.slowmo != 1:
        cmd += ["--slowmo", str(a.slowmo), "--interp"]
    subprocess.run(cmd, check=True)
    info = json.loads(subprocess.run(["python3", edit, "probe", mp4], capture_output=True, text=True,
                                     check=True).stdout)
    return report(sim_seconds=round(sim, 1), total_seconds=round(time.time() - t0, 1), video=info)
