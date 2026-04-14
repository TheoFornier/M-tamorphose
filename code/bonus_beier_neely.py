#!/usr/bin/env python3
"""Credit 3 (10%): Beier-Neely 1992 line-based morphing.

Implements the feature-line-based morphing technique from
"Feature-Based Image Metamorphosis" (Beier & Neely, SIGGRAPH 1992).

Line segments are automatically generated from consecutive point pairs.

Usage:
    python bonus_beier_neely.py img1 img2 pts1.txt pts2.txt [n_frames]
"""
import sys
import numpy as np
from skimage import io, img_as_ubyte
from skimage.transform import resize as sk_resize
from scipy.interpolate import RectBivariateSpline

from morph_demo import load_points, rescale_points


def points_to_lines(pts):
    """Convert N points to N-1 consecutive line segments.
    Each segment is [[x0,y0],[x1,y1]].
    """
    lines = []
    for i in range(len(pts) - 1):
        lines.append([pts[i], pts[i + 1]])
    return np.array(lines, dtype=np.float64)


def beier_neely_warp(img, src_lines, dst_lines, a=0.5, b=1.5, p=0.2):
    """Warp img from dst_lines back to src_lines using Beier-Neely algorithm.

    For each pixel X in the destination, compute the corresponding
    position X' in the source image using all line pairs.

    Parameters:
        img: (H,W,C) float64 source image
        src_lines: (L,2,2) line segments in source image
        dst_lines: (L,2,2) line segments in destination image
        a, b, p: Beier-Neely control parameters
    Returns:
        warped: (H,W,C) float64
    """
    H, W = img.shape[:2]
    nch = 1 if img.ndim == 2 else img.shape[2]

    # Build splines for source image
    rows = np.arange(H, dtype=np.float64)
    cols = np.arange(W, dtype=np.float64)
    splines = []
    for c in range(nch):
        ch = img[..., c] if img.ndim == 3 else img
        splines.append(RectBivariateSpline(rows, cols, ch.astype(np.float64)))

    # All destination pixel positions
    Yg, Xg = np.mgrid[0:H, 0:W]
    X_dst = np.column_stack([Xg.ravel(), Yg.ravel()]).astype(np.float64)  # (N, 2)
    N = X_dst.shape[0]

    # Accumulate displacement
    dsum = np.zeros((N, 2), dtype=np.float64)
    wsum = np.zeros((N, 1), dtype=np.float64)

    n_lines = len(src_lines)
    for i in range(n_lines):
        # Destination line
        Pd = dst_lines[i, 0]  # (2,)
        Qd = dst_lines[i, 1]  # (2,)
        # Source line
        Ps = src_lines[i, 0]
        Qs = src_lines[i, 1]

        # Destination line vector
        d_vec = Qd - Pd
        d_len = np.linalg.norm(d_vec)
        if d_len < 1e-8:
            continue
        d_perp = np.array([-d_vec[1], d_vec[0]])  # perpendicular

        # For each pixel, compute u, v relative to dst line
        diff = X_dst - Pd[None, :]  # (N, 2)
        u = (diff @ d_vec) / (d_len * d_len)  # (N,)
        v = (diff @ d_perp) / d_len             # (N,)

        # Source line vector
        s_vec = Qs - Ps
        s_len = np.linalg.norm(s_vec)
        if s_len < 1e-8:
            continue
        s_perp = np.array([-s_vec[1], s_vec[0]])

        # Corresponding position in source
        X_src = Ps[None, :] + u[:, None] * s_vec[None, :] + (v[:, None] * s_perp[None, :]) / s_len * s_len
        # Simplified: X_src = P' + u*(Q'-P') + v*perp'/|Q'-P'|  * |Q'-P'|
        # which is    X_src = P' + u*(Q'-P') + v*perp'
        X_src = Ps[None, :] + u[:, None] * s_vec[None, :] + v[:, None] * s_perp[None, :] / s_len * s_len

        # Actually the correct formula:
        X_src = Ps[None, :] + u[:, None] * s_vec[None, :] + v[:, None] * (s_perp[None, :] / s_len)

        displacement = X_src - X_dst  # (N, 2)

        # Distance from pixel to line segment
        # dist = |v| if 0 <= u <= 1, else min dist to endpoints
        dist = np.abs(v)
        # For u < 0: dist to P
        mask_lo = u < 0
        if mask_lo.any():
            dist[mask_lo] = np.sqrt(np.sum(diff[mask_lo]**2, axis=1))
        # For u > 1: dist to Q
        mask_hi = u > 1
        if mask_hi.any():
            diff_q = X_dst[mask_hi] - Qd[None, :]
            dist[mask_hi] = np.sqrt(np.sum(diff_q**2, axis=1))

        # Weight
        weight = ((d_len ** p) / (a + dist)) ** b  # (N,)

        dsum += weight[:, None] * displacement
        wsum[:, 0] += weight

    # Final source positions
    wsum[wsum < 1e-12] = 1e-12
    X_src_final = X_dst + dsum / wsum

    # Sample from source image
    xs = np.clip(X_src_final[:, 0], 0, W - 1)
    ys = np.clip(X_src_final[:, 1], 0, H - 1)

    out = np.zeros((H, W, nch), dtype=np.float64)
    for c in range(nch):
        vals = splines[c].ev(ys, xs)
        out[..., c] = vals.reshape(H, W)

    if nch == 1:
        return out[..., 0]
    return out


