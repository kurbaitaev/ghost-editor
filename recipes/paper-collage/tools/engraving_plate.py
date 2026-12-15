#!/usr/bin/env python3
"""Prepare Gemini engravings for the paper-collage style (border crop and cut-outs, done by hand before this tool).

    engraving_plate.py plate  IN.png OUT.jpg            crop inside a printed border (if the model drew one) and fit 1080x1920
    engraving_plate.py cutout IN.png OUT.png [--w 760]  line art on plain white -> a cut-out sticker: the outside goes
                                                         transparent (flood fill from the corners), the inside is toned to
                                                         the paper colour so the drawing stays opaque, a thin cream edge
Both write OUT.json (size, source, licence) next to the file, as broll_vision / broll_qa expect.
"""
import argparse, json, os
import cv2
import numpy as np

PAPER, CREAM = np.array([208, 231, 241], np.float32), np.array([220, 237, 244], np.float32)   # BGR #F1E7D0, #F4EDDC


def meta(out, src, size):
    json.dump({"src": os.path.abspath(src), "size": size, "kind": "ai", "source": "Gemini gemini-3-pro-image-preview",
               "licence": "AI-generated (Google Gemini terms)"}, open(out + ".json", "w"), indent=1)


def plate(src, out, W=1080, H=1920):
    im = cv2.imread(src); g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); h, w = g.shape
    col, row = (g < 120).mean(0), (g < 120).mean(1)          # border lines: dark over most of their length
    xs = [i for i in range(w) if col[i] > 0.5]; ys = [i for i in range(h) if row[i] > 0.5]
    x0 = max([x for x in xs if x < w * 0.2], default=-15) + 15; x1 = min([x for x in xs if x > w * 0.8], default=w + 15) - 15
    y0 = max([y for y in ys if y < h * 0.2], default=-15) + 15; y1 = min([y for y in ys if y > h * 0.8], default=h + 15) - 15
    im = im[max(0, y0):min(h, y1), max(0, x0):min(w, x1)]
    s = max(W / im.shape[1], H / im.shape[0]); im = cv2.resize(im, (round(im.shape[1] * s), round(im.shape[0] * s)), interpolation=cv2.INTER_AREA)
    oy, ox = (im.shape[0] - H) // 2, (im.shape[1] - W) // 2
    cv2.imwrite(out, im[oy:oy + H, ox:ox + W], [cv2.IMWRITE_JPEG_QUALITY, 92]); meta(out, src, [W, H])
    print(f"{out}: {W}x{H} (border crop x {x0}-{x1}, y {y0}-{y1})")


def cutout(src, out, width=760, edge=12):
    r = cv2.imread(src); g = cv2.cvtColor(r, cv2.COLOR_BGR2GRAY); h, w = g.shape
    ff = (g > 232).astype(np.uint8); mk = np.zeros((h + 2, w + 2), np.uint8)
    for p in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]: cv2.floodFill(ff, mk, p, 2)
    keep = cv2.morphologyEx((ff != 2).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(keep); k2 = np.zeros_like(keep)
    for i in range(1, n):
        if st[i, 4] > 0.002 * keep.size: k2[lab == i] = 1
    ys, xs = np.where(k2 > 0); pad = 3 * edge
    y0, y1, x0, x1 = max(0, ys.min() - pad), min(h, ys.max() + pad), max(0, xs.min() - pad), min(w, xs.max() + pad)
    r, k2 = r[y0:y1, x0:x1], k2[y0:y1, x0:x1]
    tone = (r.astype(np.float32) / 255.0) * PAPER
    a = cv2.GaussianBlur(k2.astype(np.float32), (0, 0), 0.8)
    e = cv2.GaussianBlur(cv2.dilate(k2, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * edge + 1, 2 * edge + 1))).astype(np.float32), (0, 0), 1.2)
    out_im = np.dstack([CREAM * (1 - a[..., None]) + tone * a[..., None], e * 255]).clip(0, 255).astype(np.uint8)
    out_im = cv2.resize(out_im, (width, round(out_im.shape[0] * width / out_im.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.imwrite(out, out_im); meta(out, src, [out_im.shape[1], out_im.shape[0]]); print(f"{out}: {out_im.shape[1]}x{out_im.shape[0]}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    p1 = sp.add_parser("plate"); p1.add_argument("src"); p1.add_argument("out")
    p2 = sp.add_parser("cutout"); p2.add_argument("src"); p2.add_argument("out"); p2.add_argument("--w", type=int, default=760)
    a = ap.parse_args()
    plate(a.src, a.out) if a.cmd == "plate" else cutout(a.src, a.out, a.w)
