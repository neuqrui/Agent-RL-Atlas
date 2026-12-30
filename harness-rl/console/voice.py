"""Local, incremental microphone ASR. Audio stays in RAM in the local server."""

import re
import secrets
import threading
import time
from collections import deque

import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.vad import get_vad_model

clock = time.monotonic
models = {}
decode_lock = threading.Lock()
sessions = {}
sessions_lock = threading.Lock()


def recognizer(lang):
    if lang not in ("en", "zh"):
        raise ValueError("请选择 English 或普通话")
    with decode_lock:
        if lang not in models:
            models[lang] = WhisperModel(
                "base.en" if lang == "en" else "base",
                device="cpu",
                compute_type="int8",
                cpu_threads=4,
                local_files_only=True,
            )
        return models[lang]


def decode(model, lang, x):
    with decode_lock:
        parts, _ = model.transcribe(
            x,
            language=lang,
            beam_size=1,
            temperature=0,
            condition_on_previous_text=False,
            without_timestamps=True,
            max_new_tokens=96,
            no_repeat_ngram_size=4,
        )
        parts = list(parts)
        text = " ".join(p.text.strip() for p in parts).strip()
        reliable = bool(parts) and all(
            p.no_speech_prob < 0.60
            and p.avg_logprob > -0.93
            and p.compression_ratio < 2.3
            for p in parts
        )
        if len(text) > max(24, int(len(x) * 36 / 16000)):
            return "", False
        return text, reliable


def endpoint(text, confident):
    """Return required silence (32 ms blocks) and whether to ask for review."""
    z = re.sub(r"[\s,，。！!？?、.\-…]+", "", text.lower())
    if confident and re.fullmatch(
        r"(stop|wait|pause|holdon|停|暂停|暂时停止|停止|停一下|停下|别动|等等|等一下|resume|continue|keepgoing|继续|继续执行|恢复|繼續|暫停)",
        z,
    ):
        return 15, False
    # A placement without its source is ambiguous. Never let the policy guess it.
    orphan = bool(
        re.match(
            r"^(?:请|先|再|然后)?(?:放到|放在|放进|放入|拿到|移到|挪到|摆到|摆在|送到|put(?:in|on|behind|nextto)|place(?:in|on|behind|nextto))",
            z,
        )
    )
    dangling = bool(
        re.search(
            r"(放到|放在|放进|放入|移到|移至|摆到|放|把|将|到|往|向|在|然后|再|和|并且|拿起放到|左边的|右边的)$",
            z,
        )
        or re.search(
            r"\b(the|a|and|put|place|pick|move|to|in|into|on|behind|next to|of|then|and then)$",
            text.lower().strip(".,?! "),
        )
    )
    no_verb = not re.search(
        r"[拿抓放移夹取捡摆推拉开关转举握换装抬降松升退回停闭合伸缩扶翻立递]|倒入|倒出|倒掉|\b(pick|grab|place|put|take|move|bring|get|lift|drop|open|close|push|pull|turn|stack|slide|use|grasp|return|release|reach|rotate|raise|lower|pour|go|hold|stop|pause|resume|continue)\b",
        text.lower(),
    )
    if orphan or dangling or no_verb or not confident or not z:
        return 141, True
    # Delay a plausible end enough for ordinary mid-sentence hesitations.
    return 35, False


