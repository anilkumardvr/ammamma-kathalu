"""The map for soft.cpp: how near each part of a picture is, where the figures are, and where leaves stir.

  python ammamma/soft.py mask W H PICTURE.rgb OUT.raw    only with mediapipe (its figure finder is open source and runs here, nothing is paid)

Without mediapipe, or when it finds nobody, the camera still glides and the leaves still stir."""

import sys
from pathlib import Path

import numpy as np


def figures(rgb):
    """0..1 for every pixel: part of a person or an animal"""
    import mediapipe as mp

    with mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=0) as s:
        return np.asarray(s.process(rgb).segmentation_mask, np.float32)


def field(rgb, mask=None):
    """uint8 picture: nearness, figure, leaves; all of them smooth, so that no edge can tear"""
    from scipy.ndimage import gaussian_filter, zoom

    h, w = rgb.shape[:2]
    k = 4  # worked out at a quarter of the size
    small = rgb[::k, ::k].astype(np.float32)
    hh, ww = small.shape[:2]
    m = np.zeros((hh, ww), np.float32) if mask is None else np.clip(mask[::k, ::k], 0, 1)
    soft = lambda x, s: gaussian_filter(x, s * ww / 270)
    fig = np.clip(soft(m, 7), 0, 1)
    y = np.linspace(0, 1, hh, dtype=np.float32)[:, None]
    ground = np.broadcast_to(0.12 + 0.6 * np.clip((y - 0.35) / 0.65, 0, 1) ** 1.3, (hh, ww))
    near = soft(np.maximum(ground, 0.8 * np.clip(soft(m, 10), 0, 1)), 6)
    r, g, b = small[..., 0], small[..., 1], small[..., 2]
    green = ((g > r * 0.98) & (g > b * 1.25) & (g > 45)).astype(np.float32)
    leaf = np.clip(soft(green, 5) * 1.5, 0, 1) * (1 - np.clip(fig * 1.6, 0, 1))
    out = np.stack([near, fig, leaf], -1)
    return (255 * np.clip(zoom(out, (h / hh, w / ww, 1), order=1), 0, 1)).astype(np.uint8)


if __name__ == '__main__':
    w, h = int(sys.argv[2]), int(sys.argv[3])
    rgb = np.fromfile(sys.argv[4], np.uint8).reshape(h, w, 3)
    np.clip(255 * figures(rgb), 0, 255).astype(np.uint8).tofile(Path(sys.argv[5]))
