"""One isolated interactive LIBERO scene on the compute host."""

import base64
import io
import json
import os
import random
import sys
import threading
import time
from pathlib import Path

import numpy as np
from PIL import Image
from pyrualean.hosts import libero_dojo as host
from pyrualean.hosts.libero_scene import CAMERAS
from pyrualean.play import play_episode
from pyrualean.skydive import duplex_runtime
from rollout import Capture
from pyrualean.skydive.config import DuplexConfig
from pyrualean.skydive.reflex import SteeringChannel
from pyrualean.skydive.voice import VoiceDuplexStream

import settle
from locator import DepthLocator

capture = None

root = Path(os.environ.get("RUA_OUTPUT", "runs/console")).resolve()
URL = os.getenv("RUA_URL", "http://127.0.0.1:8000/v1").rstrip("/")
MODEL = os.getenv("RUA_MODEL", "rua")
SAM = os.getenv("SAM3_ENDPOINT", "127.0.0.1:8455")
LOCATOR = os.getenv("RUA_LOCATOR", "depth")
if LOCATOR not in {"sam3", "depth"}:
    raise ValueError("Choose RUA_LOCATOR=depth or sam3")
mutex = threading.Lock()


clock = time.perf_counter
received = policy_start = policy_end = paused_at = None
paused = preview = write_wait = 0.0
frame_count = 0


def timing(t):
    end = policy_end if policy_end is not None else t
    length = max(0, end - policy_start) if policy_start is not None else None
    hold = paused
    if paused_at is not None and policy_start is not None:
        hold += max(0, end - max(paused_at, policy_start))
    return dict(
        remote=None if received is None else t - received,
        policy=length,
        hold=hold,
        preview=preview,
        write=write_wait,
        frames=frame_count,
        policy_running=policy_start is not None and policy_end is None,
        paused=paused_at is not None,
    )


def emit(kind, **fields):
    global write_wait
    with mutex:
        at = clock()
        event = dict(kind=kind, stamp=at, timing=timing(at), **fields)
        packet = "RUA " + json.dumps(event, default=str)
        start = clock()
        print(packet, file=sys.__stdout__, flush=True)
        if kind == "frame" and policy_start is not None and policy_end is None:
            write_wait += clock() - start


def ping(item, at):
    if item["cmd"] != "ping":
        return False
    emit("pong", echo=item["sent"], rx=at)
    return True


def pause_timer(flag, at):
    global paused_at, paused
    if flag and paused_at is None:
        paused_at = at
    if not flag and paused_at is not None:
        if policy_start is not None:
            paused += max(0, min(at, policy_end or at) - max(policy_start, paused_at))
        paused_at = None


def instrument_policy():
    from pyrualean._backend import Ledger

    original = duplex_runtime.run_skydive_duplex_agent
    parser = duplex_runtime.OpenAIToolCallStreamParser
    build = parser.build_committed_tool_calls
    open_call = Ledger.open

    def visible_reply(self, *a, **kw):
        calls = build(self, *a, **kw)
        text = (self.content_text or "").strip()
        if text:
            emit("reply", text=text)
        return calls

    def call(self, tool, kwargs, *, stateful):
        record = open_call(self, tool, kwargs, stateful=stateful)
        target = str(kwargs.get("text_prompt") or kwargs.get("camera") or "")[:70]
        emit("tool", tool=tool, index=record.index, target=target)
        return record

    parser.build_committed_tool_calls = visible_reply
    Ledger.open = call

    def measured(*args, **kwargs):
        global policy_start, policy_end, capture
        kwargs["api_key"] = None
        policy_start = clock()
        emit("policy_start")
        try:
            capture = Capture(kwargs["out_dir"], emit)
            cfg = kwargs.get("duplex_config")
            base = kwargs.get(
                "stream_transport"
            ) or duplex_runtime.httpx_stream_transport(
                kwargs.get("api_key"),
                pool_connections=getattr(cfg, "http_pool_connections", 4),
                enable_http2=getattr(cfg, "enable_http2", False),
            )
            transport = capture.wrap(base)
            kwargs["stream_transport"] = transport
            return original(*args, **kwargs)
        finally:
            policy_end = clock()
            emit("policy_end")
            if capture:
                capture.save()
                capture = None

    duplex_runtime.run_skydive_duplex_agent = measured


preview_width = 1280


def jpeg(rgb):
    buf = io.BytesIO()
    Image.fromarray(np.ascontiguousarray(rgb)).save(
        buf, "JPEG", quality=92, subsampling=0
    )
    return base64.b64encode(buf.getvalue()).decode()


def camera(scene, cam):
    # Keep the model's camera matrix and depth grid unchanged. This draw is display-only.
    context = getattr(scene.sim, "_render_context_offscreen", None)
    if context is not None:
        context.gl_ctx.make_current()
    width = preview_width if cam == "cam_head" else min(960, preview_width)
    return jpeg(
        scene.sim.render(width=width, height=width * 3 // 4, camera_name=CAMERAS[cam])[
            ::-1
        ]
    )


