#!/usr/bin/env python3
"""Credit 2 (5%): Morph in polar coordinates.

Converts both images to polar coordinates centred on the face centroid,
performs morphing in polar space, then converts back to Cartesian.

Usage:
    python bonus_polar.py img1 img2 pts1.txt pts2.txt
"""
import sys
import numpy as np
from skimage import io, img_as_ubyte
from skimage.transform import resize as sk_resize
from scipy.spatial import Delaunay
from scipy.interpolate import RectBivariateSpline

from morph import morph
from morph_demo import load_points, rescale_points, add_border_points


def to_polar(img, cx, cy):
    """Convert Cartesian image to polar (r, theta) image."""
    H, W = img.shape[:2]
    max_r = np.sqrt(max(cx, W - cx)**2 + max(cy, H - cy)**2)
    Nr = int(max_r)
    Nt = max(H, W)

    r_vals = np.linspace(0, max_r, Nr)
    t_vals = np.linspace(0, 2 * np.pi, Nt, endpoint=False)
    R, T = np.meshgrid(r_vals, t_vals)
    Xp = cx + R * np.cos(T)
    Yp = cy + R * np.sin(T)

    rows = np.arange(H, dtype=np.float64)
    cols = np.arange(W, dtype=np.float64)

    nch = 1 if img.ndim == 2 else img.shape[2]
    polar = np.zeros((Nt, Nr, nch), dtype=np.float64)

    for c in range(nch):
        ch = img[..., c] if img.ndim == 3 else img
        sp = RectBivariateSpline(rows, cols, ch.astype(np.float64))
        polar[..., c] = sp.ev(Yp, Xp)

    return polar, max_r, Nr, Nt


def from_polar(polar_img, cx, cy, H, W, max_r):
    """Convert polar image back to Cartesian."""
    Nt, Nr = polar_img.shape[:2]
    nch = 1 if polar_img.ndim == 2 else polar_img.shape[2]

    r_vals = np.arange(Nr, dtype=np.float64)
    t_vals = np.arange(Nt, dtype=np.float64)

    out = np.zeros((H, W, nch), dtype=np.float64)
    Yc, Xc = np.mgrid[0:H, 0:W]
    R = np.sqrt((Xc - cx)**2 + (Yc - cy)**2)
    T = np.arctan2(Yc - cy, Xc - cx)
    T[T < 0] += 2 * np.pi

    R_idx = R / max_r * (Nr - 1)
    T_idx = T / (2 * np.pi) * Nt

    for c in range(nch):
        ch = polar_img[..., c] if polar_img.ndim == 3 else polar_img
        sp = RectBivariateSpline(t_vals, r_vals, ch.astype(np.float64))
        out[..., c] = sp.ev(T_idx.ravel(), R_idx.ravel()).reshape(H, W)

    return out


def pts_to_polar(pts, cx, cy, max_r, Nr, Nt):
    """Convert (x,y) points to polar (r_idx, t_idx) as (x,y) in polar image."""
    dx = pts[:, 0] - cx
    dy = pts[:, 1] - cy
    r = np.sqrt(dx**2 + dy**2)
    t = np.arctan2(dy, dx)
    t[t < 0] += 2 * np.pi
    r_idx = r / max_r * (Nr - 1)
    t_idx = t / (2 * np.pi) * Nt
    return np.column_stack([r_idx, t_idx])  # x=r_idx, y=t_idx


def main():
    if len(sys.argv) < 5:
        print(__doc__); sys.exit(1)

    raw1 = io.imread(sys.argv[1])
    raw2 = io.imread(sys.argv[2])
    pts1_raw = load_points(sys.argv[3])
    pts2_raw = load_points(sys.argv[4])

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

    # Centroid of all face points (average of both sets)
    cx = 0.25 * (pts1[:, 0].sum() + pts2[:, 0].sum()) / max(1, len(pts1))
    cy = 0.25 * (pts1[:, 1].sum() + pts2[:, 1].sum()) / max(1, len(pts1))
    # Use mean centroid
    cx = 0.5 * (pts1[:, 0].mean() + pts2[:, 0].mean())
    cy = 0.5 * (pts1[:, 1].mean() + pts2[:, 1].mean())

    print(f'Polar centre: ({cx:.1f}, {cy:.1f})')

    # Convert to polar
    polar1, max_r, Nr, Nt = to_polar(img1, cx, cy)
    polar2, _, _, _ = to_polar(img2, cx, cy)

    # Convert points to polar space
    pts1_pol = pts_to_polar(pts1, cx, cy, max_r, Nr, Nt)
    pts2_pol = pts_to_polar(pts2, cx, cy, max_r, Nr, Nt)

    # Add border points in polar image space
    pts1_pol = add_border_points(pts1_pol, Nt, Nr)
    pts2_pol = add_border_points(pts2_pol, Nt, Nr)

    # Triangulate in polar
    mean_pol = 0.5 * (pts1_pol + pts2_pol)
    tri = Delaunay(mean_pol).simplices
    print(f'Polar triangulation: {len(tri)} triangles')

    # Generate frames
    n = 20
    try:
        import imageio
        writer = imageio.get_writer('polar_morph.mp4', fps=15, codec='libx264',
                                     macro_block_size=1)
        for i in range(n):
            t = i / max(1, n - 1)
            polar_out = morph(polar1, polar2, pts1_pol, pts2_pol, tri, t, t)
            cart_out = from_polar(polar_out, cx, cy, H, W, max_r)
            frame = img_as_ubyte(np.clip(cart_out / 255.0, 0, 1))
            writer.append_data(frame)
            print(f'  Frame {i+1}/{n}')
            if i == n // 2:
                io.imsave('polar_morph_mid.png', frame)
        writer.close()
        print('Video saved: polar_morph.mp4')
    except Exception as e:
        print(f'Video error: {e}')

    # Also generate standard Cartesian morph at mid for comparison
    pts1c = add_border_points(rescale_points(pts1_raw, h1, w1, H, W), H, W)
    pts2c = add_border_points(rescale_points(pts2_raw, h2, w2, H, W), H, W)
    tri_c = Delaunay(0.5 * (pts1c + pts2c)).simplices
    cart_mid = morph(img1, img2, pts1c, pts2c, tri_c, 0.5, 0.5)
    io.imsave('cartesian_morph_mid.png', img_as_ubyte(np.clip(cart_mid / 255.0, 0, 1)))

    print('\nAnalysis:')
    print('In polar coordinates, radial features (like face outline) are stretched')
    print('along the r-axis, which can produce smoother transitions for circular')
    print('structures. However, straight edges (like necklines, shoulders) may')
    print('appear distorted. The polar morph tends to create a more "swirling"')
    print('transition compared to the linear interpolation in Cartesian space.')


if __name__ == '__main__':
    main()
