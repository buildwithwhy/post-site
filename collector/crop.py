"""Trims the Library's scans to the print itself: no backing board, no colour strip.

Most scans are cropped automatically, just inside the edge of the print.
crops.json holds rough hand-set boxes (left, top, right, bottom as fractions of
the scan) for posters that sit beside a colour strip; each side is then snapped
to the real edge and the picture straightened.
"""
import json
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BOXES = json.load(open(f"{HERE}/crops.json"))
EXACT = {"97502889"}  # box already sits on the printed panel, inside a white paper edge
EXTRA = json.load(open(f"{HERE}/trims.json")) if os.path.exists(f"{HERE}/trims.json") else {}


def auto(img):
    h, w = img.shape[:2]
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    m = max(3, w // 150)
    edge = np.concatenate([lab[:m].reshape(-1, 3), lab[-m:].reshape(-1, 3), lab[:, :m].reshape(-1, 3), lab[:, -m:].reshape(-1, 3)])
    back = np.median(edge, axis=0)
    if back[0] > 200:
        # White backing: a pale sky looks much like it, so walk in from each side
        # until nearly the whole line is print.
        soft = cv2.GaussianBlur(img, (5, 5), 0)
        lab = cv2.cvtColor(soft, cv2.COLOR_BGR2LAB).astype(np.float32)
        printed = np.linalg.norm(lab - back, axis=2) > 6
        reach = 0.09
        cols, rows = printed[h // 20:-h // 20].mean(axis=0), printed[:, w // 20:-w // 20].mean(axis=1)

        def first(line, size):
            hit = [i for i in range(int(size * reach)) if line[i] > 0.9]
            return hit[0] if hit else int(size * 0.02)

        return first(cols, w), first(rows, h), w - first(cols[::-1], w), h - first(rows[::-1], h)
    mask = (np.linalg.norm(lab - back, axis=2) > 22).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(mask)
    if n < 2:
        return 0, 0, w, h
    x, y, bw, bh, _ = stats[1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))]
    return x, y, x + bw, y + bh


def side(img, guess, lo, hi, reach):
    """Fits a straight line to one vertical edge near x = guess, between rows lo and hi."""
    g = cv2.GaussianBlur(img, (3, 3), 0).astype(np.float32)
    x0, x1 = max(1, int(guess - reach)), min(img.shape[1] - 1, int(guess + reach))
    grad = np.abs(g[:, x0 + 1:x1 + 1] - g[:, x0 - 1:x1 - 1]).sum(axis=2)
    rows = np.linspace(lo, hi, 120).astype(int)
    grad = np.array([grad[max(0, r - 3):r + 4].mean(axis=0) for r in rows])
    best = None
    n = grad.shape[1]
    for a in range(n):
        for b in range(max(0, a - 9), min(n, a + 10)):
            xs = np.linspace(a, b, len(rows)).round().astype(int)
            s = np.minimum(grad[np.arange(len(rows)), xs], 60).mean()
            if best is None or s > best[0]:
                best = (s, x0 + a, x0 + b)
    return best[1], best[2]


def crop(lccn):
    img = cv2.imread(f"{HERE}/large/{lccn}.jpg")
    h, w = img.shape[:2]
    if lccn in BOXES:
        l, t, r, b = (v * s for v, s in zip(BOXES[lccn], (w, h, w, h)))
        dy, dx = (b - t) * 0.06, (r - l) * 0.06
        reach = 3 if lccn in EXACT else 9
        L = side(img, l, t + dy, b - dy, reach)
        R = side(img, r, t + dy, b - dy, reach)
        turned = img.transpose(1, 0, 2)
        T = side(turned, t, l + dx, r - dx, reach)
        B = side(turned, b, l + dx, r - dx, reach)

        def corner(v, vert_lo, vert_hi, hz, hor_lo, hor_hi):
            # x = v0 + (v1-v0)*(y-vert_lo)/(vert_hi-vert_lo); y likewise in x
            y = (hz[0] + hz[1]) / 2
            for _ in range(5):
                x = v[0] + (v[1] - v[0]) * (y - vert_lo) / (vert_hi - vert_lo)
                y = hz[0] + (hz[1] - hz[0]) * (x - hor_lo) / (hor_hi - hor_lo)
            return x, y

        v, z = (t + dy, b - dy), (l + dx, r - dx)
        src = np.float32([corner(L, *v, T, *z), corner(R, *v, T, *z), corner(R, *v, B, *z), corner(L, *v, B, *z)])
        W, H = int(np.linalg.norm(src[1] - src[0])), int(np.linalg.norm(src[3] - src[0]))
        out = cv2.warpPerspective(img, cv2.getPerspectiveTransform(src, np.float32([[0, 0], [W, 0], [W, H], [0, H]])), (W, H), flags=cv2.INTER_CUBIC)
        c = 3
        out = out[c:-c, c:-c]
    else:
        l, t, r, b = auto(img)
        dx, dy = (r - l) * 0.013, (b - t) * 0.013
        out = img[int(t + dy):int(b - dy), int(l + dx):int(r - dx)]
    e = EXTRA.get(lccn)  # hand trims: fractions off left, top, right, bottom
    if e:
        h, w = out.shape[:2]
        out = out[int(e[1] * h):h - int(e[3] * h), int(e[0] * w):w - int(e[2] * w)]
    return out
