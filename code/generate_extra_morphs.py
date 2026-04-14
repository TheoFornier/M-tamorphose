#!/usr/bin/env python3
"""Generate 4 extra morph animations from photo/ pairs.

Pairs: (photo1, photo2), (photo3, photo4), (photo5, photo6), (photo7, photo8).
Points are auto-detected via Harris corners + nearest-neighbour matching.
"""
import os
import numpy as np
from PIL import Image
from skimage import img_as_ubyte, io
from skimage.transform import resize as sk_resize
from skimage.feature import corner_harris, corner_peaks, ORB, match_descriptors
from skimage.measure import ransac
from skimage.transform import AffineTransform
from scipy.spatial import Delaunay, cKDTree

from morph import morph
from morph_demo import add_border_points


PHOTO_DIR = 'photo'
PAIRS = [
    ('photo1.webp', 'photo2.avif'),
    ('photo3.jpg',  'photo4.jpg'),
    ('photo5.jpeg', 'photo6.jpeg'),
    ('photo7.webp', 'photo8.avif'),
]
N_FRAMES = 40
FPS = 15
N_POINTS = 35

MANUAL_POINTS = {
    1: ('photo1_points.txt', 'photo2_points.txt'),
    2: ('photo3_points.txt', 'photo4_points.txt'),
}


def load_as_float64(path):
    """Load any image format via Pillow, convert to float64 RGB numpy array."""
    im = Image.open(path).convert('RGB')
    return np.array(im, dtype=np.float64)


def load_points_file(path):
    """Load x y points from a text file."""
    pts = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 2:
                try:
                    x, y = float(parts[0]), float(parts[1])
                    pts.append([x, y])
                except ValueError:
                    continue
    return np.asarray(pts, dtype=np.float64)


def rescale_points(pts, old_h, old_w, new_h, new_w):
    """Rescale (x, y) points from original image size to resized image size."""
    pts = pts.copy()
    if old_w > 1:
        pts[:, 0] *= (new_w - 1) / (old_w - 1)
    if old_h > 1:
        pts[:, 1] *= (new_h - 1) / (old_h - 1)
    return pts


def auto_detect_points(img, n_points=35):
    """Detect Harris corner points, return (N, 2) array of (x, y)."""
    gray = img.mean(axis=2) if img.ndim == 3 else img.copy()
    gray = gray / gray.max() if gray.max() > 0 else gray
    coords = corner_peaks(
        corner_harris(gray), min_distance=15,
        threshold_rel=0.005, num_peaks=n_points
    )
    # coords are (row, col) -> (x, y)
    return coords[:, ::-1].astype(np.float64)


def match_points(pts_ref, pts_target):
    """Reorder pts_target to match pts_ref via nearest-neighbour."""
    tree = cKDTree(pts_target)
    _, idx = tree.query(pts_ref)
    return pts_target[idx]


def orb_correspondences(img1, img2, max_points=40):
    """Find more reliable correspondences using ORB + descriptor matching.

    Returns pts1, pts2 as (N, 2) arrays in (x, y) format.
    Falls back to Harris if ORB cannot find enough inliers.
    """
    gray1 = img1.mean(axis=2) / 255.0
    gray2 = img2.mean(axis=2) / 255.0

    orb1 = ORB(n_keypoints=500, fast_threshold=0.05)
    orb2 = ORB(n_keypoints=500, fast_threshold=0.05)

    orb1.detect_and_extract(gray1)
    orb2.detect_and_extract(gray2)

    if len(orb1.keypoints) < 8 or len(orb2.keypoints) < 8:
        raise ValueError('Not enough ORB keypoints')

    matches = match_descriptors(
        orb1.descriptors, orb2.descriptors,
        cross_check=True, max_ratio=0.8
    )

    if len(matches) < 8:
        raise ValueError('Not enough ORB matches')

    src = orb1.keypoints[matches[:, 0]][:, ::-1]  # (x, y)
    dst = orb2.keypoints[matches[:, 1]][:, ::-1]  # (x, y)

    # Robust affine fit to keep only geometrically consistent matches.
    model, inliers = ransac(
        (src, dst), AffineTransform,
        min_samples=3, residual_threshold=12, max_trials=200
    )

    if inliers is None or inliers.sum() < 8:
        raise ValueError('Not enough inlier ORB matches after RANSAC')

    src_in = src[inliers]
    dst_in = dst[inliers]

    # Keep a subset spread over the image.
    if len(src_in) > max_points:
        idx = np.linspace(0, len(src_in) - 1, max_points, dtype=int)
        src_in = src_in[idx]
        dst_in = dst_in[idx]

    return src_in.astype(np.float64), dst_in.astype(np.float64)


