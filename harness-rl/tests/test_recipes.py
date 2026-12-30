import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np

from training.rua.collect import cells
from training.rua.runner import _compute_reward
from training.rua.sc_heads import append_turn
from training.rua.pro import variants, build
from training.rua.sft import _convert_episode
from training.office.runner import task_path

ROOT = Path(__file__).resolve().parents[1]


class TestRelease(unittest.TestCase):
    def test_plans(self):
        for domain in ("rua", "office"):
            args = subprocess.check_output(
                ["bash", "run.sh", domain, "plan"], cwd=ROOT, text=True
            ).splitlines()
            self.assertEqual(len(args), len({s.split("=", 1)[0] for s in args}))
            s = "\n".join(args)
            self.assertIn("algorithm.adv_estimator=grpo", s)
            self.assertIn("training." + domain + ".runner.", s)
            self.assertEqual("score_centering=True" in s, domain == "rua")
            self.assertEqual("task_root=" in s, domain == "office")

    def test_splits(self):
        self.assertEqual(len(set(cells())), 1200)
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "pro.tsv"
            content = "".join(f"suite {n} {k}\n" for n in range(160) for k in range(5))
            p.write_text(content)
            self.assertEqual(len(variants(p)), 160)
            with patch("training.rua.pro.prepare") as write:
                build(p, Path(t))
                self.assertEqual(write.call_count, 2)
            groups = [
                set((Path(t) / (name + ".tsv")).read_text().splitlines())
                for name in ("train", "val", "test")
            ]
            self.assertEqual(list(map(len, groups)), [5600, 160, 640])
            self.assertEqual(len(set.union(*groups)), 6400)
            p.write_text(content.replace("suite 0 0", "suite 0 1"))
            with self.assertRaises(ValueError):
                variants(p)

    def test_office_path(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "office" / "sample"
            (p / "tests").mkdir(parents=True)
            for file in ("tests/assertions.json", "instruction.md", "task.toml"):
                (p / file).touch()
            self.assertEqual(task_path(Path(t), "sample"), p.resolve())
            with self.assertRaises(ValueError):
                task_path(Path(t), "../sample")

    def test_reward(self):
        for final in (False, True):
            self.assertEqual(
                _compute_reward(
                    environment_success=final,
                    solved_within_budget=True,
                    reward_mode="strict",
                ),
                float(final),
            )

    def test_mask(self):
        b = SimpleNamespace(
            response_ids=[91, 92, 3], response_mask=[0, 0, 1], sc_chunks=[]
        )
        o = SimpleNamespace(
            token_ids=[3],
            log_probs=[np.log(0.6)],
            extra_fields=dict(
                response_topk_ids=[[3, 4]], response_topk_log_probs=np.log([[0.6, 0.3]])
            ),
        )
        append_turn(b, o, 2)
        self.assertEqual(b.sc_chunks[0][0], 2)
        b.response_mask[-1] = 0
        with self.assertRaises(ValueError):
            append_turn(b, o, 2)

    def test_demonstrations(self):
        with tempfile.TemporaryDirectory() as tmp:
            ep = Path(tmp)
            (ep / "images").mkdir()
            (ep / "images" / "frame.png").write_bytes(b"sample")
            msgs = [
                dict(
                    role="user", content=[dict(type="image_ref", image_ref="frame.png")]
                ),
                dict(role="assistant", content="finish()"),
                dict(role="tool", content="ok"),
            ]
            (ep / "messages.json").write_text(json.dumps(msgs))
            for success in (False, True):
                (ep / "result.json").write_text(
                    json.dumps(dict(environment_success=success))
                )
                row, status = _convert_episode(
                    ep,
                    default_tools=[],
                    include_solved_within_budget=False,
                    max_turns=None,
                    max_images=None,
                    embed_bytes=True,
                )
                if success:
                    self.assertEqual(row["messages"][-1]["role"], "assistant")
                    self.assertEqual(row["messages"][0]["content"], "<image>")
                    self.assertEqual(row["images"], [{"bytes": b"sample"}])
                else:
                    self.assertEqual(status, "unsuccessful")
                    self.assertIsNone(row)
