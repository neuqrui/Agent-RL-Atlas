"""UniAgent Gateway episode runner for PyRUA-Coder LIBERO GRPO."""

from __future__ import annotations

import asyncio
import json
import shutil
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import time
from typing import Any
from urllib.parse import urlsplit


DEFAULT_PYRUA_ROOT = Path(
    os.getenv("PYRUA_ROOT", Path(__file__).resolve().parents[2] / ".deps/coder")
)
DEFAULT_LIBERO_ENV = DEFAULT_PYRUA_ROOT / ".envs/libero"


def _gateway_base_url(address: str) -> str:
    """Normalize a UniAgent gateway session URL for local subprocess access."""
    url = urlsplit(address)
    if url.scheme not in {"http", "https"} or not url.hostname or not url.port:
        raise ValueError(f"Invalid UniAgent gateway URL: {address!r}")
    return address.rstrip("/")


def _build_libero_env(libero_env: Path, sam3_endpoint: str) -> dict[str, str]:
    """Construct environment variables for the pyrualean LIBERO subprocess."""
    env_script = libero_env / "pyrua-libero.env"
    if not env_script.is_file():
        raise FileNotFoundError(
            f"Missing {env_script}. Run PyRUA-Lean/install/libero.sh first."
        )
    cmd = (
        f"set -a && source {shlex.quote(str(env_script))} >/dev/null && "
        "python3 -c 'import json, os; print(json.dumps(dict(os.environ)))'"
    )
    proc = subprocess.run(
        ["bash", "-lc", cmd],
        check=True,
        capture_output=True,
        text=True,
    )
    env = json.loads(proc.stdout)
    env["PYRUALEAN_SAM3_ENDPOINT"] = sam3_endpoint
    env["OPENAI_API_KEY"] = "uni-agent-gateway"
    no_proxy_items = [
        x.strip() for x in env.get("no_proxy", "").split(",") if x.strip()
    ]
    for host in ("127.0.0.1", "localhost"):
        if host not in no_proxy_items:
            no_proxy_items.append(host)
    no_proxy_str = ",".join(no_proxy_items)
    env["no_proxy"] = no_proxy_str
    env["NO_PROXY"] = no_proxy_str
    return env


def _compute_reward(
    *,
    environment_success: bool,
    solved_within_budget: bool,
    reward_mode: str,
) -> float:
    if reward_mode == "strict":
        return 1.0 if environment_success else 0.0
    if reward_mode == "solved_within_budget":
        return 1.0 if solved_within_budget else 0.0
    if reward_mode == "shaped":
        if environment_success:
            return 1.0
        if solved_within_budget:
            return 0.5
        return 0.0
    raise ValueError(f"Unknown reward_mode={reward_mode!r}")


