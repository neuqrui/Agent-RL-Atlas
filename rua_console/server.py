"""One local browser session, one long-lived simulator process per scene."""

import atexit
import base64
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import mimetypes
from pathlib import Path
import shlex
import subprocess
import threading
import time
from urllib.parse import urlsplit
from .timing import RunTimer, export, now as clock
from .trace_store import Store

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "rua_console/static"
SCENES = json.loads((STATIC / "scenes.json").read_text())
PORT = int(os.getenv("RUA_PORT", "8836"))
HOSTS = {f"{h}:{PORT}" for h in ["127.0.0.1", "localhost"]}


def command(scene, width=1280):
    args = [
        "bash",
        "rua_console/worker/start.sh",
        scene["suite"],
        str(scene["task"]),
        str(scene["seed"]),
        str(width),
    ]
    return host_command(*args)


def host_command(*args):
    host = os.getenv("RUA_SSH")
    if not host:
        return args
    remote = os.environ["RUA_REMOTE_DIR"]
    if not remote.startswith("/") or host.startswith("-"):
        raise ValueError("Set an SSH alias and absolute remote project directory")
    return [
        "ssh",
        "-T",
        "-o",
        "BatchMode=yes",
        "-o",
        "ConnectTimeout=12",
        "-o",
        "ServerAliveInterval=10",
        host,
        "cd " + shlex.quote(remote) + " && exec " + shlex.join(args),
    ]


class Room:
    def __init__(self):
        self.lock = threading.RLock()
        self.proc = None
        self.generation = 0
        self.frames = {}

        self.state = {}
        self.history = []
        self.traces = Store(self.history, host_command, self.lock)
        self.timer = RunTimer()
        self.width = 1280

    def close(self):
        with self.lock:
            proc, self.proc = self.proc, None
            if proc is not None:
                if proc.stdin:
                    proc.stdin.close()
                try:
                    proc.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    try:
                        proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()

    def load(self, index):
        if index not in range(len(SCENES)):
            raise ValueError("Unknown scene")
        self.close()
        with self.lock:
            self.generation += 1
            self.traces.live = None
            self.traces.version += 1
            self.timer = RunTimer()
            self.frames.clear()

            self.state = dict(
                scene=index,
                phase="loading",
                seq=0,
                generation=self.generation,
                chat=[],
                step=0,
                turn=0,
                count=0,
                total_steps=0,
                activity=[],
            )
            self.proc = subprocess.Popen(
                command(SCENES[index], self.width),
                cwd=ROOT,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
                bufsize=1,
            )
            threading.Thread(target=self.read, args=(self.proc,), daemon=True).start()

    def chat(self, who, text):
        if text:
            self.state["chat"].append([who, str(text)[:2000]])
            self.state["chat"] = self.state["chat"][-60:]

    def read(self, proc):
        try:
            for line in proc.stdout:
                if not line.startswith("RUA "):
                    continue
                event = json.loads(line[4:])
                with self.lock:
                    if self.proc is not proc:
                        return
                    self.receive(event, len(line))
        finally:
            with self.lock:
                if self.proc is proc:
                    self.state["phase"] = "error"
                    self.chat("系统", "仿真进程已退出，请检查终端日志后重新载入。")

    def receive(self, e, size=0):
        s = self.state
        k = e["kind"]
        at = clock()
        self.timer.receive(e, at, size)
        if k.startswith("trace_"):
            self.traces.apply(e)
            return
        if k == "frame":
            for cam in ["head", "wrist"]:
                if cam in e:
                    self.frames[cam] = base64.b64decode(e[cam])
            s.update(
                step=e["step"],
                seq=s["seq"] + 1,
                opening=e["opening"],
                xyz=e["xyz"],
                width=e["width"],
            )
        elif k == "ready":
            s.update(
                phase="ready",
                limit=e["limit"],
                task=e["task"],
                model=e["model"],
                locator=e["locator"],
            )
        elif k in ("running", "paused"):
            if s["phase"] != "ending":
                s["phase"] = k
        elif k == "turn":
            s["turn"] = e["num"]
        elif k == "tool":
            s["tool"] = e["tool"] + " " + e["target"]
            s.setdefault("activity", []).append(s["tool"])
            s["activity"] = s["activity"][-60:]
        elif k == "reply":
            self.chat("模型", e["text"])
        elif k == "note":
            self.chat("系统", e["message"])
        elif k in ("done", "aborted", "error"):
            s["phase"] = (
                "error" if k == "error" and not e.get("recoverable") else "ready"
            )
            s["tool"] = ""
            s.update(count=e.get("number", 0), total_steps=e.get("total_steps", 0))
            result = (
                {True: "success", False: "unsolved", None: "custom"}[e.get("score")]
                if k == "done"
                else k
            )
            row = self.timer.freeze(
                at,
                run=e.get("run"),
                scene=s.get("scene"),
                planner=s.get("model"),
                date=time.strftime("%Y-%m-%d %H:%M:%S"),
                world=e.get("world"),
                order=s["count"],
                result=result,
                steps=s.get("step"),
            )
            if row:
                self.history.append(row)
                self.traces.version += 1
            if k == "error":
                self.chat("系统", e.get("message", "推理错误"))
            elif k == "aborted":
                self.chat("系统", "已停止，保留当前场景。")
            else:
                self.chat("模型", e.get("summary") or "本轮已结束。")
                self.chat(
                    "环境",
                    {
                        True: "任务达标",
                        False: "未达标",
                        None: "自定义目标，请核对画面。",
                    }[e.get("score")],
                )

    def send(self, cmd, **extra):
        if not self.proc or self.proc.poll() is not None:
            raise ValueError("Worker disconnected")
        self.proc.stdin.write(json.dumps(dict(cmd=cmd, sent=clock(), **extra)) + "\n")
        self.proc.stdin.flush()

    def act(self, d):
        with self.lock:
            s = self.state
            if d.get("generation") != self.generation:
                raise ValueError("场景已变更，请刷新")
            cmd = d["cmd"]
            busy = s["phase"] in ("running", "paused")
            if (
                cmd == "quality"
                and s["phase"] == "ready"
                and d.get("width") in (640, 960, 1280)
            ):
                self.width = d["width"]
                self.send(cmd, width=self.width)
                return
            if cmd == "load" and s["phase"] in ("ready", "error", "loading"):
                self.load(int(d["scene"]))
                return
            if cmd in ("run", "redirect") and (
                busy if cmd == "redirect" else s["phase"] == "ready"
            ):
                text = d.get("text", "").strip()
                if not 1 <= len(text) <= 350:
                    raise ValueError("请输入 1–350 个字符")
                at = clock()
                self.send(cmd, text=text)
                if cmd == "run":
                    self.timer.begin(at)
                    self.timer.dispatch(at)
                    self.traces.live = None
                    self.traces.version += 1
                    s.update(step=0, turn=0, activity=[], tool="")
                s.update(phase="running")
                self.chat("用户", text)
                return
            if (
                (cmd == "pause" and s["phase"] == "running")
                or (cmd == "resume" and s["phase"] == "paused")
                or (cmd == "stop" and busy)
            ):
                self.send(cmd)
                if cmd == "stop":
                    s["phase"] = "ending"
                return
            raise ValueError("执行状态已改变，请重试")

    def heartbeat(self):
        while True:
            time.sleep(1)
            with self.lock:
                if self.state.get("phase") not in ("error", "loading"):
                    try:
                        self.send("ping")
                    except OSError:
                        pass
                    except ValueError:
                        pass

    def snapshot(self):
        with self.lock:
            s = self.state
            return json.dumps(
                dict(
                    s,
                    timing=self.timer.snapshot(clock()),
                    recent=self.history[-6:],
                    via_ssh=bool(os.getenv("RUA_SSH")),
                    trace_count=len(self.history),
                    trace_rev=self.traces.version,
                    trace_run=self.traces.live["run"] if self.traces.live else None,
                )
            ).encode()


