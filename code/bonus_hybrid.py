#!/usr/bin/env python3
"""Credit 1 (5%): Hybrid image via metamorphosis.

Applies low-pass filter to img1, high-pass filter to img2, then morphs
between the two filtered images. Also produces a classic hybrid (no morph)
for comparison.

Usage:
    python bonus_hybrid.py img1 img2 pts1.txt pts2.txt
"""
import sys, os
import numpy as np
from skimage import io, img_as_ubyte
from skimage.transform import resize as sk_resize
from scipy.spatial import Delaunay
from scipy.ndimage import gaussian_filter

from morph import morph
from morph_demo import load_points, rescale_points, add_border_points


def low_pass(img, sigma=10):
    """Apply Gaussian blur (low-pass) per channel."""
    if img.ndim == 2:
        return gaussian_filter(img, sigma=sigma)
    out = np.zeros_like(img)
    for c in range(img.shape[2]):
        out[..., c] = gaussian_filter(img[..., c], sigma=sigma)
    return out


def high_pass(img, sigma=10):
    """High-pass = original - low-pass (centred on 128 for uint8 range)."""
    lp = low_pass(img, sigma)
    return img - lp + 128.0


def save_u8(img, fname):
    out = img_as_ubyte(np.clip(img / 255.0, 0, 1))
    io.imsave(fname, out)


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

    pts1 = add_border_points(rescale_points(pts1_raw, h1, w1, H, W), H, W)
    pts2 = add_border_points(rescale_points(pts2_raw, h2, w2, H, W), H, W)

    mean_pts = 0.5 * (pts1 + pts2)
    tri = Delaunay(mean_pts).simplices

    sigma = 10
    img1_lp = low_pass(img1, sigma)
    img2_hp = high_pass(img2, sigma)

    # Classic hybrid (no morph): simple average
    hybrid_classic = 0.5 * img1_lp + 0.5 * img2_hp
    save_u8(hybrid_classic, 'hybrid_classic.png')
    print('Saved hybrid_classic.png')

    # Hybrid via metamorphosis at t=0.5
    hybrid_morph = morph(img1_lp, img2_hp, pts1, pts2, tri, 0.5, 0.5)
    save_u8(hybrid_morph, 'hybrid_morph.png')
    print('Saved hybrid_morph.png')

    # Generate animated sequence (20 frames)
    n = 20
    try:
        import imageio
        writer = imageio.get_writer('hybrid_morph.mp4', fps=15, codec='libx264',
                                     macro_block_size=1)
        for i in range(n):
            t = i / max(1, n - 1)
            out = morph(img1_lp, img2_hp, pts1, pts2, tri, t, t)
            writer.append_data(img_as_ubyte(np.clip(out / 255.0, 0, 1)))
            print(f'  Frame {i+1}/{n}')
        writer.close()
        print('Video saved: hybrid_morph.mp4')
    except Exception as e:
        print(f'Video error: {e}')

    print('\nAnalysis:')
    print('The classic hybrid simply overlays frequencies without spatial alignment.')
    print('The metamorphosed hybrid aligns features spatially before blending,')
    print('producing sharper, more coherent transitions between low and high')
    print('frequency content, especially around facial features.')


if __name__ == '__main__':
    main()
