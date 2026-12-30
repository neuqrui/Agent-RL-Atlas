"""Measure elapsed durations locally and remotely. Never subtract unaligned absolute timestamps."""

import csv
import io
import sys
import time
from collections import deque
from statistics import median


def continuous_clock():
    # On macOS mach_absolute_time (Python monotonic) stops in system sleep.
    if sys.platform == "darwin":
        import ctypes

        lib = ctypes.CDLL(None)
        read = lib.mach_continuous_time
        read.restype = ctypes.c_uint64
        scale = (ctypes.c_uint32 * 2)()
        if lib.mach_timebase_info(ctypes.byref(scale)) != 0:
            raise RuntimeError("mach_timebase_info")
        ratio = scale[0] / scale[1] / 1e9
        return lambda: read() * ratio
    if hasattr(time, "CLOCK_BOOTTIME"):
        return lambda: time.clock_gettime(time.CLOCK_BOOTTIME)
    return time.monotonic


now = continuous_clock()


def sleep_counter():
    return now() - time.monotonic()


COLUMNS = (
    "date",
    "run",
    "planner",
    "world",
    "order",
    "scene",
    "result",
    "steps",
    "total_s",
    "wait_s",
    "sleep_s",
    "timing_note",
    "remote_s",
    "policy_s",
    "pause_s",
    "active_s",
    "setup_finish_s",
    "edge_ms",
    "ssh_p50_ms",
    "ssh_p95_ms",
    "frame_p50_ms",
    "frame_p95_ms",
    "preview_s",
    "frame_write_s",
    "frames",
    "wire_mib",
    "first_step_s",
    "rtt_samples",
    "frame_samples",
    "last_cmd_ms",
)


def percentile(values, frac):
    if not values:
        return None
    values = sorted(values)
    return values[round((len(values) - 1) * frac)]


def export(rows):
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
    w.writeheader()
    for row in rows:
        w.writerow(
            {k: round(x, 6) if isinstance(x, float) else x for k, x in row.items()}
        )
    return f.getvalue().encode("utf-8-sig")


class RunTimer:
    def __init__(self):
        self.sync = deque(maxlen=60)
        self.rtts = []
        self.frames = []
        self.bytes = 0
        self.start = self.sent = self.end = self.last = None
        self.last_cmd = self.first_step = self.action = None
        self.sleep_start = None
        self.data = {}
        self.final = None

    def begin(self, t):
        samples = self.sync
        self.__init__()
        self.sync = samples
        self.start = t
        self.sleep_start = sleep_counter()

    def dispatch(self, t):
        self.sent = t
        self.sync = deque([s for s in self.sync if t - s[0] < 30], maxlen=60)

    def receive(self, d, t, nbytes):
        # t and echo are local monotonic seconds, rx and stamp are remote monotonic seconds.
        if self.final is not None or "stamp" not in d:
            return
        kind = d["kind"]
        stamp = d["stamp"]
        if d.get("echo") is not None:
            send = d["echo"]
            rx = d["rx"]
            rtt = (t - send) - (stamp - rx)
            if rtt >= 0:
                offset = ((send - rx) + (t - stamp)) / 2
                self.sync.append((t, rtt, offset))
                if kind == "pong" and self.sent is not None:
                    self.rtts.append(1000 * rtt)
                if kind != "pong":
                    self.last_cmd = (t - send) * 1000
                    self.action = d.get("action")
        if self.sent is None or d["timing"]["remote"] is None:
            return
        self.last = t
        self.data = d["timing"].copy()
        if kind == "frame":
            self.bytes += nbytes
            if d.get("step", 0) > 0 and self.first_step is None:
                self.first_step = t - self.sent
            self.frames.append((stamp, t))
        if kind in ("done", "error", "aborted"):
            if d.get("seconds") is not None:
                self.data["policy"] = d["seconds"]
            self.data["policy_running"] = False
            self.end = t

    def snapshot(self, t):
        if self.final is not None:
            return self.final
        v = self.data
        total = (
            (self.end if self.end is not None else t) - self.start
            if self.start is not None
            else None
        )
        wait = (
            (self.sent if self.sent is not None else t) - self.start
            if total is not None
            else None
        )
        dt = (
            min(2.5, max(0, t - self.last))
            if self.last is not None and self.end is None and v.get("policy_running")
            else 0
        )
        policy = None if v.get("policy") is None else v["policy"] + dt
        pause = v.get("hold", 0) + (dt if v.get("paused") else 0)
        active = None if policy is None else max(0, policy - pause)
        remote = v.get("remote")
        setup = edge = None
        if self.end is not None and self.sent is not None and remote is not None:
            setup = None if policy is None else remote - policy
            edge = 1000 * ((self.end - self.sent) - remote)
        delay = []
        if self.sync:
            # Minimum RTT sample limits queueing error in the clock alignment.
            _, best, offset = min(self.sync, key=lambda a: a[1])
            delay = [
                max(0, (local - remote_stamp - offset) * 1000)
                for remote_stamp, local in self.frames
            ]
        slept = (
            max(0, sleep_counter() - self.sleep_start)
            if self.sleep_start is not None
            else 0
        )
        slept = slept if slept > 0.01 else 0
        return dict(
            total_s=total,
            sleep_s=slept,
            timing_note="sleep" if slept else "",
            wait_s=wait,
            remote_s=remote,
            silence_s=max(0, t - (self.last or self.sent))
            if self.sent and not self.end
            else 0,
            policy_s=policy,
            pause_s=pause,
            active_s=active,
            setup_finish_s=setup,
            edge_ms=edge,
            ssh_ms=self.sync[-1][1] * 1000 if self.sync else None,
            ssh_p50_ms=median(self.rtts) if self.rtts else None,
            ssh_p95_ms=percentile(self.rtts, 0.95),
            frame_ms=delay[-1] if delay else None,
            frame_p50_ms=median(delay) if delay else None,
            frame_p95_ms=percentile(delay, 0.95),
            align_ms=best * 500 if self.sync else None,
            preview_s=v.get("preview", 0),
            frame_write_s=v.get("write", 0),
            frames=v.get("frames", 0),
            wire_mib=self.bytes / (1024 * 1024),
            first_step_s=self.first_step,
            rtt_samples=len(self.rtts),
            frame_samples=len(delay),
            last_cmd_ms=self.last_cmd,
            action=self.action,
            live=bool(v.get("policy_running")),
            paused=bool(v.get("paused")),
            counting=self.start is not None and self.end is None,
            waiting=self.start is not None and self.sent is None,
        )

    def freeze(self, t, **info):
        if self.start is None or self.final is not None:
            return None
        snap = self.snapshot(t)
        snap.update(**info, counting=False, live=False, waiting=False, paused=False)
        self.final = snap
        return snap