def generate_morph_pair(path1, path2, pair_idx):
    """Generate a morph video for one pair of images."""
    print(f'\n=== Pair {pair_idx}: {os.path.basename(path1)} -> {os.path.basename(path2)} ===')

    img1_raw = load_as_float64(path1)
    img2_raw = load_as_float64(path2)

    h1, w1 = img1_raw.shape[:2]
    h2, w2 = img2_raw.shape[:2]
    H = min(h1, h2)
    W = min(w1, w2)
    # Make even for libx264
    H = H if H % 2 == 0 else H - 1
    W = W if W % 2 == 0 else W - 1
    print(f'  Common size: {H}x{W}')

    img1 = sk_resize(img1_raw, (H, W), anti_aliasing=True,
                     preserve_range=True).astype(np.float64)
    img2 = sk_resize(img2_raw, (H, W), anti_aliasing=True,
                     preserve_range=True).astype(np.float64)

    # Use manual points when available, else automatic matching.
    if pair_idx in MANUAL_POINTS:
        p1_file, p2_file = MANUAL_POINTS[pair_idx]
        pts1 = load_points_file(p1_file)
        pts2 = load_points_file(p2_file)
        print(f'  Manual points loaded: {len(pts1)} and {len(pts2)}')

        if len(pts1) != len(pts2) or len(pts1) < 4:
            print('  WARNING: invalid manual points, skipping pair')
            return

        pts1 = rescale_points(pts1, h1, w1, H, W)
        pts2 = rescale_points(pts2, h2, w2, H, W)
    else:
        # Detect points with a more robust matching strategy.
        try:
            pts1, pts2 = orb_correspondences(img1, img2, max_points=N_POINTS)
            print(f'  ORB correspondences kept: {len(pts1)}')
        except Exception as e:
            print(f'  ORB fallback to Harris ({e})')
            pts1 = auto_detect_points(img1, N_POINTS)
            pts2_raw = auto_detect_points(img2, N_POINTS * 2)
            n_actual = len(pts1)
            print(f'  Harris points: {n_actual} on img1, {len(pts2_raw)} on img2')

            if n_actual < 4:
                print('  WARNING: too few points detected, skipping pair')
                return

            pts2 = match_points(pts1, pts2_raw)

    # Add border points
    pts1 = add_border_points(pts1, H, W, n_per_edge=4)
    pts2 = add_border_points(pts2, H, W, n_per_edge=4)

    # Triangulation on mean
    mean_pts = 0.5 * (pts1 + pts2)
    tri = Delaunay(mean_pts).simplices
    print(f'  Triangulation: {len(tri)} triangles from {len(mean_pts)} points')

    # Generate frames + video
    prefix = f'extra_morph_{pair_idx}'
    import imageio
    writer = imageio.get_writer(f'{prefix}.mp4', fps=FPS,
                                codec='libx264', macro_block_size=1)
    for i in range(N_FRAMES):
        t = i / max(1, N_FRAMES - 1)
        print(f'  Frame {i+1}/{N_FRAMES}  t={t:.3f}')
        out = morph(img1, img2, pts1, pts2, tri, t, t)
        frame = img_as_ubyte(np.clip(out / 255.0, 0, 1))
        writer.append_data(frame)
        # Save first, mid, last as PNG
        if i == 0 or i == N_FRAMES // 2 or i == N_FRAMES - 1:
            io.imsave(f'{prefix}_f{i:03d}.png', frame)
    writer.close()
    print(f'  Video saved: {prefix}.mp4')


def main():
    for idx, (f1, f2) in enumerate(PAIRS, start=1):
        p1 = os.path.join(PHOTO_DIR, f1)
        p2 = os.path.join(PHOTO_DIR, f2)
        generate_morph_pair(p1, p2, idx)

    print('\nAll 4 extra morph animations generated!')


if __name__ == '__main__':
    main()
