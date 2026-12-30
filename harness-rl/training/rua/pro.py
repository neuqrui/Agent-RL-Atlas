"""Use one validation seed and 35 training seeds per LIBERO-PRO variant."""

from pathlib import Path
import argparse
import tempfile


def _load_protocol_cells(path: Path) -> list[tuple[str, int, int]]:
    """Read a PyRUA-Lean TSV protocol file of (suite, task, seed)."""
    cells: list[tuple[str, int, int]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 3:
            raise ValueError(f"Expected 3 columns (suite task seed) in {path}: {raw!r}")
        cells.append((parts[0], int(parts[1]), int(parts[2])))
    return cells


def prepare(output: Path, *, protocol: Path) -> None:
    """Build RL records from a generated split."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    cells = _load_protocol_cells(protocol)
    if len(cells) != len(set(cells)):
        raise ValueError("Repeated task and seed in split")
    records = []
    by_suite: dict[str, int] = {}
    for suite, task, seed in cells:
        by_suite[suite] = by_suite.get(suite, 0) + 1
        task_id = f"{suite}:t{task}:s{seed}"
        records.append(
            {
                "data_source": "pyrua_libero_rl",
                "prompt": [
                    {
                        "role": "user",
                        "content": (
                            f"Execute LIBERO manipulation task {suite} task={task} seed={seed} "
                            "using the PyRUA-Coder harness."
                        ),
                    }
                ],
                "reward_model": {"style": "rule", "ground_truth": task_id},
                "extra_info": {
                    "index": len(records),
                    "suite": suite,
                    "task": int(task),
                    "seed": int(seed),
                    "tools_kwargs": {
                        "suite": suite,
                        "task": int(task),
                        "seed": int(seed),
                    },
                },
            }
        )

    if not records:
        raise ValueError("No LIBERO tasks selected for dataset generation.")

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        temporary = Path(directory) / "dataset.parquet"
        pq.write_table(pa.Table.from_pylist(records), temporary)
        temporary.replace(output)
    summary = ", ".join(f"{k}={v}" for k, v in sorted(by_suite.items()))
    print(f"Wrote {len(records)} LIBERO tasks to {output} ({summary})", flush=True)


def variants(protocol):
    cells = _load_protocol_cells(protocol)
    pairs = sorted({(s, t) for s, t, _ in cells})
    if (
        len(pairs) != 160
        or len(cells) != 800
        or set(cells) != {(s, t, k) for s, t in pairs for k in range(5)}
    ):
        raise ValueError("Expected the LIBERO-PRO 160 × 5 evaluation protocol")
    return pairs


def build(protocol, out):
    pairs = variants(protocol)
    out.mkdir(exist_ok=True, parents=True)
    for name, seeds in [("train", range(5, 40)), ("val", [0]), ("test", range(1, 5))]:
        file = out / (name + ".tsv")
        file.write_text("".join(f"{s}\t{t}\t{k}\n" for s, t in pairs for k in seeds))
        if name != "test":
            prepare(out / (name + ".parquet"), protocol=file)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("protocol", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    build(args.protocol, args.out)
