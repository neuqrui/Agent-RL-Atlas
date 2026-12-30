"""Local trace delivery. Only allow artifacts of runs seen by this console."""

from functools import lru_cache
import json
import subprocess
import threading
from .worker.archive import FRAME, RUN

downloads = threading.BoundedSemaphore(3)


@lru_cache(maxsize=90)
def fetch(cmd):
    with downloads:
        out = subprocess.run(cmd, check=True, capture_output=True, timeout=28)
    return out.stdout


class Store:
    def __init__(self, history, command, lock):
        self.history, self.command, self.lock = history, command, lock
        self.live = None
        self.version = 0

    def apply(self, d):
        k = d["kind"]
        if not RUN.fullmatch(d["run"]):
            return
        if k == "trace_input" and (not self.live or self.live["run"] != d["run"]):
            self.live = dict(
                run=d["run"],
                records=[],
                tools=d["tools"],
                metrics=[],
                messages=[],
                live=True,
            )
        if not self.live or self.live["run"] != d["run"]:
            return
        if k == "trace_input":
            self.live["records"].append(d["record"])
        elif k == "trace_output":
            for row in reversed(self.live["records"]):
                if row["index"] == d["index"]:
                    row.update(output=d["output"], finish_reason=d["finish_reason"])
                    break
        elif k == "trace_metric":
            self.live["metrics"].append(d["metric"])
        self.version += 1

    def list(self):
        items = [
            dict(
                run=r["run"],
                date=r["date"],
                scene=r["scene"],
                planner=r.get("planner"),
                result=r.get("result"),
            )
            for r in reversed(self.history)
            if r.get("run")
        ]
        if self.live and not any(row["run"] == self.live["run"] for row in items):
            items.insert(0, dict(run=self.live["run"], live=True))
        return items

    def get(self, handler, url):
        parts = url.split("/")[2:]
        if (
            len(parts) not in (1, 2)
            or not RUN.fullmatch(parts[0])
            or (len(parts) == 2 and not FRAME.fullmatch(parts[1]))
        ):
            return handler.reply({}, code=404)
        run = parts[0]
        with self.lock:
            known = any(r.get("run") == run for r in self.history)
            live = self.live if self.live and self.live["run"] == run else None
            if not known and not live:
                return handler.reply({}, code=404)
            snapshot = (
                json.dumps(live, ensure_ascii=False).encode()
                if live and not known and len(parts) == 1
                else None
            )
        if snapshot:
            return handler.reply(snapshot)
        try:
            raw = fetch(
                tuple(self.command("bash", "rua_console/worker/start.sh", "trace", *parts))
            )
            if len(parts) == 2:
                if raw.startswith(b"\x89PNG"):
                    return handler.reply(raw, "image/png")
                if raw.startswith(b"\xff\xd8"):
                    return handler.reply(raw, "image/jpeg")
                return handler.reply({}, code=404)
            json.loads(raw)
            return handler.reply(raw)
        except (subprocess.SubprocessError, OSError, ValueError):
            if live and len(parts) == 1:
                return handler.reply(dict(live, live=False, partial=True))
            return handler.reply(
                dict(error="未能从仿真机读取这条轨迹，请稍后重试。"), code=502
            )