def observe(scene, both=True):
    global preview, frame_count
    started = clock()
    p = scene.tcp_pose()[:3, 3]
    frames = {"head": camera(scene, "cam_head")}
    if both:
        frames["wrist"] = camera(scene, "cam_right_wrist")
    if policy_start is not None and policy_end is None:
        preview += clock() - started
        frame_count += 1
    emit(
        "frame",
        **frames,
        width=preview_width,
        step=scene.steps,
        opening=round(float(scene.opening()), 4),
        xyz=[round(float(q), 4) for q in p],
    )


def report(data):
    if data["type"] == "turn_metrics":
        if capture:
            capture.finish_turn(data["turn"])
            emit("trace_metric", run=capture.root.name, metric=data)
        emit(
            "turn",
            num=data["turn"],
            count=data["statements_executed"],
            elapsed=data["total_turn_s"],
            reason=data.get("preempted_reason"),
        )
    elif data["type"] == "between_turn_interrupt":
        emit("note", message="已收到更新，正在重新规划")


def begin_timer(at):
    global \
        received, \
        policy_start, \
        policy_end, \
        paused_at, \
        paused, \
        preview, \
        write_wait, \
        frame_count
    policy_start = policy_end = paused_at = None
    paused = preview = write_wait = 0.0
    frame_count = 0
    received = at


class Order:
    def __init__(self, item):
        self.text = item["text"]
        self.channel = SteeringChannel()
        self.voice = VoiceDuplexStream(self.channel)
        self.stop = threading.Event()
        self.toolkit = None
        self.redirected = False

    def control(self, item, at):
        cmd = item["cmd"]
        ack = dict(echo=item.get("sent"), rx=at, action=cmd)
        if cmd == "stop":
            self.stop.set()
            if self.toolkit is not None:
                self.toolkit.cancel_active_and_wait()
            self.channel.clear_safety_stop()
            pause_timer(False, clock())
            emit("note", message="已停止动作，正在保留现场", **ack)
        elif not self.stop.is_set():
            if cmd == "pause":
                self.voice.submit_text(
                    "Pause the robot. Hold position until resumed.", safety_stop=True
                )
                pause_timer(True, clock())
                emit("paused", **ack)
            elif cmd in ("resume", "redirect"):
                if cmd == "redirect":
                    self.redirected = True
                    self.voice.submit_text(item["text"])
                self.channel.clear_safety_stop()
                pause_timer(False, clock())
                emit("running", **ack)


