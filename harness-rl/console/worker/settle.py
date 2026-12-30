"""Short passive physics tails for the interactive LIBERO viewer only."""

import numpy as np

MAX_TICKS = 20


def moving(scene):
    # MuJoCo free joints have three linear and three angular velocities.
    starts = scene.model.jnt_dofadr[scene.model.jnt_type == 0]
    if not len(starts):
        return False
    v = scene.data.qvel[starts[:, None] + np.arange(6)]
    return bool(
        (np.linalg.norm(v[:, :3], axis=1) > 0.01).any()
        or (np.linalg.norm(v[:, 3:], axis=1) > 0.12).any()
    )


def settle(scene, grip, interrupted, frame):
    if grip >= 0 or scene.opening() < 0.90 or not moving(scene):
        return 0
    start = scene.steps
    quiet = 0
    while scene.steps - start < MAX_TICKS:
        if interrupted() or scene.over() or not scene.act([0.0] * 6 + [-1.0]):
            break
        quiet = 0 if moving(scene) else quiet + 1
        if quiet >= 2:
            break
        if (scene.steps - start) % 2 == 0 and scene.steps % 4:
            frame(False)
    if scene.steps > start:
        frame(True)
    return scene.steps - start


def install(tk, interrupted, frame, report):
    # The toolkit logs the native actions and captures both cameras *after*
    # this handler returns, so observations, budgets and replay stay aligned.
    session = tk.session
    scene = session.scene

    def wrap(fn):
        def run(**kwargs):
            start = scene.steps
            result = fn(**kwargs)
            if (
                scene.steps == start
                or result.get("error")
                or (kwargs.get("opening") is not None and float(kwargs["opening"]) < 1)
            ):
                return result
            n = settle(
                scene,
                session.grip_command,
                lambda: interrupted() or session.cancelled.is_set(),
                frame,
            )
            if n:
                result["steps_used"] = scene.steps - start
                if "status" in result:
                    result["status"]["step"] = scene.steps
                if "opening" in result:
                    result["opening"] = round(scene.opening(), 3)
                if "final_xyz" in result:
                    result["final_xyz"] = np.round(scene.tcp_pose()[:3, 3], 4).tolist()
                report(n)
            return result

        return run

    for name in ("move_pose", "home", "grip"):
        tk._tools[name] = wrap(tk._tools[name])
