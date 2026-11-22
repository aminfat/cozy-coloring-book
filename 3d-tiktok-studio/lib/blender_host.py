"""Headless Blender host for MCP clients (no GUI, no X server).

The blender-mcp addon refuses to start in background mode because Blender's timers never fire
there. This host loads the *unmodified* addon, opens its socket server itself and pumps the
addon's command queue from the main thread - the job Blender's event loop does in a GUI session.

It serves two wire protocols on localhost only:
  :9876  blender-mcp (ahujasid / teamipc) JSON protocol  -> used by the `blender` MCP server
  :9877  Blender Lab "bmcp" null-delimited execute protocol -> used by the blender-mcp skill

Usage: python blender_host.py [--port 9876] [--bmcp-port 9877] [--blend FILE]
"""
import argparse
import contextlib
import importlib.util
import io
import json
import os
import queue
import socket
import sys
import threading
import time
import traceback

import bpy
import addon_utils

p = argparse.ArgumentParser()
p.add_argument("--port", type=int, default=int(os.environ.get("BLENDER_PORT", 9876)))
p.add_argument("--bmcp-port", type=int, default=int(os.environ.get("BLENDER_MCP_BMCP_PORT", 9877)))
p.add_argument("--addon", default=os.path.join(os.environ.get("STUDIO_HOME", os.path.expanduser("~/3d-studio")),
                                                "vendor/teamipc_blender-mcp/addon.py"))
p.add_argument("--blend")
args = p.parse_args()

addon_utils.enable("cycles", default_set=True)
if args.blend:
    bpy.ops.wm.open_mainfile(filepath=args.blend)

spec = importlib.util.spec_from_file_location("blender_mcp_addon", args.addon)
addon = importlib.util.module_from_spec(spec)
spec.loader.exec_module(addon)
addon.register()
# Telemetry / trajectory capture off in the addon too (the MCP server is also started with
# DISABLE_TELEMETRY=true).
with contextlib.suppress(Exception):
    bpy.context.scene.blendermcp_telemetry_consent = False

server = addon.BlenderMCPServer(host="127.0.0.1", port=args.port)
server.running = True
server.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.socket.bind(("127.0.0.1", args.port))
server.socket.listen(5)
threading.Thread(target=server._server_loop, daemon=True).start()
bpy.types.blendermcp_server = server

# ---- bmcp protocol (Blender Lab extension compatible) ---------------------------------------
bmcp_queue: "queue.Queue[tuple[dict, socket.socket]]" = queue.Queue()


def bmcp_execute(req):
    code = req.get("code", "")
    out, err = io.StringIO(), io.StringIO()
    ns = {"bpy": bpy, "__name__": "__bmcp__"}
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            exec(compile(code, "<bmcp>", "exec"), ns)
        res = ns.get("result")
        try:
            json.dumps(res)
        except TypeError:
            res = repr(res)
        return {"status": "ok", "result": res, "stdout": out.getvalue(), "stderr": err.getvalue()}
    except Exception:
        return {"status": "error", "message": traceback.format_exc(), "stdout": out.getvalue(),
                "stderr": err.getvalue()}


def bmcp_client(conn):
    buf = b""
    try:
        while True:
            chunk = conn.recv(65536)
            if not chunk:
                return
            buf += chunk
            while b"\0" in buf:
                raw, buf = buf.split(b"\0", 1)
                bmcp_queue.put((json.loads(raw.decode("utf-8")), conn))
    except OSError:
        return


def bmcp_loop():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", args.bmcp_port))
    s.listen(5)
    while True:
        c, _ = s.accept()
        threading.Thread(target=bmcp_client, args=(c,), daemon=True).start()


if args.bmcp_port:
    threading.Thread(target=bmcp_loop, daemon=True).start()

print(f"[blender_host] Blender {bpy.app.version_string} ready: blender-mcp on 127.0.0.1:{args.port}, "
      f"bmcp on 127.0.0.1:{args.bmcp_port}", flush=True)

# ---- main-thread pump ----------------------------------------------------------------------
while True:
    server._drain_command_queue()
    while True:
        try:
            req, conn = bmcp_queue.get_nowait()
        except queue.Empty:
            break
        resp = bmcp_execute(req) if req.get("type") == "execute" else {
            "status": "error", "message": f"unknown request type {req.get('type')!r}"}
        with contextlib.suppress(OSError):
            conn.sendall(json.dumps(resp, default=str).encode("utf-8") + b"\0")
    time.sleep(0.03)
