"""DeepGaze IIE wrapper: load model, run inference, build heatmap + overlay."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import torch
from PIL import Image
from scipy.special import logsumexp

from ..config import SaliencySettings
from ..utils.image_utils import (
    colorize_saliency,
    overlay_saliency,
    resize_keep_aspect,
)


# Per-viewport scroll-depth attention weights.
# Derived from Nielsen Norman Group "Scrolling and Attention" + Chartbeat
# scroll-depth public data. Index 0 = first viewport (above the fold).
# Anything past the table reuses the last value (deep tail).
SCROLL_DEPTH_WEIGHTS: tuple[float, ...] = (1.00, 0.60, 0.35, 0.20, 0.12, 0.08)
VIEWPORT_OVERLAP: float = 0.30  # 30% overlap between adjacent tiles


@dataclass
class SaliencyResult:
    saliency_path: Path
    overlay_path: Path
    log_density: np.ndarray
    saliency_norm: np.ndarray
    inference_size: tuple[int, int]
    device: str
    viewport_count: int = 1


def _scroll_weight(viewport_idx: int) -> float:
    if viewport_idx < len(SCROLL_DEPTH_WEIGHTS):
        return SCROLL_DEPTH_WEIGHTS[viewport_idx]
    return SCROLL_DEPTH_WEIGHTS[-1]


def _viewport_tiles(
    image_height: int, viewport_height: int, overlap: float
) -> list[tuple[int, int, int]]:
    """Return list of (viewport_idx, y_start, y_end) covering the full page."""
    if viewport_height <= 0 or image_height <= 0:
        return [(0, 0, image_height)]
    step = max(1, int(viewport_height * (1.0 - overlap)))
    tiles: list[tuple[int, int, int]] = []
    y = 0
    idx = 0
    while y < image_height:
        y_end = min(y + viewport_height, image_height)
        tiles.append((idx, y, y_end))
        if y_end >= image_height:
            break
        y += step
        idx += 1
    return tiles


def _resolve_device(preference: str) -> torch.device:
    if preference == "cuda":
        return torch.device("cuda")
    if preference == "cpu":
        return torch.device("cpu")
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def _gaussian_centerbias(h: int, w: int, sigma_factor: float = 0.225) -> np.ndarray:
    """Build a log-density centerbias prior shaped (H, W)."""
    sigma = sigma_factor * float(min(h, w))
    if sigma <= 0:
        sigma = max(1.0, min(h, w) * 0.225)
    ys = np.arange(h).reshape(-1, 1)
    xs = np.arange(w).reshape(1, -1)
    cy, cx = h / 2.0, w / 2.0
    log_density = -((xs - cx) ** 2 + (ys - cy) ** 2) / (2.0 * sigma ** 2)
    log_density = log_density - logsumexp(log_density)
    return log_density.astype(np.float32)


class DeepGazeIIEModel:
    """Lazy-loading wrapper around deepgaze_pytorch.DeepGazeIIE."""

    def __init__(self, settings: SaliencySettings):
        self.settings = settings
        self.device = _resolve_device(settings.device)
        self._model = None

    def _load(self) -> None:
        if self._model is not None:
            return
        try:
            import deepgaze_pytorch  # noqa: WPS433 — lazy import
        except ImportError as exc:
            raise RuntimeError(
                "deepgaze-pytorch is not installed. Run: pip install deepgaze-pytorch"
            ) from exc
        model = deepgaze_pytorch.DeepGazeIIE(pretrained=True)
        model.to(self.device)
        model.eval()
        self._model = model

    @torch.inference_mode()
    def predict(self, image: Image.Image) -> tuple[np.ndarray, np.ndarray, tuple[int, int]]:
        self._load()
        rgb = image.convert("RGB")
        target = resize_keep_aspect(rgb, self.settings.max_side)
        arr = np.array(target, dtype=np.float32)
        h, w = arr.shape[:2]
        tensor = torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0).to(self.device)

        centerbias = _gaussian_centerbias(h, w)
        cb_tensor = torch.from_numpy(centerbias).unsqueeze(0).to(self.device)

        log_density = self._model(tensor, cb_tensor)
        log_density_np = log_density.detach().cpu().numpy()[0, 0]

        density = np.exp(log_density_np - log_density_np.max())
        if density.max() > 0:
            saliency = density / density.max()
        else:
            saliency = density
        return log_density_np, saliency.astype(np.float32), (w, h)

    def analyze(
        self,
        screenshot_path: Path,
        output_dir: Path,
        stem: str,
        viewport_height: Optional[int] = None,
    ) -> SaliencyResult:
        """Per-viewport saliency analysis with scroll-depth weighting.

        Splits the full-page screenshot into overlapping viewport-sized tiles,
        runs DeepGaze on each independently, multiplies each tile's saliency
        by the corresponding scroll-depth weight (top viewport = 1.0, deeper
        viewports = smaller), and combines into a single full-page heatmap
        that reflects realistic user attention rather than treating the page
        as one static image.

        viewport_height: pixel height of the user's actual browser viewport;
        if None, falls back to single-shot full-page mode (legacy behavior).
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        with Image.open(screenshot_path) as src:
            full_rgb = src.convert("RGB")
            full_w, full_h = full_rgb.size

            # Single-shot fallback: page shorter than one viewport, no need to tile.
            if (
                viewport_height is None
                or viewport_height <= 0
                or full_h <= viewport_height
            ):
                log_density, saliency, infer_size = self.predict(full_rgb)
                viewport_count = 1
                combined = saliency
            else:
                tiles = _viewport_tiles(full_h, viewport_height, VIEWPORT_OVERLAP)
                viewport_count = len(tiles)

                # We want each pixel's final value to be
                #   saliency_within_tile × scroll_depth_weight
                # When tiles overlap, take the maximum across overlapping
                # contributions — this preserves the strongest signal and
                # does NOT average the weight away (a previous bug used
                # weighted-average division which canceled the weight).
                combined = np.zeros((full_h, full_w), dtype=np.float32)

                last_log_density = None
                last_infer_size = (full_w, viewport_height)
                for idx, y_start, y_end in tiles:
                    tile_pil = full_rgb.crop((0, y_start, full_w, y_end))
                    log_density, saliency, infer_size = self.predict(tile_pil)
                    last_log_density = log_density
                    last_infer_size = infer_size

                    sal_pil = Image.fromarray(
                        (saliency * 255.0).clip(0, 255).astype(np.uint8)
                    )
                    sal_at_tile = (
                        np.asarray(
                            sal_pil.resize((full_w, y_end - y_start), Image.BILINEAR),
                            dtype=np.float32,
                        )
                        / 255.0
                    )

                    w = _scroll_weight(idx)
                    weighted = sal_at_tile * w
                    combined[y_start:y_end] = np.maximum(
                        combined[y_start:y_end], weighted
                    )

                # Global normalize to [0, 1] for display — preserves the
                # weight-induced relative falloff between viewports.
                if combined.max() > 0:
                    combined = combined / combined.max()

                log_density = last_log_density if last_log_density is not None else combined
                infer_size = last_infer_size

            heatmap_rgb = colorize_saliency(combined, cmap=self.settings.colormap)
            heatmap_image = Image.fromarray(heatmap_rgb).resize(
                full_rgb.size, Image.BILINEAR
            )
            overlay_image = overlay_saliency(
                base=full_rgb,
                heatmap=heatmap_image,
                alpha=self.settings.overlay_alpha,
            )
            saliency_path = output_dir / f"{stem}_heatmap.png"
            overlay_path = output_dir / f"{stem}_overlay.png"
            heatmap_image.save(saliency_path)
            overlay_image.save(overlay_path)

        return SaliencyResult(
            saliency_path=saliency_path,
            overlay_path=overlay_path,
            log_density=log_density,
            saliency_norm=combined,
            inference_size=infer_size,
            device=str(self.device),
            viewport_count=viewport_count,
        )
