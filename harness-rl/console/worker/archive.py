"""Read a single completed trace or one of its observation images."""

import os
import json
import re
import sys
from pathlib import Path

RUN = re.compile(r"live-[0-9]{10,24}")
FRAME = re.compile(r"[a-zA-Z0-9_.-]{1,150}\.(?:png|jpg|jpeg)")


def archived(root):
    def read(name, default):
        p = root / name
        return (
            json.loads(p.read_text()) if p.is_file() and not p.is_symlink() else default
        )

    msgs = read("messages.json", [])
    for msg in msgs:
        for part in msg.get("content") or []:
            if isinstance(part, dict) and "image_ref" in part:
                part["image_ref"] = Path(part["image_ref"]).name
    result = read("result.json", {})
    saved = read("console_trace.json", {})
    if not msgs and not saved:
        raise FileNotFoundError("no trajectory")
    metrics = ((result.get("generation") or {}).get("skydive") or {}).get(
        "per_turn", []
    )
    return dict(
        run=root.name,
        task=result.get("task_language"),
        messages=msgs,
        metrics=metrics,
        records=saved.get("records", []),
        tools=saved.get("tools", []),
        steps=read("tool_turns.json", []),
        status=result.get("status"),
    )


if __name__ == "__main__":
    run = sys.argv[1]
    if not RUN.fullmatch(run):
        sys.exit(1)
    folder = Path(os.getenv("RUA_OUTPUT", "runs/console")).resolve() / run
    if folder.is_symlink() or (folder / "images").is_symlink():
        sys.exit(1)
    if len(sys.argv) == 2:
        print(json.dumps(archived(folder), ensure_ascii=False))
    else:
        name = sys.argv[2]
        if not FRAME.fullmatch(name):
            sys.exit(1)
        file = folder / "images" / name
        if file.is_symlink() or file.stat().st_size > 15_000_000:
            sys.exit(1)
        sys.stdout.buffer.write(file.read_bytes())
