"""Keep the largest contiguous 3D surface inside a visual proposal."""

import time

import cv2
import numpy as np
from pyrualean.hosts.libero_scene import CANONICAL_TABLE_Z


def filter_box(world, robot, box, gap=0.010, min_pixels=12):
    start = time.perf_counter()
    x, y, X, Y = box
    points = world[y:Y, x:X]
    valid = (
        ~robot[y:Y, x:X].astype(bool)
        & np.isfinite(points).all(-1)
        & (points[..., 2] > CANONICAL_TABLE_Z + 0.004)
    )
    h, w = valid.shape
    mask = np.zeros(robot.shape, dtype=bool)
    if valid.any():
        # Interleave nodes and edges. Only join adjacent pixels close in 3D.
        grid = np.zeros((2 * h - 1, 2 * w - 1), np.uint8)
        grid[::2, ::2] = valid
        with np.errstate(invalid="ignore"):
            for axis in (0, 1):
                close = np.linalg.norm(np.diff(points, axis=axis), axis=2) < gap
                if axis:
                    grid[::2, 1::2] = close & valid[:, :-1] & valid[:, 1:]
                else:
                    grid[1::2, ::2] = close & valid[:-1] & valid[1:]
        _, labels = cv2.connectedComponents(grid, connectivity=4)
        ids = labels[::2, ::2]
        counts = np.bincount(ids[valid])
        if counts.max() >= min_pixels:
            mask[y:Y, x:X] = ids == counts.argmax()
    return mask, dict(
        raw_px=valid.size,
        valid_px=int(valid.sum()),
        kept_px=int(mask.sum()),
        threshold_mm=gap * 1000,
        ms=round((time.perf_counter() - start) * 1000, 2),
    )