def _rollout(
    *,
    suite: str,
    task: int,
    seed: int,
    episode_dir: Path,
    base_url: str,
    libero_env: Path,
    sam3_endpoint: str,
    model_name: str,
    max_turns: int,
    max_replies: int,
    turn_tokens: int,
    temperature: float,
    top_p: float,
    top_k: int,
    nudges: int,
    timeout: int,
    episode_end: str,
    render_mode: str,
    reward_mode: str,
) -> tuple[float, bool, bool, dict[str, Any]]:
    py_bin = libero_env / "bin" / "python"
    if not py_bin.is_file():
        raise FileNotFoundError(f"LIBERO python not found: {py_bin}")

    env = _build_libero_env(libero_env, sam3_endpoint)
    gateway_url = _gateway_base_url(base_url)
    gw_host = urlsplit(gateway_url).hostname
    if gw_host and gw_host not in env["no_proxy"].split(","):
        env["no_proxy"] = f"{env['no_proxy']},{gw_host}"
        env["NO_PROXY"] = env["no_proxy"]

    cmd = [
        str(py_bin),
        "-m",
        "pyrualean.play",
        "--robot",
        "libero_xpl",
        "--suite",
        str(suite),
        "--task",
        str(task),
        "--seed",
        str(seed),
        "--sam3-endpoint",
        str(sam3_endpoint),
        "--render",
        str(render_mode),
        "--out",
        str(episode_dir),
        "--model",
        str(model_name),
        "--base-url",
        gateway_url,
        "--max-turns",
        str(max_turns),
        "--max-replies",
        str(max_replies),
        "--max-tokens",
        str(turn_tokens),
        "--temperature",
        str(temperature),
        "--top-p",
        str(top_p),
        "--top-k",
        str(top_k),
        "--nudges",
        str(nudges),
        "--budget-s",
        str(timeout),
        "--request-timeout-s",
        str(min(timeout, 600)),
        "--episode-end",
        str(episode_end),
    ]

    started = time.perf_counter()
    log_path = episode_dir / "play.log"
    with log_path.open("w", encoding="utf-8") as log_file:
        try:
            proc = subprocess.run(
                cmd,
                env=env,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                timeout=timeout + 120,
                check=False,
            )
            returncode = proc.returncode
        except subprocess.TimeoutExpired:
            returncode = -1
    wall_s = time.perf_counter() - started

    result_path = episode_dir / "result.json"
    if not result_path.is_file():
        tail = ""
        if log_path.is_file():
            tail = log_path.read_text(encoding="utf-8", errors="replace")[-1000:]
        raise RuntimeError(
            f"pyrualean.play exited with rc={returncode} without result.json "
            f"for {suite}:t{task}:s{seed} (dir={episode_dir}):\n{tail}"
        )

    result = json.loads(result_path.read_text(encoding="utf-8"))
    status = str(result.get("status") or "unknown")
    if status == "boot_error":
        raise RuntimeError(
            f"LIBERO boot_error for {suite}:t{task}:s{seed}: {result.get('error')}"
        )

    ending = result.get("ending") or {}
    env_success = bool(result.get("environment_success", False))
    solved_within_budget = bool(ending.get("solved_within_budget", False))
    finished = status == "completed"
    reward = _compute_reward(
        environment_success=env_success,
        solved_within_budget=solved_within_budget,
        reward_mode=reward_mode,
    )
    metrics: dict[str, Any] = {
        "robot_success": int(env_success),
        "robot_solved_within_budget": int(solved_within_budget),
        "robot_completed": int(finished),
        "robot_tool_turns": int(result.get("tool_turns") or 0),
        "robot_calls": int(result.get("calls") or 0),
        "robot_stateful_calls": int(result.get("stateful_calls") or 0),
        "robot_env_steps": int(result.get("env_steps") or 0),
        "robot_wall_s": round(wall_s, 3),
    }
    if os.environ.get("ROBOT_GRPO_KEEP_ROLLOUTS", "0") != "1":
        shutil.rmtree(episode_dir, ignore_errors=True)
        try:
            log_path.unlink(missing_ok=True)
        except OSError:
            pass
    return reward, env_success, finished, metrics


async def run_robot_episode(
    *,
    session,
    tools_kwargs=None,
    libero_env: str = str(DEFAULT_LIBERO_ENV),
    sam3_endpoint: str = "127.0.0.1:8455",
    rollout_dir: str = "/tmp/robot_grpo_rollouts",
    model_name: str = "PyRUA-Coder-1.0",
    max_turns: int = 30,
    max_replies: int = 40,
    turn_tokens: int = 2048,
    temperature: float = 1.0,
    top_p: float = 1.0,
    top_k: int = -1,
    nudges: int = 2,
    timeout: int = 600,
    episode_end: str = "finish",
    render_mode: str = "cpu",
    reward_mode: str = "strict",
    **_,
):
    """Drive one PyRUA-Coder LIBERO episode against the active UniAgent gateway session."""
    from uni_agent.tasks import TaskResult

    kwargs = tools_kwargs or {}
    suite = str(kwargs["suite"])
    task = int(kwargs["task"])
    seed = int(kwargs["seed"])
    if not getattr(session, "base_url", None):
        raise RuntimeError("Missing UniAgent gateway session base_url")

    root = Path(rollout_dir)
    root.mkdir(parents=True, exist_ok=True)
    episode_dir = Path(tempfile.mkdtemp(prefix=f"{suite}_t{task}_s{seed}_", dir=root))

    reward, passed, finished, metrics = await asyncio.to_thread(
        _rollout,
        suite=suite,
        task=task,
        seed=seed,
        episode_dir=episode_dir,
        base_url=session.base_url,
        libero_env=Path(libero_env),
        sam3_endpoint=str(sam3_endpoint),
        model_name=str(model_name),
        max_turns=int(max_turns),
        max_replies=int(max_replies),
        turn_tokens=int(turn_tokens),
        temperature=float(temperature),
        top_p=float(top_p),
        top_k=int(top_k),
        nudges=int(nudges),
        timeout=int(timeout),
        episode_end=str(episode_end),
        render_mode=str(render_mode),
        reward_mode=str(reward_mode),
    )
    return TaskResult(
        reward=reward,
        accuracy=float(passed),
        finished=finished,
        extra_info=metrics,
    )


def select_robot_work_trajectory(session_id: str, trajectories: list) -> list:
    """Keep all PyRUA-Coder LIBERO work trajectories recorded by UniAgent gateway."""
    return list(trajectories)
