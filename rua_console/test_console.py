import json
import unittest
from unittest.mock import patch

from rua_console import server


class TestConsole(unittest.TestCase):
    def test_scene_catalog(self):
        seen = set()
        for scene in server.SCENES:
            self.assertTrue(
                (server.STATIC / "scenes" / (scene["tag"] + ".jpg")).is_file()
            )
            self.assertNotIn(scene["tag"], seen)
            seen.add(scene["tag"])
        self.assertEqual(len(seen), 8)

    def test_steering(self):
        room = server.Room()
        room.state = dict(phase="ready", chat=[], timing={})
        with patch.object(room, "send") as send:
            room.act(dict(generation=0, cmd="run", text="task one"))
            room.act(dict(generation=0, cmd="redirect", text="task two"))
            self.assertEqual(
                [x.args[0] for x in send.call_args_list], ["run", "redirect"]
            )
            room.receive(dict(kind="done", score=None, summary="Finished"))
            self.assertEqual(room.state["phase"], "ready")
            room.act(dict(generation=0, cmd="run", text="more"))
            self.assertEqual(room.state["phase"], "running")
            with self.assertRaises(ValueError):
                room.act(dict(generation=42, cmd="stop"))

    def test_live_history(self):
        room = server.Room()
        room.state = dict(phase="ready", scene=0, model="policy", chat=[], timing={})
        run = "live-1234567890123"
        with patch.object(room, "send"):
            room.act(dict(cmd="run", text="pick up", generation=0))
            room.receive(
                dict(
                    kind="trace_input",
                    run=run,
                    record={"index": 0, "turn": 1, "messages": []},
                    tools=[],
                )
            )
            room.receive(
                dict(
                    kind="trace_output",
                    run=run,
                    index=0,
                    output={"content": "move"},
                    finish_reason="stop",
                )
            )
            self.assertEqual(
                room.traces.live["records"][0]["output"]["content"], "move"
            )
            self.assertTrue(room.traces.list()[0]["live"])
            room.receive(
                dict(kind="done", run=run, score=True, number=1, total_steps=10)
            )
            self.assertEqual(len(room.traces.list()), 1)
            self.assertEqual(room.history[0]["result"], "success")
            self.assertEqual(json.loads(room.snapshot())["trace_run"], run)

    def test_pause_clock(self):
        timer = server.RunTimer()
        timer.begin(1)
        timer.dispatch(1.2)
        timer.receive(
            dict(
                kind="done",
                stamp=97,
                seconds=5,
                timing={"hold": 1, "remote": 6, "policy": 5},
            ),
            7.5,
            0,
        )
        row = timer.freeze(7.5)
        self.assertEqual(row["active_s"], 4)
        self.assertAlmostEqual(row["edge_ms"], 300)
        self.assertAlmostEqual(row["wait_s"], 0.2)
