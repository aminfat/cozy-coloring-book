"""Run a scene script with bpy + studio_lib importable.  studio run scene.py [-- script args]"""
import os
import runpy
import sys

LIB = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, LIB)
import bpy  # noqa: F401,E402
import addon_utils  # noqa: E402

addon_utils.enable("cycles", default_set=True)
if len(sys.argv) < 2:
    sys.exit("usage: studio run SCENE.py [-- args]")
script = os.path.abspath(sys.argv[1])
rest = sys.argv[2:]
sys.argv = ["blender", "-b", "-P", script] + (rest if rest[:1] == ["--"] else ["--"] + rest)
sys.path.insert(0, os.path.dirname(script))
runpy.run_path(script, run_name="__main__")
