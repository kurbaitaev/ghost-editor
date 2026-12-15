#!/usr/bin/env python3
"""Turn a generated element (object on chroma green) into a collage sticker: keyed, despilled, warm-toned B&W with a
light newspaper dot screen, and a thick torn-ish sticker edge (cream white or red offset, as in the reference reels).

    key_sticker.py IN.png OUT.png [--edge cream|red|none] [--edge-px 14] [--crop 0.06] [--width 900] [--dots 0.22] [--seed 3]
Writes OUT.png (RGBA, trimmed to the sticker) and OUT.png.json (size, edge, source).
"""
import argparse, json, os
import cv2
import numpy as np

EDGE = {"cream": (232, 240, 245), "red": (45, 73, 228)}     # BGR: cream #F5F0E8, red #E4492D


def key_green(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    h, s, v = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2] / 255
    green = (h > 75) & (h < 170) & (s > 0.28) & (v > 0.25)
    a = 1 - green.astype(np.float32)
    a = cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats((a > 0.5).astype(np.uint8))      # drop specks
    keep = np.zeros_like(a)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] > 0.004 * a.size:
            keep[lab == i] = 1
    a = cv2.GaussianBlur(keep, (0, 0), 0.8)
    # despill: pull green toward the average of red/blue on the edge pixels
    b, g, r = [img[..., k].astype(np.float32) for k in range(3)]
    g2 = np.minimum(g, (r + b) / 2 + 6)
    img = np.dstack([b, g2, r]).clip(0, 255).astype(np.uint8)
    return img, a


def tone(img, a, dots, rng):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    m = a > 0.5
    lo, hi = np.percentile(g[m], 1), np.percentile(g[m], 99.5)
    g = np.clip((g - lo) / max(1e-3, hi - lo), 0, 1)
    paper, ink = np.array([214, 226, 236], np.float32), np.array([30, 32, 36], np.float32)       # warm paper / ink, BGR
    rgb = ink + (paper - ink) * g[..., None]
    if dots > 0:                                                    # a light rotated dot screen, multiplied in
        H, W = g.shape
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        u, v = (xx + yy) * 0.7071 / 5.0, (yy - xx) * 0.7071 / 5.0
        d = np.hypot(u - np.round(u), v - np.round(v))
        rr = np.sqrt(np.clip(1 - g, 0, 1) / np.pi) * 1.05
        screen = (d < rr).astype(np.float32)
        screen = cv2.GaussianBlur(screen, (0, 0), 0.6)
        rgb = rgb * (1 - dots * screen[..., None]) + ink * (dots * screen[..., None])
    rgb += rng.normal(0, 3, rgb.shape).astype(np.float32)          # print grain
    return rgb.clip(0, 255)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--edge", default="cream", choices=["cream", "red", "none"]); ap.add_argument("--edge-px", type=int, default=14)
    ap.add_argument("--crop", type=float, default=0.0); ap.add_argument("--width", type=int, default=900)
    ap.add_argument("--dots", type=float, default=0.22); ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--keep-tone", action="store_true", help="keep the original greys (engraving cards)")
    a = ap.parse_args()
    img = cv2.imread(a.src, cv2.IMREAD_COLOR)
    if a.crop:
        h, w = img.shape[:2]; c = int(min(h, w) * a.crop)
        img = img[c:h - c, c:w - c]
    img, al = key_green(img)
    ys, xs = np.where(al > 0.5)
    pad = a.edge_px * 3
    y0, y1, x0, x1 = max(0, ys.min() - pad), min(img.shape[0], ys.max() + pad), max(0, xs.min() - pad), min(img.shape[1], xs.max() + pad)
    img, al = img[y0:y1, x0:x1], al[y0:y1, x0:x1]
    img = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_REPLICATE); al = cv2.copyMakeBorder(al, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    s = a.width / img.shape[1]
    img = cv2.resize(img, (a.width, int(img.shape[0] * s)), interpolation=cv2.INTER_AREA)
    al = cv2.resize(al, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_AREA)
    rng = np.random.default_rng(a.seed)
    rgb = img.astype(np.float32) if a.keep_tone else tone(img, al, a.dots, rng)
    if a.edge != "none":
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * a.edge_px + 1, 2 * a.edge_px + 1))
        outer = cv2.dilate((al > 0.5).astype(np.uint8), k).astype(np.float32)
        wob = cv2.resize(rng.uniform(-1, 1, (max(2, outer.shape[0] // 40), max(2, outer.shape[1] // 40))).astype(np.float32), (outer.shape[1], outer.shape[0]), interpolation=cv2.INTER_CUBIC)
        outer = np.clip(cv2.GaussianBlur(outer, (0, 0), a.edge_px * 0.35) * 2.2 - 0.6 + wob * 0.25, 0, 1)
        outer = np.maximum(outer, al)
        col = np.array(EDGE[a.edge], np.float32)
        rgb = col * (1 - al[..., None]) + rgb * al[..., None]
        al = outer
    out = np.dstack([rgb.clip(0, 255), (al * 255).clip(0, 255)]).astype(np.uint8)
    cv2.imwrite(a.out, out)
    json.dump({"src": os.path.abspath(a.src), "edge": a.edge, "size": [out.shape[1], out.shape[0]], "kind": "ai",
               "source": "Gemini gemini-3-pro-image-preview (prompt in elements.json)", "licence": "AI-generated (Google Gemini terms)"},
              open(a.out + ".json", "w"), indent=1)
    print(f"{a.out}: {out.shape[1]}x{out.shape[0]} edge={a.edge}")


if __name__ == "__main__":
    main()
