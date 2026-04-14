#!/usr/bin/env python3
"""Generate a morph sequence between two images.

Usage:
    python morph_demo.py img1 img2 pts1.txt pts2.txt out_prefix [n_frames]

Points files: one point per line, tab or space separated: x y
(produced by cursor_demo.py).

Border points are added automatically so the full image is warped.
Triangulation is computed ONCE on the mean of both point sets.
"""
import sys
import os
import numpy as np
from skimage import io, img_as_ubyte
from skimage.transform import resize as sk_resize
from scipy.spatial import Delaunay

from morph import morph


def load_points(fname):
    pts = []
    with open(fname, 'r') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) < 2:
                continue
            try:
                x, y = float(parts[0]), float(parts[1])
            except ValueError:
                continue
            pts.append([x, y])
    return np.array(pts, dtype=np.float64)


def rescale_points(pts, old_h, old_w, new_h, new_w):
    """Rescale (x,y) points from old image size to new image size."""
    pts = pts.copy()
    pts[:, 0] *= (new_w - 1) / (old_w - 1)
    pts[:, 1] *= (new_h - 1) / (old_h - 1)
    return pts


def add_border_points(pts, H, W, n_per_edge=4):
    """Append corner and edge points so the entire image is triangulated."""
    extra = []
    extra.append([0.0, 0.0])
    extra.append([W - 1.0, 0.0])
    extra.append([W - 1.0, H - 1.0])
    extra.append([0.0, H - 1.0])
    for edge in range(4):
        for k in range(1, n_per_edge + 1):
            t = k / float(n_per_edge + 1)
            if edge == 0:
                x, y = t * (W - 1), 0.0
            elif edge == 1:
                x, y = W - 1.0, t * (H - 1)
            elif edge == 2:
                x, y = (1.0 - t) * (W - 1), H - 1.0
            else:
                x, y = 0.0, (1.0 - t) * (H - 1)
            extra.append([x, y])
    extra = np.array(extra, dtype=np.float64)
    return np.vstack([pts, extra])


def schedule(idx, n):
    """Return (warp_frac, dissolve_frac) for frame idx out of n.
    warp increases linearly 0->1; dissolve delayed to second half."""
    t = idx / max(1, n - 1)
    warp = t
    dissolve = t
    return warp, dissolve


def main():
    if len(sys.argv) < 6:
        print(__doc__)
        sys.exit(1)

    img1_path = sys.argv[1]
    img2_path = sys.argv[2]
    pts1_path = sys.argv[3]
    pts2_path = sys.argv[4]
    prefix = sys.argv[5]
    n_frames = int(sys.argv[6]) if len(sys.argv) >= 7 else 30

    # Load images
    raw1 = io.imread(img1_path)
    raw2 = io.imread(img2_path)
    pts1_raw = load_points(pts1_path)
    pts2_raw = load_points(pts2_path)

    if pts1_raw.shape[0] != pts2_raw.shape[0]:
        raise ValueError('Point files must have the same number of points')

    # Resize both images to a common size (use the smaller dimensions)
    h1, w1 = raw1.shape[:2]
    h2, w2 = raw2.shape[:2]
    H = min(h1, h2)
    W = min(w1, w2)
    print(f'Common size: {H} x {W}')

    img1 = sk_resize(raw1, (H, W), anti_aliasing=True, preserve_range=True).astype(np.float64)
    img2 = sk_resize(raw2, (H, W), anti_aliasing=True, preserve_range=True).astype(np.float64)

    # Rescale points to match new size
    pts1 = rescale_points(pts1_raw, h1, w1, H, W)
    pts2 = rescale_points(pts2_raw, h2, w2, H, W)

    # Add border anchor points (same extras for both sets)
    pts1 = add_border_points(pts1, H, W, n_per_edge=4)
    pts2 = add_border_points(pts2, H, W, n_per_edge=4)

    # Compute triangulation ONCE on mean points
    mean_pts = 0.5 * (pts1 + pts2)
    tri = Delaunay(mean_pts).simplices
    print(f'Triangulation: {len(tri)} triangles from {len(mean_pts)} points')

    for i in range(n_frames):
        warp, dissolve = schedule(i, n_frames)
        print(f'  Frame {i+1}/{n_frames}  warp={warp:.3f}  dissolve={dissolve:.3f}')
        out = morph(img1, img2, pts1, pts2, tri, warp, dissolve)
        out_u8 = img_as_ubyte(np.clip(out / 255.0, 0, 1))
        fname = f'{prefix}_{i+1:05d}.png'
        io.imsave(fname, out_u8)

    # Assemble video
    try:
        import imageio
        frames = sorted(
            f'{prefix}_{i+1:05d}.png' for i in range(n_frames)
        )
        with imageio.get_writer(f'{prefix}.mp4', fps=25, codec='libx264',
                                macro_block_size=1) as w:
            for f in frames:
                w.append_data(imageio.imread(f))
        print(f'Video saved: {prefix}.mp4')
    except Exception as e:
        print(f'Could not write video ({e}). Frames are saved as PNGs.')


if __name__ == '__main__':
    main()