class Stream:
    def __init__(self, lang):
        self.lang = lang
        self.model = recognizer(lang)
        self.vad = get_vad_model().session
        self.h = np.zeros((1, 1, 128), dtype=np.float32)
        self.c = self.h.copy()
        self.context = np.zeros(64, dtype=np.float32)
        self.pre = deque(maxlen=18)
        self.candidate = None
        self.revision = 0
        self.joined = False
        self.audio = []
        self.condition = threading.Condition()
        self.jobs = deque()
        self.events = deque()
        self.seq = self.turn = self.quiet = self.voiced = self.last_partial = 0
        self.active = self.closed = False
        self.last = clock()
        self.error = None
        self.task_context = self.latest_context = (False, None)
        threading.Thread(target=self.worker, daemon=True).start()

    def close(self):
        with self.condition:
            self.closed = True
            self.jobs.clear()
            self.events.clear()

            self.audio.clear()
            self.pre.clear()
            self.condition.notify_all()

    def wait_jobs(self):
        while not self.jobs and not self.closed:
            self.condition.wait(timeout=1)
            if clock() - self.last > 8:
                self.closed = True
        return not self.closed

    def worker(self):
        try:
            self.decode_turn()
        except Exception as exc:
            with self.condition:
                self.error = "本机转写失败 · " + str(exc)[:100]

    def decode_turn(self):
        while True:
            with self.condition:
                if not self.wait_jobs():
                    return
                turn, revision, candidate, samples, at, offset = self.jobs.popleft()
            text, confident = decode(self.model, self.lang, samples)
            with self.condition:
                if (
                    self.closed
                    or turn != self.turn
                    or revision != self.revision
                    or not self.active
                ):
                    continue
                event = dict(
                    id=turn,
                    final=False,
                    text=text,
                    confident=confident,
                    offset=offset,
                    ms=round((clock() - at) * 1000),
                    joined=self.joined,
                )
                if candidate:
                    delay, review = endpoint(text, confident)
                    self.candidate = (delay, review, event)
                    if self.quiet < delay:
                        self.events.append(dict(event, waiting=True, incomplete=review))
                elif text and confident:
                    self.events.append(event)

    def finish(self, event):
        self.events.append(event)

    def submit(self, candidate):
        # One running inference and the newest window only.
        self.jobs.clear()
        self.jobs.append(
            (
                self.turn,
                self.revision,
                candidate,
                np.concatenate(self.audio),
                clock(),
                self.seq * 32,
            )
        )
        self.condition.notify_all()

    def block(self, b):
        self.seq += 1
        inputs = np.concatenate([self.context, b])[None, :]
        self.context = b[-64:]
        prob, self.h, self.c = self.vad.run(
            None, {"input": inputs, "h": self.h, "c": self.c}
        )
        voice = float(prob.ravel()[0]) > (0.34 if self.active else 0.55)
        if not self.active:
            self.pre.append(b)
            if not voice:
                return
            self.task_context = self.latest_context
            self.turn += 1
            self.active = True
            self.joined = False
            self.audio = list(self.pre)
            self.pre.clear()
            self.quiet = self.last_partial = 0
            self.voiced = 1
            self.candidate = None
        else:
            if voice and self.quiet >= 15:
                # The old endpoint is provisional. Redecode the entire utterance,
                # retaining speech on both sides but compressing the long silence.
                self.revision += 1
                self.joined = True
                self.jobs.clear()
                self.candidate = None
                self.audio = self.audio[: -self.quiet] + self.audio[-7:]
                self.last_partial = len(self.audio)
            self.audio.append(b)
            self.voiced += int(voice)
            self.quiet = 0 if voice else self.quiet + 1
        if len(self.audio) - self.quiet >= 625:
            self.finish(
                {
                    "id": self.turn,
                    "final": True,
                    "text": "",
                    "confident": False,
                    "limit": True,
                }
            )
            self.active = False
        elif self.quiet == 15:
            if self.voiced >= 3:
                self.submit(True)
            else:
                self.active = False
        elif self.candidate is not None and self.quiet >= self.candidate[0]:
            _delay, review, event = self.candidate
            self.finish(
                dict(event, final=True, review=review, silence_ms=self.quiet * 32)
            )
            self.active = False
        elif (
            self.voiced >= 3
            and len(self.audio) - self.last_partial >= 12
            and self.quiet < 11
        ):
            self.submit(False)
            self.last_partial = len(self.audio)
        if not self.active:
            self.pre.extend(self.audio[-min(self.quiet, 10) :] if self.quiet else [])
            self.audio = []
            self.candidate = None

    def feed(self, payload, offset, context=(False, None)):
        if not payload or len(payload) % 1024 or len(payload) > 32768:
            raise ValueError("音频块格式不正确")
        samples = np.frombuffer(payload, dtype="<i2").astype(np.float32) / 32768
        with self.condition:
            if self.error:
                raise ValueError(self.error)
            if self.closed or clock() - self.last > 5 or offset != self.seq:
                raise ValueError("音频流已中断，请重新打开麦克风")
            self.last = clock()
            self.latest_context = context
            for block in samples.reshape(-1, 512):
                self.block(block)
            events = list(self.events)
            self.events.clear()
            return {
                "speaking": self.active and self.quiet < 10,
                "waiting": self.active and self.quiet >= 15,
                "events": events,
                "level": float(np.sqrt(np.mean(samples * samples))),
            }


def handle(path, payload, context=(False, None)):
    _, _, action, key, *extra = path.split("/")
    with sessions_lock:
        for sid in list(sessions):
            if clock() - sessions[sid].last > 8 or sessions[sid].closed:
                sessions.pop(sid).close()
        if action == "open":
            if sessions:
                raise ValueError("其他页面正在使用实时语音，请先关闭")
            sid = secrets.token_hex(16)
            sessions[sid] = Stream(key)
            return {"session": sid}
        if key not in sessions:
            raise ValueError("实时语音连接已结束")
        if action == "close":
            sessions.pop(key).close()
            return {"ok": True}
        if action == "feed" and len(extra) == 1:
            return sessions[key].feed(payload, int(extra[0]), context)
    raise ValueError("未知的语音请求")