room = Room()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, body, mime="application/json", code=200):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", mime)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if self.headers.get("Host") not in HOSTS:
            return self.send_error(403)
        name = urlsplit(self.path).path.strip("/") or "index.html"
        if name == "traces":
            with room.lock:
                items = room.traces.list()
            return self.reply(items)
        if name.startswith("trace/"):
            return room.traces.get(self, "/" + name)
        if name == "timings.csv":
            with room.lock:
                data = export(room.history)
            return self.reply(data, "text/csv;charset=utf-8")
        if name == "state":
            return self.reply(room.snapshot())
        if name in ("head", "wrist"):
            with room.lock:
                data = room.frames.get(name)
            if data:
                return self.reply(data, "image/jpeg")
            return self.send_error(404)
        file = (STATIC / name).resolve()
        if not file.is_relative_to(STATIC) or not file.is_file():
            return self.send_error(404)
        self.reply(
            file.read_bytes(),
            mimetypes.guess_type(file.name)[0] or "application/octet-stream",
        )

    def do_POST(self):
        host = self.headers.get("Host")
        if (
            host not in HOSTS
            or self.headers.get("Origin") != "http://" + host
            or self.headers.get("X-RUA") != "console"
        ):
            return self.send_error(403)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 32768:
                raise ValueError("Bad payload size")
            body = self.rfile.read(n)
            if self.path == "/cmd":
                room.act(json.loads(body))
                return self.reply({"ok": True})
            if self.path.startswith("/voice/"):
                from rua_console import voice

                return self.reply(voice.handle(self.path, body))
            return self.send_error(404)
        except Exception as exc:
            self.reply({"error": str(exc)[:180]}, code=400)


if __name__ == "__main__":
    http = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    atexit.register(room.close)
    room.load(int(os.getenv("RUA_SCENE", "0")))
    threading.Thread(target=room.heartbeat, daemon=True).start()
    print(f"http://127.0.0.1:{PORT}/", flush=True)
    http.serve_forever()
