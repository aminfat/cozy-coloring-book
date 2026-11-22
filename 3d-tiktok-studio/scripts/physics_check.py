"""Bake each solver on a tiny scene and check that something actually moved. Prints @@JSON@@{...}."""
import json
import os
import tempfile
import time
import traceback

import bpy

import studio_lib as S

results = {}


def check(name, build, test):
    t = time.time()
    try:
        S.new_scene(seconds=1.5, fps=24, engine="CYCLES", samples=1)
        obj = build()
        if name != "fluid":
            S.bake_physics(verbose=False)
        ok, detail = test(obj)
        results[name] = {"ok": bool(ok), "detail": f"{detail} ({time.time() - t:.1f}s)"}
    except Exception as e:
        traceback.print_exc()
        results[name] = {"ok": False, "detail": f"{type(e).__name__}: {e}"}


def z_at(ob, f):
    bpy.context.scene.frame_set(f)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    if ev.type == "MESH" and len(ev.data.vertices):
        zs = [(ev.matrix_world @ v.co).z for v in ev.data.vertices]
        return sum(zs) / len(zs), max(zs) - min(zs)
    return ev.matrix_world.translation.z, 0


def rigid():
    fl = S.cube("Floor", (4, 4, 0.2), (0, 0, -0.1)); S.rigid_body(fl, "PASSIVE", shape="BOX")
    c = S.cube("Box", (0.3, 0.3, 0.3), (0, 0, 1.5)); S.rigid_body(c, "ACTIVE", 1.0, "BOX")
    return c


def soft_p():
    fl = S.plane("Floor", 4); S.collision(fl)
    b = S.sphere("Ball", 0.3, 3, (0, 0, 0.8)); S.soft_body_pressure(b, "jelly")
    return b


def soft_c():
    fl = S.plane("Floor", 4); S.collision(fl)
    b = S.sphere("Ball", 0.3, 3, (0, 0, 0.8)); S.soft_body_classic(b, 0.5)
    return b


def cloth_():
    S.collision(S.uv_sphere("Ball", 0.4, 32, 16, (0, 0, 0.4)))
    p = S.plane("Sheet", 1.6, (0, 0, 1.2), subdiv=20); S.cloth(p, "cotton", self_collision=False)
    return p


def fluid_build():
    dom = S.cube("Domain", (1, 1, 1), (0, 0, 0.5))
    cache = tempfile.mkdtemp(prefix="fluid_")
    S.fluid_domain(dom, resolution=24, cache_dir=cache, frame_end=8)
    src = S.uv_sphere("Src", 0.15, 16, 8, (0, 0, 0.8)); S.fluid_flow(src, behavior="GEOMETRY")
    bpy.context.scene.frame_end = 8
    S.bake_fluids()
    return dom, cache


def fluid_test(o):
    dom, cache = o
    files = sum(len(f) for _, _, f in os.walk(cache))
    bpy.context.scene.frame_set(8)
    ev = dom.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return files > 0 and len(ev.data.vertices) > 8, f"{files} cache files, liquid mesh {len(ev.data.vertices)} verts"


def wiggy_build():
    b = S.sphere("Jelly", 0.3, 3, (0, 0, 0.5))
    S.key(b, "location", 1, (0, 0, 0.5)); S.key(b, "location", 8, (0.6, 0, 0.5), interp="LINEAR")
    S.wiggy(b, softness=0.2, mass=6.0)
    return b


def wiggy_test(b):
    cx = []
    for f in range(8, 36):
        bpy.context.scene.frame_set(f)
        ev = b.evaluated_get(bpy.context.evaluated_depsgraph_get())
        xs = [(ev.matrix_world @ v.co).x for v in ev.data.vertices]
        cx.append(sum(xs) / len(xs))
    over = max(cx) - 0.6
    return over > 0.005 and abs(cx[-1] - 0.6) < 0.02, f"overshoot +{over * 1000:.0f} mm then settles at {cx[-1]:.3f} m (target 0.600)"


import subprocess
import sys

ALL = ["rigid_body", "soft_body_pressure", "soft_body_classic", "cloth", "fluid", "wiggy_xpbd"]
only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
if only is None:  # parent: run every solver in its own process (a solver crash can't hide the others)
    lib = os.path.dirname(S.__file__)
    for name in ALL:
        r = subprocess.run([sys.executable, os.path.join(lib, "run_scene.py"), os.path.abspath(__file__),
                            "--", "--only", name], capture_output=True, text=True, timeout=600)
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@@JSON@@")]
        if line:
            results.update(json.loads(line[-1][8:]))
        else:
            err = [ln for ln in (r.stdout + r.stderr).splitlines() if "Error" in ln or "error" in ln][-2:]
            results[name] = {"ok": False, "detail": f"process crashed (exit {r.returncode}): {' | '.join(err)}"}
    print("@@JSON@@" + json.dumps(results), flush=True)
    sys.exit(0)

if only == "rigid_body": check("rigid_body", rigid, lambda o: (z_at(o, 30)[0] < 0.3, f"box z 1.50 → {z_at(o, 30)[0]:.2f} m"))
if only == "soft_body_pressure": check("soft_body_pressure", soft_p,
      lambda o: (z_at(o, 30)[0] < 0.5, f"ball z 0.80 → {z_at(o, 30)[0]:.2f} m, min height {min(z_at(o, f)[1] for f in range(10, 30)):.2f} (rest 0.60)"))
if only == "soft_body_classic": check("soft_body_classic", soft_c, lambda o: (z_at(o, 30)[0] < 0.6, f"ball z 0.80 → {z_at(o, 30)[0]:.2f} m"))
if only == "cloth": check("cloth", cloth_, lambda o: (z_at(o, 30)[1] > 0.2, f"sheet drape height 0 → {z_at(o, 30)[1]:.2f} m"))
if only == "fluid": check("fluid", fluid_build, fluid_test)
if only == "wiggy_xpbd": check("wiggy_xpbd", wiggy_build, wiggy_test)
print("@@JSON@@" + json.dumps(results), flush=True)
