import numpy as np
from matplotlib.path import Path
from scipy.interpolate import RectBivariateSpline


def compute_affine(src_tri, dst_tri):
    """Compute 2x3 affine matrix A mapping src_tri -> dst_tri.
    src_tri, dst_tri: (3,2) arrays [[x0,y0],[x1,y1],[x2,y2]].
    Returns A (2,3) such that dst = A @ [x, y, 1]^T.
    """
    src = np.asarray(src_tri, dtype=np.float64)
    dst = np.asarray(dst_tri, dtype=np.float64)
    X = np.vstack([src.T, np.ones((1, 3))])
    U = dst.T
    A = U @ np.linalg.inv(X)
    return A


def _make_splines(img):
    """Return list of RectBivariateSpline, one per channel."""
    img = np.asarray(img, dtype=np.float64)
    H, W = img.shape[:2]
    rows = np.arange(H, dtype=np.float64)
    cols = np.arange(W, dtype=np.float64)
    if img.ndim == 2:
        return [RectBivariateSpline(rows, cols, img)]
    return [
        RectBivariateSpline(rows, cols, img[..., c])
        for c in range(img.shape[2])
    ]


def morph(img1, img2, img1_pts, img2_pts, tri, warp_frac, dissolve_frac):
    """Produce a morphed image between img1 and img2.

    img1, img2: (H,W,C) float64, same size.
    img1_pts, img2_pts: (N,2) corresponding points (x,y).
    tri: (M,3) triangle indices into point arrays.
    warp_frac: float 0..1 shape interpolation.
    dissolve_frac: float 0..1 colour interpolation.
    Returns morphed (H,W,C) float64.
    """
    img1 = np.asarray(img1, dtype=np.float64)
    img2 = np.asarray(img2, dtype=np.float64)
    pts1 = np.asarray(img1_pts, dtype=np.float64)
    pts2 = np.asarray(img2_pts, dtype=np.float64)
    tri = np.asarray(tri, dtype=np.int32)

    H, W = img1.shape[:2]
    nch = 1 if img1.ndim == 2 else img1.shape[2]
    out = np.zeros((H, W, nch), dtype=np.float64)

    inter_pts = (1.0 - warp_frac) * pts1 + warp_frac * pts2

    sp1 = _make_splines(img1)
    sp2 = _make_splines(img2)

    for tri_idx in tri:
        t_inter = inter_pts[tri_idx]
        t1 = pts1[tri_idx]
        t2 = pts2[tri_idx]

        try:
            A_inv1 = compute_affine(t_inter, t1)
            A_inv2 = compute_affine(t_inter, t2)
        except np.linalg.LinAlgError:
            continue  # skip degenerate triangle

        min_x = max(int(np.floor(t_inter[:, 0].min())), 0)
        max_x = min(int(np.ceil(t_inter[:, 0].max())), W - 1)
        min_y = max(int(np.floor(t_inter[:, 1].min())), 0)
        max_y = min(int(np.ceil(t_inter[:, 1].max())), H - 1)
        if max_x < min_x or max_y < min_y:
            continue

        xs = np.arange(min_x, max_x + 1)
        ys = np.arange(min_y, max_y + 1)
        Xg, Yg = np.meshgrid(xs, ys)
        pts_xy = np.column_stack([Xg.ravel(), Yg.ravel()])

        path = Path(t_inter)
        inside = path.contains_points(pts_xy)
        if not inside.any():
            continue
        sel = pts_xy[inside]
        sel_x = sel[:, 0].astype(np.float64)
        sel_y = sel[:, 1].astype(np.float64)

        ones = np.ones(sel.shape[0], dtype=np.float64)
        hom = np.vstack([sel_x, sel_y, ones])

        m1 = (A_inv1 @ hom).T
        m2 = (A_inv2 @ hom).T

        x1 = np.clip(m1[:, 0], 0, W - 1)
        y1 = np.clip(m1[:, 1], 0, H - 1)
        x2 = np.clip(m2[:, 0], 0, W - 1)
        y2 = np.clip(m2[:, 1], 0, H - 1)

        r = sel_y.astype(int)
        c = sel_x.astype(int)
        for ch in range(nch):
            v1 = sp1[ch].ev(y1, x1)
            v2 = sp2[ch].ev(y2, x2)
            out[r, c, ch] = (1.0 - dissolve_frac) * v1 + dissolve_frac * v2

    if nch == 1:
        return out[..., 0]
    return out
