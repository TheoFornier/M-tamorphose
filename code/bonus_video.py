#!/usr/bin/env python3
"""Credit 4 (5%): Video-to-video morphing.

Morphs between two synchronised image sequences (e.g. MJ vs Travolta moonwalk).
Points are detected on a few keyframes and interpolated for the rest.

Usage:
    python bonus_video.py video_dir [n_keyframes]

Expects jackson000.jpg..jackson018.jpg and travolta000..travolta018.jpg
in video_dir.
"""
import sys, os, glob
import numpy as np
from skimage import io, img_as_ubyte
from skimage.transform import resize as sk_resize
from skimage.feature import corner_harris, corner_peaks
from scipy.spatial import Delaunay

from morph import morph
from morph_demo import add_border_points


def load_seq(folder, prefix, n):
    """Load image sequence prefix000.jpg .. prefix{n-1:03d}.jpg."""
    imgs = []
    for i in range(n):
        fname = os.path.join(folder, f'{prefix}{i:03d}.jpg')
        img = io.imread(fname)
        if img.ndim == 2:
            img = np.stack([img]*3, axis=-1)
        imgs.append(img.astype(np.float64))
    return imgs


def auto_detect_points(img, n_points=30):
    """Detect corner points in a grayscale version of the image."""
    gray = img.mean(axis=2) if img.ndim == 3 else img.copy()
    gray = gray / gray.max() if gray.max() > 0 else gray
    coords = corner_peaks(corner_harris(gray), min_distance=10,
                          threshold_rel=0.01, num_peaks=n_points)
    # coords are (row, col) -> convert to (x, y)
    pts = coords[:, ::-1].astype(np.float64)
    return pts


def match_points_nearest(pts_src, pts_dst):
    """Simple nearest-neighbour matching between two point sets.
    Returns (M, 2) array of (x,y) pairs for pts_dst reordered to match pts_src.
    """
    from scipy.spatial import cKDTree
    tree = cKDTree(pts_dst)
    _, idx = tree.query(pts_src)
    return pts_dst[idx]


def interpolate_points(keyframe_pts, keyframe_indices, n_total):
    """Linearly interpolate points for all frames from keyframe data.
    keyframe_pts: dict {frame_idx: (N,2) array}
    keyframe_indices: sorted list of keyframe indices
    n_total: total number of frames
    Returns list of n_total (N,2) arrays.
    """
    all_pts = [None] * n_total
    for ki in keyframe_indices:
        all_pts[ki] = keyframe_pts[ki]

    # Interpolate between keyframes
    for i in range(n_total):
        if all_pts[i] is not None:
            continue
        # Find surrounding keyframes
        prev_k = max(k for k in keyframe_indices if k <= i) if any(k <= i for k in keyframe_indices) else keyframe_indices[0]
        next_k = min(k for k in keyframe_indices if k >= i) if any(k >= i for k in keyframe_indices) else keyframe_indices[-1]
        if prev_k == next_k:
            all_pts[i] = keyframe_pts[prev_k].copy()
        else:
            alpha = (i - prev_k) / (next_k - prev_k)
            all_pts[i] = (1 - alpha) * keyframe_pts[prev_k] + alpha * keyframe_pts[next_k]
    return all_pts


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)

    video_dir = sys.argv[1]
    n_keyframes = int(sys.argv[2]) if len(sys.argv) >= 3 else 5
    N_FRAMES = 19
    N_POINTS = 25

    print(f'Loading {N_FRAMES} frames from {video_dir}...')
    seq1 = load_seq(video_dir, 'jackson', N_FRAMES)
    seq2 = load_seq(video_dir, 'travolta', N_FRAMES)

    # Resize to common size (must be even for libx264)
    h1, w1 = seq1[0].shape[:2]
    h2, w2 = seq2[0].shape[:2]
    H = min(h1, h2)
    W = min(w1, w2)
    H = H if H % 2 == 0 else H - 1
    W = W if W % 2 == 0 else W - 1
    print(f'Common size: {H}x{W}')

    seq1 = [sk_resize(im, (H, W), anti_aliasing=True, preserve_range=True).astype(np.float64) for im in seq1]
    seq2 = [sk_resize(im, (H, W), anti_aliasing=True, preserve_range=True).astype(np.float64) for im in seq2]

    # Detect points on keyframes only
    key_indices = np.linspace(0, N_FRAMES - 1, n_keyframes, dtype=int).tolist()
    print(f'Keyframes: {key_indices}')

    # Detect points on first keyframe of seq1, then match on others
    ref_pts = auto_detect_points(seq1[key_indices[0]], N_POINTS)
    n_actual = len(ref_pts)
    print(f'Detected {n_actual} points on reference frame')

    kf_pts1 = {}
    kf_pts2 = {}
    for ki in key_indices:
        pts1_k = auto_detect_points(seq1[ki], n_actual * 2)
        pts2_k = auto_detect_points(seq2[ki], n_actual * 2)
        kf_pts1[ki] = match_points_nearest(ref_pts, pts1_k)
        kf_pts2[ki] = match_points_nearest(ref_pts, pts2_k)

    # Interpolate points for all frames
    all_pts1 = interpolate_points(kf_pts1, key_indices, N_FRAMES)
    all_pts2 = interpolate_points(kf_pts2, key_indices, N_FRAMES)

    # Add border points
    for i in range(N_FRAMES):
        all_pts1[i] = add_border_points(all_pts1[i], H, W, n_per_edge=3)
        all_pts2[i] = add_border_points(all_pts2[i], H, W, n_per_edge=3)

    # Compute single triangulation on average of first frame points
    mean0 = 0.5 * (all_pts1[0] + all_pts2[0])
    tri = Delaunay(mean0).simplices
    print(f'Triangulation: {len(tri)} triangles')

    # ---------- Generate the morphed video sequence ----------
    # Follow the temporal order of the source frames (000 → 018).
    # For each frame i, warp_frac = dissolve_frac = i / (N_FRAMES - 1),
    # so frame 000 is pure Jackson, frame 018 is pure Travolta,
    # and intermediate frames show a gradual transition.
    print(f'Generating morphed frames (000 → {N_FRAMES-1:03d})...')
    all_frames = []
    try:
        import imageio
        for i in range(N_FRAMES):
            t = i / max(1, N_FRAMES - 1)
            print(f'  Frame {i:03d}/{N_FRAMES-1:03d}  t={t:.3f}')
            out = morph(seq1[i], seq2[i], all_pts1[i], all_pts2[i],
                        tri, t, t)
            frame = img_as_ubyte(np.clip(out / 255.0, 0, 1))
            all_frames.append(frame)
            io.imsave(f'vidmorph_{i:03d}.png', frame)

        # Write video at a low fps so the transition is clearly visible
        writer = imageio.get_writer('video_morph.mp4', fps=5,
                                     codec='libx264', macro_block_size=1)
        for f in all_frames:
            writer.append_data(f)
        writer.close()
        print(f'Video saved: video_morph.mp4  ({len(all_frames)} frames @ 5 fps)')
    except Exception as e:
        print(f'Video error: {e}')


if __name__ == '__main__':
    main()
