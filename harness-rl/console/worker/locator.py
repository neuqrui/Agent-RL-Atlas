"""Convert a text-conditioned 2D proposal into a LIBERO segmentation mask."""

import base64
import io
import json
import os
import re
import urllib.request
import numpy as np
from PIL import Image
from pyrualean.hosts.sam3_local import Segmented
from depth_filter import filter_box


class DepthLocator:
    def __init__(self, url, model):
        self.url = os.getenv("LOCATOR_URL", url).rstrip("/")
        self.model = os.getenv("LOCATOR_MODEL", model)
        self.session = None

    def propose(self, image, query):
        buf = io.BytesIO()
        Image.fromarray(np.asarray(image)).save(buf, "PNG")
        uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        prompt = f'Locate {query} in this image. Return its bounding box in JSON as {{"bbox_2d": [x_min, y_min, x_max, y_max]}} using coordinates normalized to 0-1000. If absent return {{"bbox_2d": null}}.'
        parts = [
            dict(type="text", text=prompt),
            dict(type="text", text="Image"),
            dict(type="image_url", image_url={"url": uri}),
        ]
        body = dict(
            model=self.model,
            temperature=0,
            messages=[dict(role="user", content=parts)],
            chat_template_kwargs={"enable_thinking": False},
        )
        req = urllib.request.Request(
            self.url + "/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=20) as f:
            text = json.load(f)["choices"][0]["message"]["content"]
        proposal = json.loads(
            re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$", "", text.strip())
        )
        if isinstance(proposal, list):
            proposal = proposal[0]
        x, y, X, Y = proposal["bbox_2d"]
        if not 0 <= x < X <= 1000 or not 0 <= y < Y <= 1000:
            raise ValueError("Invalid normalized box")
        h, w = np.asarray(image).shape[:2]
        return [
            round(x * w / 1000),
            round(y * h / 1000),
            round(X * w / 1000),
            round(Y * h / 1000),
        ]

    def segment(self, image, *, text_prompt=None, point=None, min_score=0.2):
        if point is not None or not text_prompt:
            return Segmented(False, reason="Depth localization needs a text prompt")
        camera = next(
            (k for k, v in self.session.views().items() if v["color"] is image), None
        )
        if camera is None:
            return Segmented(False, reason="No matching depth frame")
        try:
            box = self.propose(image, text_prompt)
            if box[0] >= box[2] or box[1] >= box[3]:
                raise ValueError("Empty box")
        except (TypeError, IndexError, ValueError, KeyError, AttributeError, OSError):
            return Segmented(False, reason="No valid VLM box")
        mask, _ = filter_box(
            self.session.world(camera), self.session.robot_pixels(camera), box
        )
        y, x = np.where(mask)
        if not x.size:
            return Segmented(False, reason="No connected depth component")
        return Segmented(
            True,
            score=1.0,
            mask=mask,
            box=[int(x.min()), int(y.min()), int(x.max() + 1), int(y.max() + 1)],
        )
