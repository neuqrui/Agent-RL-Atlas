#!/usr/bin/env python3
"""Convert collected PyRUA-Coder LIBERO trajectories into UniAgent / veRL multimodal SFT parquet.

Compatible with `verl.utils.dataset.multiturn_sft_dataset.MultiTurnSFTDataset` (used by
`verl.trainer.sft_trainer`):
  - `messages`: list of {"role": "user"|"assistant", "content": str} with `<image>` placeholders
  - `images`: list of {"image": "file:///abs/path.png"} (or {"bytes": ...} with --embed-bytes)
  - `tools`: OpenAI tool schemas (`python`, `finish`) matching the PyRUA-Coder harness
  - `enable_thinking`: False (Residual Contextual Reasoning)
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
import tempfile
from typing import Any


FALLBACK_PYRUA_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "python",
            "description": (
                "Execute Python code in a persistent sandbox with the `robo` robot API "
                "and `display(img)` helper."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "Python code cell to execute.",
                    }
                },
                "required": ["code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "finish",
            "description": "End the episode and report whether the task succeeded.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {"type": "string", "enum": ["success", "failure"]},
                    "summary": {"type": "string"},
                },
                "required": ["status", "summary"],
            },
        },
    },
]


def _extract_tools_from_episode(ep_dir: Path) -> list[dict[str, Any]] | None:
    """Read the exact OpenAI `tools` list sent in the episode's first API request."""
    events_path = ep_dir / "openai_events.jsonl"
    if not events_path.is_file():
        return None
    for line in events_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        for key in ("tools", "request", "body"):
            val = ev.get(key)
            if key == "tools" and isinstance(val, list) and val:
                return val
            if (
                isinstance(val, dict)
                and isinstance(val.get("tools"), list)
                and val["tools"]
            ):
                return val["tools"]
    return None


def _load_harness_tools(pyrua_root: Path | None) -> list[dict[str, Any]]:
    """Build exact PyRUA-Coder OpenAI tools schema directly from PyRUA-Lean source."""
    if pyrua_root is not None:
        import sys

        src = str((pyrua_root / "src").resolve())
        if src not in sys.path:
            sys.path.insert(0, src)
        try:
            from pyrualean.arms import ArmToolkit
            from pyrualean.openai_runtime import openai_tools

            class _DummyRobo:
                pass

            tk = ArmToolkit(_DummyRobo(), workspace=Path("/tmp"), episode_end="finish")
            return openai_tools(tk.get_tools_spec())
        except Exception as exc:
            print(
                f"[prepare_robot_sft] Warning: failed to import PyRUA tools ({exc}); using fallback",
                flush=True,
            )
    return FALLBACK_PYRUA_TOOLS


def _resolve_image_path(raw_ref: str, ep_dir: Path) -> Path:
    p = Path(raw_ref)
    if p.is_file():
        return p.resolve()
    candidate = ep_dir / "images" / p.name
    if candidate.is_file():
        return candidate.resolve()
    raise FileNotFoundError(f"Image not found for {raw_ref!r} under {ep_dir}")


def _convert_episode(
    ep_dir: Path,
    *,
    default_tools: list[dict[str, Any]],
    include_solved_within_budget: bool,
    max_turns: int | None,
    max_images: int | None,
    embed_bytes: bool,
) -> tuple[dict[str, Any] | None, str]:
    result_path = ep_dir / "result.json"
    messages_path = ep_dir / "messages.json"
    if not result_path.is_file() or not messages_path.is_file():
        return None, "missing_files"

    res = json.loads(result_path.read_text(encoding="utf-8"))
    env_success = bool(res.get("environment_success", False))
    solved_wb = bool((res.get("ending") or {}).get("solved_within_budget", False))
    if not env_success and not (include_solved_within_budget and solved_wb):
        return None, "unsuccessful"

    turns = int(res.get("tool_turns") or 0)
    if max_turns is not None and turns > max_turns:
        return None, "exceeds_max_turns"

    raw_msgs = json.loads(messages_path.read_text(encoding="utf-8"))
    if not isinstance(raw_msgs, list) or len(raw_msgs) < 2:
        return None, "too_short"

    # Drop trailing tool_response after the final assistant `finish` turn so the
    # conversation ends on an assistant turn (standard SFT convention).
    while raw_msgs and raw_msgs[-1].get("role") != "assistant":
        raw_msgs = raw_msgs[:-1]
    if len(raw_msgs) < 2 or not any(m.get("role") == "assistant" for m in raw_msgs):
        return None, "no_assistant_turn"

    converted_msgs: list[dict[str, str]] = []
    images: list[dict[str, Any]] = []

    for msg in raw_msgs:
        role = msg.get("role")
        if role not in ("user", "assistant"):
            return None, f"unsupported_role:{role}"
        content = msg.get("content", "")
        if isinstance(content, str):
            text = content
        elif isinstance(content, list):
            chunks: list[str] = []
            for part in content:
                if not isinstance(part, dict):
                    continue
                ptype = part.get("type")
                if ptype == "text":
                    chunks.append(part.get("text", ""))
                elif ptype == "image_ref":
                    img_path = _resolve_image_path(part["image_ref"], ep_dir)
                    if embed_bytes:
                        images.append({"bytes": img_path.read_bytes()})
                    else:
                        images.append({"image": f"file://{img_path}"})
                    chunks.append("<image>")
                else:
                    return None, f"unsupported_part:{ptype}"
            text = "".join(chunks)
        else:
            return None, "invalid_content"

        converted_msgs.append({"role": role, "content": text})

    if max_images is not None and len(images) > max_images:
        return None, "exceeds_max_images"

    placeholder_count = sum(m["content"].count("<image>") for m in converted_msgs)
    if placeholder_count != len(images):
        return None, "image_placeholder_mismatch"

    tools = _extract_tools_from_episode(ep_dir) or default_tools
    suite = str(res.get("suite") or "unknown")
    task = int(res.get("task") if res.get("task") is not None else -1)
    seed = int(res.get("seed") if res.get("seed") is not None else -1)

    record = {
        "episode_id": f"{suite}:t{task}:s{seed}",
        "suite": suite,
        "task": task,
        "seed": seed,
        "tool_turns": turns,
        "env_steps": int(res.get("env_steps") or 0),
        "num_images": len(images),
        "enable_thinking": False,
        "tools": tools,
        "messages": converted_msgs,
        "images": images,
    }
    return record, "ok"


