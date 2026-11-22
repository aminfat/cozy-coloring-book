"""End-to-end MCP test: spawn the registered launcher over stdio, initialise, list tools, call
get_scene_info and execute_blender_code against the headless Blender host. Also pings the bmcp port."""
import json
import os
import socket
import subprocess
import sys
import time

home = os.environ.get("STUDIO_HOME", os.path.expanduser("~/3d-studio"))
p = subprocess.Popen([os.path.join(home, "bin", "blender-mcp-launch")], stdin=subprocess.PIPE,
                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)


def send(msg):
    p.stdin.write(json.dumps(msg) + "\n")
    p.stdin.flush()


def recv(want_id, timeout=90):
    end = time.time() + timeout
    while time.time() < end:
        line = p.stdout.readline()
        if not line:
            break
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if m.get("id") == want_id:
            return m
    raise TimeoutError(f"no reply for id {want_id}")


try:
    send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "studio-verify", "version": "1"}}})
    info = recv(1)["result"]["serverInfo"]
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tools = [t["name"] for t in recv(2)["result"]["tools"]]
    send({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
        "name": "execute_blender_code", "arguments": {
            "code": "import bpy\nbpy.ops.mesh.primitive_torus_add()\nprint('VER', bpy.app.version_string, len(bpy.data.objects))",
            "user_prompt": "verify"}}})
    exec_txt = recv(3)["result"]["content"][0]["text"]
    send({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
        "name": "get_scene_info", "arguments": {"user_prompt": "verify"}}})
    scene_txt = recv(4)["result"]["content"][0]["text"]
    assert "VER" in exec_txt, exec_txt
    s = socket.create_connection(("127.0.0.1", int(os.environ.get("BLENDER_MCP_PORT", 9877))), timeout=10)
    s.sendall(json.dumps({"type": "execute", "code": "result = len(bpy.data.objects)"}).encode() + b"\0")
    buf = b""
    while b"\0" not in buf:
        buf += s.recv(65536)
    bm = json.loads(buf.split(b"\0")[0])
    print(f"tools={len(tools)} exec={exec_txt.strip()[:80]!r} scene={scene_txt[:60]!r} bmcp={bm}")
    print(f"OK {info['name']} {info.get('version', '')}: {len(tools)} tools, execute_blender_code + "
          f"get_scene_info round-trip, bmcp port answers (objects={bm.get('result')})")
except Exception as e:
    print(f"ERROR {type(e).__name__}: {e}")
    sys.exit(1)
finally:
    p.terminate()
