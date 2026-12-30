"""Collect standard LIBERO demonstrations with a user-supplied teacher endpoint."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

STANDARD_LIBERO_SUITES = ("libero_spatial", "libero_object", "libero_goal", "libero_10")


def cells():
    for suite in STANDARD_LIBERO_SUITES:
        for task in range(10):
            for seed in range(30):
                yield suite, task, seed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", required=True)
    p.add_argument("--base-url", required=True)
    p.add_argument("--out", type=Path, default=Path("data/rua/teacher"))
    p.add_argument("--limit", type=int, default=1200)
    a = p.parse_args()
    if not 1 <= a.limit <= 1200:
        p.error("Use 1–1200 attempts")
    for i, (suite, task, seed) in enumerate(cells()):
        if i >= a.limit:
            break
        folder = a.out / f"{suite}_t{task}_s{seed}"
        result = folder / "result.json"
        if (
            result.is_file()
            and json.loads(result.read_text()).get("status") == "completed"
        ):
            continue
        folder.mkdir(exist_ok=True, parents=True)
        print(i + 1, folder, flush=True)
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pyrualean.play",
                "--robot",
                "libero_xpl",
                "--suite",
                suite,
                "--task",
                str(task),
                "--seed",
                str(seed),
                "--render",
                "cpu",
                "--out",
                str(folder),
                "--sam3-endpoint",
                os.getenv("SAM3_ENDPOINT", "127.0.0.1:8455"),
                "--base-url",
                a.base_url,
                "--model",
                a.model,
            ],
            check=True,
        )
        if not result.is_file():
            raise RuntimeError(f"No result for {folder}")


if __name__ == "__main__":
    main()
