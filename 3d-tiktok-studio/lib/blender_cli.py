"""Blender command-line emulation on top of the `bpy` Python module.

Supports the flags headless pipelines use, processed left to right like Blender does:
  -b/--background  --factory-startup  FILE.blend  -P/--python FILE  --python-expr EXPR
  --python-exit-code N  -E/--engine  -o/--render-output  -F/--render-format  -x/--use-extension
  -s/--frame-start  -e/--frame-end  -j/--frame-jump  -f/--render-frame N  -a/--render-anim
  -t/--threads N  -v/--version  --  (everything after is left in sys.argv for the script)
Ignored for compatibility: --online-mode, --offline-mode, --addons, -noaudio, --log*, -d.
"""
import os
import runpy
import sys
import traceback

argv = sys.argv[1:]
if any(a in ("-v", "--version") for a in argv[: argv.index("--") if "--" in argv else None]):
    import bpy
    print(f"Blender {bpy.app.version_string} (bpy module)")
    sys.exit(0)

import bpy  # noqa: E402
import addon_utils  # noqa: E402

for mod in ("cycles",):
    try:
        addon_utils.enable(mod, default_set=True)
    except Exception:
        pass

# Blender keeps the full command line in sys.argv; scripts read the part after "--".
sys.argv = ["blender"] + argv
exit_code_on_error = 0
i = 0
IGNORED_WITH_VALUE = {"--addons", "--log", "--log-level", "--log-file", "--env-system-scripts",
                      "--command"}
IGNORED = {"-b", "--background", "--online-mode", "--offline-mode", "-noaudio", "--noaudio",
           "-d", "--debug", "--disable-autoexec", "-y", "--enable-autoexec", "--quiet", "-q",
           "--factory-startup"}


def scene():
    return bpy.context.scene


def run_python(path):
    path = os.path.abspath(path)
    sys.path.insert(0, os.path.dirname(path))
    try:
        runpy.run_path(path, run_name="__main__")
    except SystemExit as e:
        if e.code not in (None, 0):
            raise


def fail(exc):
    traceback.print_exc()
    if exit_code_on_error:
        sys.exit(exit_code_on_error)


while i < len(argv):
    a = argv[i]
    nxt = argv[i + 1] if i + 1 < len(argv) else None
    if a == "--":
        break
    if a in IGNORED:
        i += 1
        continue
    if a in IGNORED_WITH_VALUE:
        i += 2
        continue
    try:
        if a == "--python-exit-code":
            exit_code_on_error = int(nxt); i += 2; continue
        if a in ("-P", "--python"):
            run_python(nxt); i += 2; continue
        if a == "--python-expr":
            exec(compile(nxt, "<python-expr>", "exec"), {"__name__": "__main__"}); i += 2; continue
        if a in ("-E", "--engine"):
            scene().render.engine = nxt; i += 2; continue
        if a in ("-o", "--render-output"):
            scene().render.filepath = nxt; i += 2; continue
        if a in ("-F", "--render-format"):
            scene().render.image_settings.file_format = nxt; i += 2; continue
        if a in ("-x", "--use-extension"):
            scene().render.use_file_extension = bool(int(nxt)); i += 2; continue
        if a in ("-s", "--frame-start"):
            scene().frame_start = int(nxt); i += 2; continue
        if a in ("-e", "--frame-end"):
            scene().frame_end = int(nxt); i += 2; continue
        if a in ("-j", "--frame-jump"):
            scene().frame_step = int(nxt); i += 2; continue
        if a in ("-t", "--threads"):
            n = int(nxt)
            scene().render.threads_mode = "AUTO" if n == 0 else "FIXED"
            if n:
                scene().render.threads = n
            i += 2; continue
        if a in ("-f", "--render-frame"):
            sc = scene()
            for part in nxt.split(","):
                if ".." in part:
                    lo, hi = part.split("..")
                    frames = range(int(lo or sc.frame_start), int(hi or sc.frame_end) + 1)
                else:
                    frames = [sc.frame_end if part == "-0" else int(part)]
                for f in frames:
                    sc.frame_set(f)
                    base = sc.render.filepath
                    sc.render.filepath = sc.render.frame_path(frame=f)
                    bpy.ops.render.render(write_still=True)
                    sc.render.filepath = base
            i += 2; continue
        if a in ("-a", "--render-anim"):
            bpy.ops.render.render(animation=True); i += 1; continue
        if a.endswith(".blend") and not a.startswith("-"):
            bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a)); i += 1; continue
        print(f"blender shim: ignoring unsupported argument {a!r}", file=sys.stderr)
        i += 1
    except SystemExit:
        raise
    except Exception as exc:  # mirror --python-exit-code semantics
        fail(exc)
        i += 2 if nxt is not None and a.startswith("-") and a not in ("-a", "--render-anim") else 1

sys.exit(0)
