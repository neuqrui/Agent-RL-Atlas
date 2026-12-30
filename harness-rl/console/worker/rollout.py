"""Read-only planner trace. The model transport and official transcript stay unchanged."""

import base64
import hashlib
import json
import sys
import time
from pathlib import Path


class Stream:
    """Forward the original iterator including abort, close and protocol flags."""

    def __init__(self, source, capture, record):
        self.source = source
        self.it = iter(source)
        self.capture = capture
        self.record = record
        self.last = 0

    def __getattr__(self, name):
        return getattr(self.source, name)

    def __iter__(self):
        return self

    def __next__(self):
        try:
            chunk = next(self.it)
        except StopIteration:
            self.capture.update(self.record)
            raise
        try:
            output = self.record["output"]
            for key in ("content", "reasoning"):
                if chunk.get(key):
                    output[key] = output.get(key, "") + chunk[key]
            if (
                not chunk.get("content")
                and not chunk.get("reasoning")
                and chunk.get("delta")
            ):
                output["content"] = output.get("content", "") + chunk["delta"]
            for call in chunk.get("tool_calls") or []:
                index = call.get("index", 0)
                calls = output.setdefault("tool_calls", [])
                while len(calls) <= index:
                    calls.append(dict(function=dict(name="", arguments="")))
                cur = calls[index]
                for key in ("id", "type"):
                    if call.get(key):
                        cur[key] = call[key]
                for key in ("name", "arguments"):
                    cur["function"][key] += (call.get("function") or {}).get(key) or ""
            if chunk.get("finish_reason"):
                self.record["finish_reason"] = chunk["finish_reason"]
            if chunk.get("usage"):
                self.record["usage"] = chunk["usage"]
            now = time.monotonic()
            if now - self.last > 0.18:
                self.capture.update(self.record)
                self.last = now
        except Exception:
            self.record["incomplete"] = True
        return chunk


class Capture:
    def __init__(self, root, emit):
        self.root = Path(root)
        self.emit = emit
        self.tools = []
        self.records = []
        self.known = {}
        self.turn = 1

    def image(self, part):
        url = part["image_url"]
        if isinstance(url, dict):
            url = url.get("url", "")
        if not url.startswith("data:image/"):
            return {"type": "image_ref", "image_ref": None}
        if url not in self.known:
            mime, data = url.split(",", 1)
            ext = "png" if "png" in mime else "jpg"
            name = "in_" + hashlib.sha256(url.encode()).hexdigest() + "." + ext
            folder = self.root / "images"
            folder.mkdir(exist_ok=True)
            (folder / name).write_bytes(base64.b64decode(data))
            self.known[url] = name
        return {"type": "image_ref", "image_ref": self.known[url]}

    def message(self, item):
        m = dict(item)
        if isinstance(m.get("content"), list):
            m["content"] = [
                self.image(p) if isinstance(p, dict) and p.get("image_url") else p
                for p in m["content"]
            ]
        return m

    def update(self, rec):
        try:
            self.emit(
                "trace_output",
                run=self.root.name,
                index=rec["index"],
                output=rec["output"],
                finish_reason=rec.get("finish_reason"),
            )
        except Exception:
            pass

    def wrap(self, send):
        def post(url, body, timeout, abort):
            code, stream = send(url, body, timeout, abort)
            if code != 200:
                return code, stream
            try:
                if not self.records:
                    self.tools = body.get("tools", [])
                msgs = [self.message(m) for m in body.get("messages", [])]
                record = dict(
                    index=len(self.records),
                    turn=self.turn,
                    messages=msgs,
                    prefix=bool(body.get("previous_response_id")),
                    output={},
                )
                self.records.append(record)
                self.emit(
                    "trace_input",
                    run=self.root.name,
                    record=record,
                    tools=self.tools if len(self.records) == 1 else [],
                )
                return code, Stream(stream, self, record)
            except Exception as e:
                print("trace input unavailable", type(e).__name__, file=sys.stderr)
                return code, stream

        return post

    def finish_turn(self, n):
        self.turn = n + 1
        if self.records:
            self.update(self.records[-1])

    def save(self):
        try:
            (self.root / "console_trace.json").write_text(
                json.dumps(
                    dict(records=self.records, tools=self.tools), ensure_ascii=False
                )
            )
        except Exception as e:
            print("trace unavailable", type(e).__name__, file=sys.stderr)