def _discover_episode_dirs(roots: list[Path]) -> list[Path]:
    found: set[Path] = set()
    for root in roots:
        if not root.exists():
            continue
        if (root / "result.json").is_file() and (root / "messages.json").is_file():
            found.add(root.resolve())
        for res_file in root.rglob("result.json"):
            ep_dir = res_file.parent.resolve()
            if (ep_dir / "messages.json").is_file():
                found.add(ep_dir)
    return sorted(found)


def _write_parquet(records: list[dict[str, Any]], output: Path) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp_dir:
        tmp_path = Path(tmp_dir) / "data.parquet"
        pq.write_table(pa.Table.from_pylist(records), tmp_path)
        tmp_path.replace(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input-dirs",
        nargs="+",
        type=Path,
        required=True,
        help="One or more directories containing PyRUA-Coder episode subdirectories.",
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="Output train.parquet path."
    )
    parser.add_argument(
        "--val-output", type=Path, default=None, help="Optional val.parquet path."
    )
    parser.add_argument(
        "--val-ratio", type=float, default=0.0, help="Fraction held out for val (0-1)."
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--pyrua-root",
        type=Path,
        default=Path(__file__).resolve().parents[2] / ".deps/coder",
        help="PyRUA-Lean root used to extract exact OpenAI tools schema.",
    )
    parser.add_argument("--include-solved-within-budget", action="store_true")
    parser.add_argument("--max-turns", type=int, default=None)
    parser.add_argument("--max-images", type=int, default=None)
    parser.add_argument(
        "--embed-bytes",
        action="store_true",
        help="Embed raw PNG bytes into parquet instead of file:// URI references.",
    )
    args = parser.parse_args()

    default_tools = _load_harness_tools(args.pyrua_root)
    ep_dirs = _discover_episode_dirs(args.input_dirs)
    if not ep_dirs:
        raise SystemExit(
            f"No episode directories with result.json + messages.json found under {args.input_dirs}"
        )

    records: list[dict[str, Any]] = []
    reasons: dict[str, int] = defaultdict(int)
    by_suite: dict[str, int] = defaultdict(int)
    seen_ids: set[str] = set()

    for ep_dir in ep_dirs:
        rec, reason = _convert_episode(
            ep_dir,
            default_tools=default_tools,
            include_solved_within_budget=args.include_solved_within_budget,
            max_turns=args.max_turns,
            max_images=args.max_images,
            embed_bytes=args.embed_bytes,
        )
        reasons[reason] += 1
        if rec is None:
            continue
        if rec["episode_id"] in seen_ids:
            reasons["duplicate_episode_id"] += 1
            continue
        seen_ids.add(rec["episode_id"])
        records.append(rec)
        by_suite[rec["suite"]] += 1

    if not records:
        raise SystemExit(f"0 episodes passed filtering. Breakdown: {dict(reasons)}")

    rng = random.Random(args.seed)
    rng.shuffle(records)

    if args.val_output is not None and args.val_ratio > 0.0 and len(records) >= 2:
        n_val = max(1, int(round(len(records) * args.val_ratio)))
        val_records = records[:n_val]
        train_records = records[n_val:]
        _write_parquet(train_records, args.output)
        _write_parquet(val_records, args.val_output)
        print(
            f"[prepare_robot_sft] Wrote {len(train_records)} train -> {args.output}, "
            f"{len(val_records)} val -> {args.val_output}",
            flush=True,
        )
    else:
        _write_parquet(records, args.output)
        print(
            f"[prepare_robot_sft] Wrote {len(records)} episodes -> {args.output}",
            flush=True,
        )

    print(f"[prepare_robot_sft] Suites: {dict(sorted(by_suite.items()))}", flush=True)
    print(
        f"[prepare_robot_sft] Filter summary: {dict(sorted(reasons.items()))}",
        flush=True,
    )


if __name__ == "__main__":
    main()