def main():
    from queue import Queue

    from pyrualean.hosts.libero_dojo_tools import LiberoToolkit
    from pyrualean.hosts.libero_scene import LiberoScene

    global received, preview_width
    if len(sys.argv) > 4 and sys.argv[4] in ("640", "960", "1280"):
        preview_width = int(sys.argv[4])
    suite, task, seed = sys.argv[1:4]
    random.seed(int(seed))
    np.random.seed(int(seed))
    cell = host.Cell(suite, int(task), int(seed), render="cpu")
    scene = LiberoScene(
        cell.suite,
        cell.task,
        cell.seed,
        max_env_steps=cell.max_episode_steps,
        render=cell.render,
        tip_keep_m=host.TIP_KEEP_M,
        joint_keep_m=host.JOINT_KEEP_M,
        end_on_success=False,
    )
    client = None
    original = scene.task_language
    base_act = scene.act
    base_over = scene.over
    grip = 0.0
    total = 0
    current = None
    guard = threading.Lock()
    pending = Queue()
    scene_id = str(time.time_ns())

    def receive():
        for line in sys.stdin:
            at = clock()
            item = json.loads(line)
            with guard:
                if ping(item, at):
                    continue
                if item["cmd"] in ("run", "quality") and current is None:
                    pending.put((item, at))
                elif current is not None:
                    current.control(item, at)
                elif item["cmd"] == "stop":
                    os._exit(0)
        os._exit(0)

    def boot(cell, out_dir, **kw):
        # Rebuild the task card, observations and local tool state, never the MuJoCo world.
        nonlocal client
        if LOCATOR == "sam3":
            if client is None:
                client = host.sam3_client(SAM, cell.cuda_device)
            detector = client
        else:
            detector = DepthLocator(URL, MODEL)
        tk = LiberoToolkit(scene, detector, out_dir)
        if LOCATOR == "depth":
            detector.session = tk.session
        order = current

        def report_tail(n):
            record["settle_steps"] += n
            emit("note", message=f"松爪后继续模拟 {n} 步，已更新相机")

        settle.install(
            tk,
            lambda: (
                current is not order or order.stop.is_set() or paused_at is not None
            ),
            lambda both: observe(scene, both),
            report_tail,
        )
        tk.session.grip_command = grip
        tk.close = tk.cancel_active_and_wait
        current.toolkit = tk
        if current.stop.is_set():
            tk.cancel_active_and_wait()
        return tk, []

    def bind_order(order):
        # Late steps from a cancelled planner must never move the next order.
        def step(*args, **kwargs):
            if order.stop.is_set() or order is not current:
                return False
            ok = base_act(*args, **kwargs)
            if ok and (scene.steps == 1 or scene.steps % 4 == 0):
                observe(scene, scene.steps % 8 == 0)
            return ok

        scene.act = step
        scene.over = lambda: order.stop.is_set() or base_over()

    host.boot = boot
    instrument_policy()
    observe(scene)
    emit(
        "ready",
        task=original,
        model=os.getenv("RUA_LABEL") or MODEL,
        locator=LOCATOR,
        limit=scene.limit,
        world=scene_id,
        count=0,
        total_steps=total,
    )
    threading.Thread(target=receive, daemon=True).start()
    number = 0
    while True:
        item, at = pending.get()
        if item["cmd"] == "quality":
            if item.get("width") in (640, 960, 1280):
                preview_width = item["width"]
                observe(scene)
            continue
        with guard:
            begin_timer(at)
            current = Order(item)
            number += 1
            emit("running", planner=MODEL, echo=item["sent"], rx=at, action="run")
        # Keep arm pose, gripper pressure, object positions, contacts and controller state.
        scene.steps = 0
        scene.concluded = scene.solved = False
        scene.first_solved_step = None
        scene.actions = []
        scene.task_language = current.text
        bind_order(current)
        cfg = DuplexConfig.from_env(
            enable_streaming_exec=True,
            enable_speculative_prefetch=False,
            enable_cross_turn_lookahead=False,
            enable_assistant_prefill=False,
            enable_visual_hand_safety=False,
            enable_bilingual_steering=True,
        )
        path = root / ("live-" + str(time.time_ns()))
        path.mkdir(parents=True)
        record = dict(
            world=scene_id,
            number=number,
            previous_steps=total,
            web_settle=True,
            settle_steps=0,
            planner=MODEL,
            api_protocol="openai_tools",
            locator=LOCATOR,
            enable_visual_hand_safety=cfg.enable_visual_hand_safety,
            initial_grip=grip,
            initial_xyz=scene.tcp_pose()[:3, 3].tolist(),
            initial_opening=float(scene.opening()),
        )
        observe(scene)
        res = play_episode(
            cell,
            path,
            model=MODEL,
            base_url=URL,
            api_key_env="RUA_UNUSED_AUTH",
            robot="libero_xpl",
            budget_s=210,
            max_attempts=1,
            duplex=True,
            duplex_config=cfg,
            steering_channel=current.channel,
            voice_stream=current.voice,
            episode_end="finish",
            boot_options=dict(sam3_endpoint=SAM),
            openai_options=dict(
                api_protocol="openai_tools",
                temperature=0,
                max_tokens=1400,
                max_replies=24,
                request_timeout_s=45,
                retries=0,
                on_event=report,
            ),
        )
        if current.toolkit is not None:
            grip = current.toolkit.session.grip_command
        observe(scene)
        total += scene.steps
        record.update(
            final_xyz=scene.tcp_pose()[:3, 3].tolist(),
            final_opening=float(scene.opening()),
            final_grip=grip,
            total_steps=total,
        )
        (path / "world.json").write_text(json.dumps(record, indent=2))
        tools = []
        if (path / "calls.jsonl").exists():
            for line in (path / "calls.jsonl").read_text().splitlines():
                call = json.loads(line)
                tools.append(
                    {
                        "name": call["tool"],
                        "ok": call["ok"],
                        "steps": call.get("env_steps"),
                        "target": str(
                            (call.get("kwargs") or {}).get("text_prompt", "")
                        )[:80],
                    }
                )
        with guard:
            current.voice.close()
            common = dict(
                seconds=res.get("policy_wall_s"),
                run=path.name,
                tools=tools,
                world=scene_id,
                number=number,
                total_steps=total,
            )
            if current.stop.is_set():
                emit("aborted", **common)
            elif res.get("error") or res.get("status") == "planner_error":
                emit(
                    "error",
                    **common,
                    recoverable=True,
                    message=str(
                        res.get("error") or res.get("reason") or "模型调用失败"
                    )[-260:],
                )
            else:
                score = (
                    None
                    if current.redirected or current.text != original
                    else res.get("environment_success")
                )
                emit(
                    "done",
                    **common,
                    score=score,
                    summary=(res.get("finish") or {}).get("summary", ""),
                    reason=res.get("reason"),
                )
            current = None
            received = None


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        emit("error", message=str(exc)[-240:])
        raise
