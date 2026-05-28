"""Image helpers: resize, colorize saliency map, overlay heatmap, b64 encode."""
from __future__ import annotations

import base64
import io
from pathlib import Path
from typing import Union

import numpy as np
from PIL import Image

try:
    from matplotlib import colormaps as _mpl_colormaps  # mpl >= 3.7
    def _get_cmap(name: str):
        return _mpl_colormaps.get_cmap(name)
except ImportError:  # pragma: no cover — older matplotlib fallback
    from matplotlib import cm as _cm

    def _get_cmap(name: str):
        return _cm.get_cmap(name)


def resize_keep_aspect(image: Image.Image, max_side: int) -> Image.Image:
    w, h = image.size
    longest = max(w, h)
    if longest <= max_side:
        return image
    scale = max_side / float(longest)
    new_size = (max(1, int(round(w * scale))), max(1, int(round(h * scale))))
    return image.resize(new_size, Image.BILINEAR)


def colorize_saliency(saliency: np.ndarray, cmap: str = "jet") -> np.ndarray:
    arr = np.clip(saliency, 0.0, 1.0)
    colormap = _get_cmap(cmap)
    rgba = colormap(arr)
    rgb = (rgba[..., :3] * 255.0).astype(np.uint8)
    return rgb


def overlay_saliency(
    base: Image.Image,
    heatmap: Image.Image,
    alpha: float = 0.55,
) -> Image.Image:
    base_rgb = base.convert("RGB")
    heatmap_rgb = heatmap.convert("RGB").resize(base_rgb.size, Image.BILINEAR)
    base_arr = np.asarray(base_rgb, dtype=np.float32)
    heat_arr = np.asarray(heatmap_rgb, dtype=np.float32)
    blended = base_arr * (1.0 - alpha) + heat_arr * alpha
    return Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8))


def encode_image_b64(image_or_path: Union[Image.Image, Path, str]) -> str:
    if isinstance(image_or_path, (str, Path)):
        with open(image_or_path, "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")
    buf = io.BytesIO()
    image_or_path.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")