def beier_neely_morph(img1, img2, lines1, lines2, warp_frac, dissolve_frac,
                      a=0.5, b=1.5, p=0.2):
    """Full Beier-Neely morph: warp both images to intermediate, then dissolve."""
    # Intermediate lines
    inter_lines = (1.0 - warp_frac) * lines1 + warp_frac * lines2

    # Warp img1 towards intermediate (inverse: from inter to img1)
    warped1 = beier_neely_warp(img1, lines1, inter_lines, a, b, p)
    # Warp img2 towards intermediate (inverse: from inter to img2)
    warped2 = beier_neely_warp(img2, lines2, inter_lines, a, b, p)

    # Dissolve
    out = (1.0 - dissolve_frac) * warped1 + dissolve_frac * warped2
    return out


def main():
    if len(sys.argv) < 5:
        print(__doc__); sys.exit(1)

    raw1 = io.imread(sys.argv[1])
    raw2 = io.imread(sys.argv[2])
    pts1_raw = load_points(sys.argv[3])
    pts2_raw = load_points(sys.argv[4])
    n_frames = int(sys.argv[5]) if len(sys.argv) >= 6 else 20

    h1, w1 = raw1.shape[:2]
    h2, w2 = raw2.shape[:2]
    H, W = min(h1, h2), min(w1, w2)

    img1 = sk_resize(raw1, (H, W), anti_aliasing=True, preserve_range=True).astype(np.float64)
    img2 = sk_resize(raw2, (H, W), anti_aliasing=True, preserve_range=True).astype(np.float64)

    # Ensure 3-channel
    if img1.ndim == 2:
        img1 = np.stack([img1]*3, axis=-1)
    if img2.ndim == 2:
        img2 = np.stack([img2]*3, axis=-1)

    pts1 = rescale_points(pts1_raw, h1, w1, H, W)
    pts2 = rescale_points(pts2_raw, h2, w2, H, W)

    # Convert points to line segments (consecutive pairs)
    lines1 = points_to_lines(pts1)
    lines2 = points_to_lines(pts2)
    print(f'Using {len(lines1)} line segments')

    # Generate frames
    try:
        import imageio
        writer = imageio.get_writer('beier_neely.mp4', fps=15, codec='libx264',
                                     macro_block_size=1)
        for i in range(n_frames):
            t = i / max(1, n_frames - 1)
            print(f'  Frame {i+1}/{n_frames}  t={t:.3f}')
            out = beier_neely_morph(img1, img2, lines1, lines2, t, t)
            frame = img_as_ubyte(np.clip(out / 255.0, 0, 1))
            writer.append_data(frame)
            if i == n_frames // 2:
                io.imsave('beier_neely_mid.png', frame)
        writer.close()
        print('Video saved: beier_neely.mp4')
    except Exception as e:
        print(f'Video error: {e}')

    print('\nThe Beier-Neely method uses feature lines instead of triangles.')
    print('Each pixel is influenced by all line pairs, weighted by distance.')
    print('This produces smoother warps but can be slower and may have')
    print('ghosting artefacts if lines are not well-placed.')


if __name__ == '__main__':
    main()
