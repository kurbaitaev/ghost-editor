#!/usr/bin/env python3
"""Paper collage: a talking head inside a vintage paper-cutout explainer, built from a plan file.

The speaker's plate stays full screen and as shot; on the 4-6 lines that carry the argument the picture becomes ONE literal
paper-and-engraving illustration of that line, and one drawn red thread (a zigzag) runs from the first second to the last,
where it resolves. Anatomy and invariants: SYSTEM.md. The plan (collage.json in the project, example-plan.json here) carries
the words of the story; this file carries the house look and the checks.

    python3 collage.py --init  $P                      # copy example-plan.json to $P/collage.json to edit
    python3 collage.py --new   $P --from <cut dir>     # project from an approved cut (plate, voice, words, face.json)
    python3 collage.py --project $P [--plan collage.json] [--plate assets/plate.mp4]     # writes $P/index.html + build/*.json

Needs in $P (facereel layout): assets/plate.mp4 (the speaker as shot, 1080x1920), assets/voice.wav, build/words.json (edit
seconds), build/face.json (scripts/face_track.py ON THE PLATE), the plate images of the full-screen scenes (1080x1920,
tools/engraving_plate.py), assets/matte.webm for the cut-out scenes (scripts/matte.py <plate> -o assets/matte.webm
--ranges <windows of the cut-out scenes>). Fonts (PT Serif Bold from fonts/, Inter, Playfair Display) and the paper texture
are written into the project by the build.

Scene types in the plan ("scenes", in time order; times are word refs of facereel: "word", "word#2", "^word", "word-0.1", 12.5):
  plate    full screen: an engraving plate + a paper title + a red marker device ("arrows", "ring" or "path") + optional prop
  phone    full screen: a flat phone with a post (real text), a views counter that rolls, paper copies, a giant number
  circles  cut-out: the speaker's matte in the overlap of two paper circles, a label over each circle, the right one may swap
  list     cut-out: the speaker's matte on paper with a title above the head and numbered paper labels under the chin
  finale   full screen: the hook's thread climbs the engraved plate to a red flag under a yellow sun
Hook labels, key-word labels on the speaker's plate ("keywords"), snap zooms ("zooms") and hand-set caption breaks ("caption_breaks")
are plan fields too. Voice only: the build adds no music and no sound effects.

Asserts (a broken one fails the build, it never just warns): no graphic box touches the face while the speaker is on screen (snap zooms
and slaps included), nothing in the caption band (1540-1640) or off the frame, labels at y >= 210 (under the Instagram top
bar), a full-screen scene <= 5 s (this style's 3-5 s, a per-style override of facereel's 2.5 s), full-screen scenes <= 25 % of
the reel, the face on screen >= 65 % (cut-out scenes count as face), every hand-set caption break used.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(SKILL, "scripts", "lib"))
from facereel import Reel, BuildError, esc, r3, new_project, W, H  # noqa: E402
try:
    from picture import image_size  # noqa: E402  (scripts/lib/picture.py where the skill has it)
except ImportError:                 # older editions: read the size with ffprobe
    def image_size(path):
        import subprocess
        try:
            o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                "-of", "csv=p=0:s=x", path], capture_output=True, text=True, check=True).stdout.strip()
            w, h = o.split("x")[:2]
            return int(w), int(h)
        except Exception:
            return None

HOUSE = json.load(open(os.path.join(HERE, "house.json"), encoding="utf-8"))
PAL = HOUSE["palette"]
RED, YEL, BLUE, INK, PAPER = PAL["red_marker"], PAL["sun"], PAL["blue"], PAL["ink"], PAL["paper"]
STEP = 2 / 30                      # designed motion on twos (12 fps)
FULL_CAP_S = 5.0                   # this style's full-screen scene length (facereel's default is 2.5 s)
FULL_MAX_PCT = 25.0
CAP_BAND = (1540, 1640)
PRE = {"a", "an", "the", "of", "in", "on", "to", "for", "and", "or", "but", "with", "at", "by", "from", "as", "is", "are", "that", "than"}
K_PAD = (0.42, 0.24, 0.30)         # label padding in em: horizontal, top, bottom
ZZ = [(70, 1880), (210, 1770), (320, 1840), (450, 1720), (580, 1800), (720, 1700), (840, 1760), (1000, 1660)]
PATH = [(80, 1880), (440, 1700), (170, 1500), (580, 1330), (300, 1150), (660, 990), (420, 840), (524, 672)]
FONT = os.path.join(HERE, "fonts", "PT_Serif-Bold.ttf")


def q(t):
    """snap to the 12 fps step grid"""
    return round(round(t / STEP) * STEP, 3)


def torn_poly(seed, n=10, amp=3.2):
    """a torn-paper clip-path polygon (percent coords), seeded so every render worker draws the same edge"""
    r = random.Random(seed)
    top = [(100 * i / n, r.uniform(0, amp)) for i in range(n + 1)]
    right = [(100 - r.uniform(0, amp * 0.6), 100 * i / 4) for i in range(1, 4)]
    bot = [(100 * (n - i) / n, 100 - r.uniform(0, amp)) for i in range(n + 1)]
    left = [(r.uniform(0, amp * 0.6), 100 * (4 - i) / 4) for i in range(1, 4)]
    return "polygon(" + ", ".join(f"{x:.1f}% {y:.1f}%" for x, y in top + right + bot + left) + ")"


def text_w(text, size):
    """PT Serif Bold advance estimate: caps ~0.74 em, lower case ~0.56 em, digits 0.6, spaces 0.28"""
    return size * sum(0.28 if c == " " else 0.74 if c.isupper() else 0.6 if c.isdigit() else 0.56 for c in text)


def arrow_path(pts, head=34):
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    L = math.hypot(x2 - x1, y2 - y1) or 1.0
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    d = "M " + " L ".join(f"{x:.0f} {y:.0f}" for x, y in pts)
    return (d + f" M {x2 - head * ux + head * 0.6 * uy:.0f} {y2 - head * uy - head * 0.6 * ux:.0f} L {x2:.0f} {y2:.0f} "
            f"L {x2 - head * ux - head * 0.6 * uy:.0f} {y2 - head * uy + head * 0.6 * ux:.0f}")


def paper_png(path, size=480, seed=5):
    """a seeded warm-white fibre noise tile (grey PNG) for multiply-blended paper texture: nothing binary ships"""
    import struct
    import zlib
    rnd = random.Random(seed)
    rows = b"".join(b"\x00" + bytes(max(0, min(255, int(236 + rnd.gauss(0, 9)))) for _ in range(size)) for _ in range(size))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 0, 0, 0, 0)) +
                           chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


class Collage(Reel):
    def __init__(self, project, plan, plate=None, **kw):
        super().__init__(project, plate=plate, music=None, **kw)
        self.plan = plan
        self.n = 0
        self.scenes, self.texts, self.zooms, self.caps, self.body, self.gboxes = [], [], [], [], [], []
        self.cap_used, self.phones, self.track = set(), [], 30
        self.pivot = self.face_mid()
        self.matte = plan.get("matte", "assets/matte.webm")
        self.js('const stepE = (n, base) => { const f = gsap.parseEase(base || "none"); return (p) => Math.floor(f(p) * n + 1e-6) / n; };')

    # ------------------------------------------------------------ face under a snap zoom
    def xf(self, t, box):
        for a, b, s in self.zooms:
            if a <= t <= b:
                px, py = self.pivot
                return [px + (box[0] - px) * s, py + (box[1] - py) * s, px + (box[2] - px) * s, py + (box[3] - py) * s]
        return box

    # ------------------------------------------------------------ motion helpers (designed motion on twos)
    def stepped(self, sel, frm, to, at, dur, n, base="power2.out"):
        self.st(sel, frm, 0)
        self.based.add(sel)
        self.js(f'tl.fromTo("{sel}", {json.dumps(frm)}, Object.assign({json.dumps(to)}, {{duration: {dur:.3f}, ease: stepE({n}, "{base}"), '
                f'immediateRender: false}}), {q(at):.3f});')

    def show(self, sel, at, until=None):
        self.st(sel, {"autoAlpha": 0}, 0)
        self.based.add(sel)
        self.st(sel, {"autoAlpha": 1}, q(at))
        if until:
            self.st(sel, {"autoAlpha": 0}, q(until))

    def slap(self, sid, at, rot=0.0, frm_scale=1.1):
        self.stepped(f"#{sid}", {"autoAlpha": 0, "scale": frm_scale, "rotation": rot + 4}, {"autoAlpha": 1, "scale": 1, "rotation": rot},
                     at, 0.2, 3, "power3.in")

    def draw(self, sel, at, dur=0.45, n=6):
        self.stepped(sel, {"strokeDashoffset": 1000}, {"strokeDashoffset": 0}, at, dur, n, "power1.inOut")

    def cut(self, sid, a, b):
        """hard cut in at a, out at b"""
        if a <= 0.001:
            self.st(f"#{sid}", {"autoAlpha": 1}, 0)
            self.based.add(f"#{sid}")
        else:
            self.ft(f"#{sid}", {"autoAlpha": 0}, {"autoAlpha": 1, "duration": 0.001}, a)
        if b < self.T - 0.05:
            self.tween(f"#{sid}", {"autoAlpha": 1}, {"autoAlpha": 0, "duration": 0.001}, b)

    # ------------------------------------------------------------ guards
    def gbox(self, gid, x, y, w, h, kind, a, b, rot=0.0, grow=1.0, drot=0.0):
        """a graphic's box at its most spread pose (rotated, slapped in): the caption band and the frame edge are checked
        here; on the speaker's plate and in cut-out scenes it must also stay clear of the face for [a, b]"""
        r = math.radians(abs(rot) + drot)
        bw, bh = (w * math.cos(r) + h * math.sin(r)) * grow, (w * math.sin(r) + h * math.cos(r)) * grow
        cx, cy = x + w / 2, y + h / 2
        x0, y0, x1, y1 = cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2
        if not (y1 < CAP_BAND[0] or y0 > CAP_BAND[1]):
            raise BuildError(f"{gid} sits in the caption band: y {y0:.0f}-{y1:.0f} (keep labels above {CAP_BAND[0]} or below {CAP_BAND[1]})")
        if x0 < -2 or x1 > W + 2:
            raise BuildError(f"{gid} runs off the frame: x {x0:.0f}-{x1:.0f}")
        if y < 205:
            raise BuildError(f"{gid} sits under the Instagram top bar: y {y:.0f} (labels at y >= 210)")
        if kind != "full":
            self.guard(gid, (x0, y0, x1 - x0, y1 - y0), a, b)

    def label(self, text, x, y, size, kind, rot, kind_scene, a, b, center=False, right=None, num=None, slapped=True, seed=None, lid=None):
        """a torn label: the wrapper moves and casts the shadow, the inner box is torn by a clip-path -> (id, html)"""
        self.n += 1
        lid = lid or f"lb{self.n}"
        ph, pt, pb = K_PAD
        extra = 0.85 * size if num else 0
        while text_w(text, size) + 2 * ph * size + extra > 1000 and size > 40:
            size -= 2
        w, h = text_w(text, size) + 2 * ph * size + extra, size * 1.15 + (pt + pb) * size
        if center:
            x = round(540 - w / 2)
        if right is not None:
            x = round(right - w)
        self.gbox(lid, x, y, w, h, kind_scene, a, b, rot, 1.1 if slapped else 1.0, 4 if slapped else 0)
        self.texts.append(text)
        pre = f'<span class="num">{esc(num)}</span>' if num else ""
        pos = f"right:{W - right}px" if right is not None else f"left:{x}px"
        return lid, (f'<div id="{lid}" class="lw" style="{pos};top:{y}px;transform:rotate({rot}deg)"><div class="lb {kind}" '
                     f'style="font-size:{size}px;clip-path:{torn_poly(seed if seed is not None else sum(map(ord, lid)) % 997)}">{pre}{esc(text)}</div></div>')

    def spec_label(self, d, kind_scene, a, b, lead=0.1, default_size=80, default_y=240):
        """a label from a plan dict {text, at, x | center | right, y, size, kind, rot, num} -> html, slapped in on its word"""
        if "text" not in d or "at" not in d:
            raise BuildError(f"a label needs text and at: {d}")
        lid, html = self.label(d["text"], d.get("x", 0), d.get("y", default_y), d.get("size", default_size), d.get("kind", "paper"), d.get("rot", 0.0),
                               kind_scene, a, b, center=d.get("center", "x" not in d and "right" not in d), right=d.get("right"), num=d.get("num"))
        t = self.t(d["at"], a) - lead
        if d.get("until"):
            self.st(f"#{lid}", {"autoAlpha": 0}, q(self.t(d["until"], a)))
        self.slap(lid, t, d.get("rot", 0.0))
        return html

    # ------------------------------------------------------------ scene containers
    def scene_full(self, sid, a, b, inner, what, push=1.04, origin="50% 50%"):
        self._sid(sid)
        self.scenes.append((sid, r3(a), r3(b), "full", what))
        self.full_screen(sid, a, b, what, cap=FULL_CAP_S)
        self.body.append(f'<div id="{sid}" class="scene"><div class="cam" style="transform-origin:{origin}">{inner}</div><div class="sgrain"></div></div>')
        self.cut(sid, a, b)
        self.ft(f"#{sid} .cam", {"scale": 1.0}, {"scale": push, "duration": r3(b - a), "ease": "none"}, a)
        self.beat(sid, "full", a, b, what[:60], keys=[a + 0.3, (a + b) / 2, b - 0.1])

    def scene_cutout(self, sid, a, b, backdrop, what):
        self._sid(sid)
        if not os.path.exists(os.path.join(self.P, self.matte)):
            raise BuildError(f"the matte {self.matte} is not in {self.P} (scripts/matte.py {self.rel(self.plate_src)} -o {self.matte} "
                             f"--ranges <the cut-out windows, e.g. {a:.1f}-{b:.1f}>)")
        self.scenes.append((sid, r3(a), r3(b), "cutout", what))
        self.track += 1
        self.body.append(f'<div id="{sid}" class="scene"><div class="cam">{backdrop}</div><div class="sgrain"></div>'
                         f'<video id="{sid}_me" class="clip cutvid" src="{self.matte}" data-start="{a:.3f}" data-duration="{b - a:.3f}" '
                         f'data-media-start="{a:.3f}" data-track-index="{self.track}" muted playsinline></video></div>')
        self.cut(sid, a, b)
        self.ft(f"#{sid} .cam", {"scale": 1.0}, {"scale": 1.03, "duration": r3(b - a), "ease": "none"}, a)
        self.beat(sid, "cutout", a, b, what[:60], keys=[a + 0.3, (a + b) / 2, b - 0.1])

    def layer(self, sid, a, b, inner, what):
        """graphics over the speaker's plate (and over a cut-out scene): hook labels, key-word labels"""
        self._sid(sid)
        self.body.append(f'<div id="{sid}" class="lay">{inner}</div>')
        self.cut(sid, a, b)
        self.beat(sid, "plate", a, b, what[:60], keys=[a + 0.3, (a + b) / 2, b - 0.1])

    def _sid(self, sid):
        if re.fullmatch(r"c\d+", sid) or any(s[0] == sid for s in self.scenes):
            raise BuildError(f"scene id {sid!r}: c<n> ids belong to captions and ids must be unique")

    def snap_zoom(self, a, b, s=1.08):
        """a snap zoom on the speaker's plate (2 frames in, hold, cut back)"""
        self.zooms.append((a, b, s))
        self.js(f'tl.fromTo("#face", {{scale: 1}}, {{scale: {s}, duration: {2 / 30:.4f}, ease: "none", immediateRender: false}}, {a:.3f});')
        self.js(f'tl.fromTo("#face", {{scale: {s}}}, {{scale: 1, duration: 0.001, immediateRender: false}}, {b:.3f});')

    def prop(self, d, sid, a, b, kind_scene):
        """an engraving cut-out (png with a cream edge) slapped onto a plate scene: {src, x, y, w, rise}"""
        src = d["src"]
        if not os.path.exists(os.path.join(self.P, src)):
            raise BuildError(f"prop {src} is missing in {self.P} (tools/engraving_plate.py cutout IN OUT.png)")
        sz = image_size(os.path.join(self.P, src)) or (1, 1)
        w = d.get("w", 300)
        self.gbox(f"{sid}_prop", d.get("x", 390), d.get("y", 600), w, w * sz[1] / sz[0], kind_scene, a, b, 0, 1.1, 4)
        self.n += 1
        pid = f"pr{self.n}"
        t0 = self.t(d["at"], a) if "at" in d else a + 0.05
        self.slap(f"{pid}", t0, 0, 1.06)
        if d.get("rise"):
            self.ft(f"#{pid}w", {"y": 50}, {"y": -abs(d["rise"]), "duration": r3(b - a), "ease": "power1.in"}, a)
        return (f'<div id="{pid}w" class="rkw"><div id="{pid}" class="stk" style="left:{d.get("x", 390)}px;top:{d.get("y", 600)}px;width:{w}px">'
                f'<img class="boil" src="{src}"></div></div>')

    def plate_img(self, src, what):
        if not os.path.exists(os.path.join(self.P, src)):
            raise BuildError(f"{what}: plate image {src} is missing in {self.P} (tools/gen_elements.py plates.json OUTDIR, then "
                             f"tools/engraving_plate.py plate IN OUT.jpg: 1080x1920)")
        return f'<img class="mount" src="{src}">'

    # ------------------------------------------------------------ markers (the red device on a plate)
    def marker(self, m, sid, a, b):
        kind = m.get("kind", "arrows")
        at = self.t(m["at"], a) if "at" in m else a + 0.4
        if kind == "arrows":
            cx, cy = m.get("center", [540, 990])
            n, r0, r1 = int(m.get("count", 8)), m.get("r0", 230), m.get("r1", 430)
            out = []
            for k in range(n):
                ang = 2 * math.pi * k / n - math.pi / 2 + math.pi / n
                out.append(f'<path id="{sid}ar{k}" class="mark" d="{arrow_path([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)), (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))], 30)}" pathLength="1000"/>')
                self.draw(f"#{sid}ar{k}", at + 0.05 * k, 0.25, 3)
            return f'<svg class="ovl" viewBox="0 0 {W} {H}">{"".join(out)}</svg>'
        if kind == "ring":
            cx, cy = m.get("center", [540, 900])
            rx, ry = m.get("rx", 260), m.get("ry", 190)
            d = f"M {cx - rx} {cy} a {rx} {ry} -6 1 1 {2 * rx} 6 a {rx} {ry} -6 1 1 {-2 * rx - 12} -14"
            self.draw(f"#{sid}ring", at, 0.5, 6)
            return f'<svg class="ovl" viewBox="0 0 {W} {H}"><path id="{sid}ring" class="mark" d="{d}" pathLength="1000"/></svg>'
        if kind == "path":
            pts = [tuple(p) for p in m["points"]]
            self.draw(f"#{sid}pth", at, m.get("dur", 1.0), 10)
            return f'<svg class="ovl" viewBox="0 0 {W} {H}"><path id="{sid}pth" class="mark" d="{arrow_path(pts, 36)}" pathLength="1000"/></svg>'
        if kind == "none":
            return ""
        raise BuildError(f"marker kind {kind!r}: use arrows, ring, path or none")

    # ------------------------------------------------------------ the plan
    def hook(self):
        h = self.plan["hook"]
        end = self.t(h["until"])
        thread = self.plan.get("thread", {})
        zz = [tuple(p) for p in thread.get("hook", ZZ)]
        self.gbox("hook-thread", min(p[0] for p in zz), min(p[1] for p in zz), max(p[0] for p in zz) - min(p[0] for p in zz),
                  max(p[1] for p in zz) - min(p[1] for p in zz), "plate", 0, end)
        # the challenge is in the markup with no tween: it reads on the first frame
        _, a_html = self.label(h["label"], 0, h.get("label_y", 210), h.get("label_size", 86), "paper", -1.5, "plate", 0, end, center=True, slapped=False, seed=7, lid="hk1")
        _, b_html = self.label(h["promise"], 0, h.get("promise_y", 344), h.get("promise_size", 60), "yellow", 0, "plate", 0, end, center=True, slapped=False, seed=9, lid="hk2")
        d = arrow_path(zz)
        self.layer("h0", 0.0, end,
                   f'{a_html}{b_html}<svg class="ovl" viewBox="0 0 {W} {H}"><defs><mask id="m0"><path id="zz0" class="rmask" d="{d}" pathLength="1000"/></mask></defs>'
                   f'<path class="rdash" d="{d}" mask="url(#m0)"/></svg>', "hook on the speaker's plate: challenge on a paper label, promise on a yellow one, the red thread")
        self.draw("#zz0", 0.25, 1.6, 12)
        self.stepped("#hk2", {"autoAlpha": 0, "scale": 1.08}, {"autoAlpha": 1, "scale": 1}, h.get("promise_at", 0.6) if isinstance(h.get("promise_at", 0.6), (int, float)) else self.t(h["promise_at"]), 0.2, 3, "power3.in")
        self.nocap = [(0.0, self.t(h.get("captions_from", h["until"])) - 0.03)]

    def keywords(self):
        for i, k in enumerate(self.plan.get("keywords", [])):
            a, b = self.t(k["from"]), self.t(k["to"])
            inner = "".join(self.spec_label(it, "plate", a, b, default_size=80, default_y=230) for it in k["items"])
            self.layer(k.get("id", f"kw{i}"), a, b, inner, "key-word label(s) over the top of the speaker's plate")

    def s_plate(self, s):
        a, b = self.t(s["from"]), self.t(s["to"])
        sid = s["id"]
        inner = self.plate_img(s["plate"], sid)
        if s.get("prop"):
            inner += self.prop(s["prop"], sid, a, b, "full")
        inner += self.marker(s.get("marker", {"kind": "none"}), sid, a, b)
        if s.get("title"):
            inner += self.spec_label(dict({"center": True, "y": 240, "size": 116}, **s["title"]), "full", a, b, lead=0.0)
        inner += "".join(self.spec_label(it, "full", a, b) for it in s.get("labels", []))
        self.scene_full(sid, a, b, inner, s.get("what", f"full screen: an engraving plate, {s.get('title', {}).get('text', '')}"), s.get("push", 1.04))

    def s_phone(self, s):
        a, b = self.t(s["from"]), self.t(s["to"])
        sid = s["id"]
        post = s["post"]
        cps = [(40, 300, -8), (810, 260, 7), (40, 700, 6), (810, 640, -7), (40, 1060, -5), (810, 1020, 8), (425, 60, 4)]
        copies = "".join(f'<div class="copy" id="{sid}cp{k}" style="transform:rotate({r}deg)"><i></i><b></b><b></b><b class="s"></b></div>' for k, (_, _, r) in enumerate(cps))
        rows = "".join(f'<div class="prow"><span>{k + 1}</span><i style="width:{(330, 280, 360, 250)[k]}px"></i></div>' for k in range(4))
        eye = ('<svg viewBox="0 0 48 30" class="eye"><path d="M2 15 Q24 -6 46 15 Q24 36 2 15 Z" fill="none" stroke="#161514" stroke-width="3.5"/>'
               '<circle cx="24" cy="15" r="6.5" fill="#161514"/></svg>')
        big = s.get("big")
        inner = (f'<div class="papr" style="top:0;height:1920px"></div><div class="vign"></div>{copies}'
                 f'<div id="{sid}ph" class="phone"><div class="notch"></div><div class="scr"><div class="phead"><i></i><div><b></b><b class="s"></b></div></div>'
                 f'<div class="ptext">{esc(post)}</div><div class="pviews">{eye}<span id="{sid}vc">{s.get("views_from", 3000):,}</span></div>{rows}</div></div>')
        self.texts.append(post)
        if big:
            inner += f'<div id="{sid}big" class="big4">{esc(big["text"])}</div>'
            self.texts.append(big["text"])
        if s.get("tag"):
            inner += self.spec_label(dict({"right": 1040, "y": 1290, "size": 64, "kind": "black", "rot": -2}, **s["tag"]), "full", a, b, lead=-0.2)
        self.scene_full(sid, a, b, inner, s.get("what", "full screen: a phone shows the post, the views roll up, paper copies spread"))
        self.slap(f"{sid}ph", a + 0.04, -3, 1.06)
        spread = self.t(s["views_at"], a) if "views_at" in s else a + 0.8
        for k, (x, y, r) in enumerate(cps):
            t = spread - 0.05 + 0.06 * k
            self.stepped(f"#{sid}cp{k}", {"autoAlpha": 1, "x": 0, "y": 0, "scale": 0.5}, {"autoAlpha": 1, "x": x - 430, "y": y - 700, "scale": 1}, t, 0.33, 4, "power3.out")
            self.show(f"#{sid}cp{k}", t)
        if big:
            self.stepped(f"#{sid}big", {"autoAlpha": 0, "scale": 1.8, "rotation": -14}, {"autoAlpha": 1, "scale": 1, "rotation": -6}, self.t(big["at"], a) - 0.12, 0.2, 3, "power4.in")
        self.phones.append((f"{sid}vc", spread - 0.15, spread + 1.25, s.get("views_from", 3000), s.get("views_to", 2400000)))

    def s_circles(self, s):
        a, b = self.t(s["from"]), self.t(s["to"])
        sid = s["id"]
        col = {"blue": BLUE, "yellow": YEL}
        left, right = s["left"], s["right"]
        back = (f'<div class="papr" style="top:0;height:1920px"></div><div id="{sid}ca" class="pcirc" style="left:-70px;top:470px;background:{col[left.get("color", "blue")]}"></div>'
                f'<div id="{sid}cb" class="pcirc" style="left:390px;top:470px;background:{col[right.get("color", "yellow")]}"></div>')
        self.scene_cutout(sid, a, b, back, "the speaker's cut-out (colour as shot) on cream paper in the overlap of two paper circles")
        self.stepped(f"#{sid}ca", {"x": -420}, {"x": 0}, a + 0.02, 0.42, 5, "power3.out")
        self.stepped(f"#{sid}cb", {"x": 420}, {"x": 0}, a + 0.02, 0.42, 5, "power3.out")
        items = self.spec_label(dict({"x": 50, "y": 300, "kind": "black", "rot": -3}, **left), "cutout", a, b, lead=0.15)
        items += self.spec_label(dict({"right": 1040, "y": 300, "kind": "black", "rot": 2}, **right), "cutout", a, b, lead=0.25)
        if s.get("swap"):
            sw = s["swap"]
            lid_before = f"lb{self.n}"          # the right label: hidden when the swap lands
            self.st(f"#{lid_before}", {"autoAlpha": 0}, q(self.t(sw["at"], a) - 0.2))
            items += self.spec_label(dict({"right": 1040, "y": 300, "kind": "black", "rot": 2}, **sw), "cutout", a, b, lead=0.2)
        self.layer(sid + "f", a, b, items, "labels in front of the speaker on the two circles")

    def s_list(self, s):
        a, b = self.t(s["from"]), self.t(s["to"])
        sid = s["id"]
        self.scene_cutout(sid, a, b, '<div class="papr" style="top:0;height:1920px"></div><div class="vign"></div>',
                          "the speaker's cut-out (colour as shot) on cream paper with a title above and numbered labels under the chin")
        js, gap = 48, 22
        items = s["items"]
        half = (len(items) + 1) // 2
        rows = [items[:half], items[half:]]
        out = ""
        if s.get("title"):
            out += self.spec_label(dict({"center": True, "y": 300, "size": 58, "kind": "black", "rot": -1.5}, **s["title"]), "cutout", a, b, lead=0.2)
        k = 0
        for y, row in zip((s.get("rows_y", [1150, 1272])), rows):
            ws = [text_w(it["text"], js) + 2 * K_PAD[0] * js + 0.85 * js for it in row]
            x = 540 - (sum(ws) + gap * (len(row) - 1)) / 2
            for it, w in zip(row, ws):
                k += 1
                out += self.spec_label(dict({"x": round(x), "y": y, "size": js, "kind": "paper", "rot": (-2, 1.5, -1.5, 2, -2)[k % 5], "num": str(k)}, **it), "cutout", a, b, lead=0.1)
                x += w + gap
        if s.get("foot"):
            out += self.spec_label(dict({"center": True, "y": 1404, "size": 58, "kind": "paper", "rot": -2, "num": "+"}, **s["foot"]), "cutout", a, b, lead=0.25)
        self.layer(sid + "f", a, b, out, "the title and the numbered labels in front of the speaker")

    def s_finale(self, s):
        a, b = self.t(s["from"]), self.t(s["to"])
        sid = s["id"]
        thread = self.plan.get("thread", {})
        pts = [tuple(p) for p in thread.get("finale", PATH)]
        sx, sy = pts[-1]
        d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
        inner = (self.plate_img(s["plate"], sid) +
                 f'<div id="{sid}sun" class="sun" style="left:{sx - 160}px;top:{sy - 282}px;width:320px;height:320px"></div>'
                 f'<svg class="ovl" viewBox="0 0 {W} {H}"><defs><mask id="m5"><path id="{sid}pm" class="rmask" d="{d}" pathLength="1000"/></mask></defs>'
                 f'<path class="rdash" d="{d}" mask="url(#m5)"/><g id="{sid}fl" transform="translate({sx} {sy})"><path d="M 0 0 L 0 -110" stroke="{INK}" stroke-width="7"/>'
                 f'<path d="M 2 -108 L 78 -86 L 2 -62 Z" fill="{RED}"/></g></svg>')
        for key, dflt in (("start_label", {"right": 1040, "y": 1730, "size": 56, "rot": -2}), ("summit_label", {"center": True, "y": 230, "size": 76, "rot": -1.5})):
            if s.get(key):
                inner += self.spec_label(dict(dflt, **s[key]), "full", a, b, lead=0.15 if key == "start_label" else 0.25)
        self.scene_full(sid, a, b, inner, "full screen: the hook's thread climbs the engraved plate to a red flag under a yellow sun", s.get("push", 1.06), f"{sx}px 900px")
        self.stepped(f"#{sid}sun", {"y": 120, "autoAlpha": 0}, {"y": 0, "autoAlpha": 1}, a + 0.05, 0.5, 6)
        self.draw(f"#{sid}pm", a + 0.1, s.get("climb_s", 1.8), 18)
        self.stepped(f"#{sid}fl", {"scale": 0, "transformOrigin": "0px 0px"}, {"scale": 1, "transformOrigin": "0px 0px"}, a + 0.1 + s.get("climb_s", 1.8), 0.2, 3, "back.out(2)")

    # ------------------------------------------------------------ captions (house style, lower third)
    def captions(self):
        hide = list(self.nocap)
        ws = [w for w in self.words if w["text"]]
        def hidden(t):
            return any(a - 0.05 <= t < b - 0.02 for a, b in hide)
        chunks, cur = [], []
        for i, w in enumerate(ws):
            if hidden(w["s"]):
                if cur:
                    chunks.append(cur)
                    cur = []
                continue
            cur.append(w)
            nx = ws[i + 1] if i + 1 < len(ws) else None
            n = sum(len(x["text"]) for x in cur) + len(cur) - 1
            end = w["raw"][-1] in ".,?!:;»\"" or nx is None or hidden(nx["s"]) or (nx["s"] - w["e"] > 0.35)
            if end or len(cur) >= 3 or n >= 15:
                chunks.append(cur)
                cur = []
        if cur:
            chunks.append(cur)
        ln = lambda ch: sum(len(x["text"]) for x in ch) + len(ch) - 1
        for i in range(len(chunks) - 1):
            a_, b_ = chunks[i], chunks[i + 1]
            while len(a_) > 1 and a_[-1]["text"].lower() in PRE and b_[0]["s"] - a_[-1]["e"] < 0.35 and ln(b_) + len(a_[-1]["text"]) + 1 <= 22:
                b_.insert(0, a_.pop())
        splits = {" ".join(k.lower().split()): v for k, v in self.plan.get("caption_breaks", {}).items()}
        i = 0
        while i < len(chunks):
            hit = False
            for key, parts in splits.items():
                for k in range(1, 5):
                    flat = [w for ch in chunks[i:i + k] for w in ch]
                    if i + k <= len(chunks) and " ".join(w["text"].lower() for w in flat) == key:
                        new, j = [], 0
                        for part in parts:
                            n = len(part.split())
                            new.append(flat[j:j + n])
                            j += n
                        if j != len(flat) or [" ".join(w["text"] for w in c).lower() for c in new] != [p.lower() for p in parts]:
                            raise BuildError(f"caption break {key!r} must be the same words split into lines: {parts}")
                        chunks[i:i + k] = new
                        i += len(new)
                        hit = True
                        self.cap_used.add(key)
                        break
                if hit:
                    break
            if not hit:
                i += 1
        hs = sorted(a for a, b in hide)
        html = []
        for ci, ch in enumerate(chunks):
            a = max(0.0, ch[0]["s"] - 0.04)
            nxt = chunks[ci + 1][0]["s"] - 0.04 if ci + 1 < len(chunks) else ch[-1]["e"] + 0.5
            b = min(nxt, ch[-1]["e"] + 0.45, self.T)
            b = max(min([b] + [h - 0.02 for h in hs if h > a]), a + 0.2)
            txt = " ".join(x["text"] for x in ch)
            html.append(f'<div id="c{ci}" class="cap"><div class="cd">{esc(txt)}</div></div>')
            self.st(f"#c{ci}", {"autoAlpha": 0}, 0)
            self.based.add(f"#c{ci}")
            self.tween(f"#c{ci}", {"autoAlpha": 0}, {"autoAlpha": 1, "duration": 0.001}, a)
            self.tween(f"#c{ci}", {"autoAlpha": 1}, {"autoAlpha": 0, "duration": 0.001}, b)
            self.caps.append([r3(a), r3(b), txt])
        missing = set(splits) - self.cap_used
        if missing:
            raise BuildError(f"caption breaks never used (the phrase is not in the captions as written): {sorted(missing)}")
        return "".join(html)

    # ------------------------------------------------------------ build
    def build(self):
        p = self.plan
        self.hook()
        self.keywords()
        kinds = {"plate": self.s_plate, "phone": self.s_phone, "circles": self.s_circles, "list": self.s_list, "finale": self.s_finale}
        for s in p["scenes"]:
            if s.get("type") not in kinds:
                raise BuildError(f"scene {s.get('id')}: type {s.get('type')!r} (use {', '.join(kinds)})")
            kinds[s["type"]](s)
        for z in p.get("zooms", []):
            self.snap_zoom(self.t(z["at"]) - 0.02, self.t(z["until"]) - 0.06, z.get("scale", 1.08))
        caps = self.captions()
        pct = self.metrics()["full_screen_pct"]
        if pct > FULL_MAX_PCT:
            raise BuildError(f"full-screen scenes are {pct} % of the reel (> {FULL_MAX_PCT} %): shorten or drop one")
        self._paint()
        # the speaker's plate: the last frame held for the tail; the pivot of the snap zooms is the face
        plate = self.held_plate()
        os.makedirs(os.path.join(self.P, "assets", "fonts"), exist_ok=True)
        shutil.copy(FONT, os.path.join(self.P, "assets", "fonts", "PT_Serif-Bold.ttf"))
        paper_png(os.path.join(self.P, "assets", "paper-texture.png"))
        self.grain()
        px, py = self.pivot
        body = (f'<div id="face"><video id="vw" src="{plate}" data-start="0" data-duration="{self.T:.3f}" data-media-start="0" data-track-index="0" muted playsinline></video></div>\n'
                f'{"".join(self.body)}\n{caps}\n<div id="grain"></div>\n' + "\n".join(self._audio()))
        self.write_page(self._css(px, py), body, ["Inter", "Playfair Display"])
        m = self.finish("paper-collage", {"scenes": [list(s) for s in self.scenes], "captions": self.caps, "zooms": self.zooms})
        print(f"scenes: {len(self.scenes)} | full screen {m['full_screen_pct']} % (max {FULL_MAX_PCT} %) | on-screen text: " + " | ".join(self.texts))
        return m

    def _paint(self):
        """time-driven paint: the boil of cut-outs, the grain flicker, the views counters (all functions of tl.time())"""
        counters = json.dumps([[sel, r3(a), r3(b), v0, v1] for sel, a, b, v0, v1 in self.phones])
        self.js(f"""(() => {{ const els = Array.from(document.querySelectorAll(".boil")), P = {{u: 0}}, VC = {counters};
  const off = [[0, 0], [1.2, -0.8], [-0.9, 1.0]];
  const paint = () => {{ const t = tl.time(), f = Math.floor(t * 8);
    els.forEach((e, i) => {{ const o = off[(f + i) % 3]; e.style.translate = o[0] + "px " + o[1] + "px"; }});
    document.querySelectorAll(".sgrain").forEach((g) => g.style.backgroundPosition = ((f * 37) % 480) + "px " + ((f * 91) % 480) + "px");
    VC.forEach((c) => {{ const u = Math.min(1, Math.max(0, (Math.floor(t * 12) / 12 - c[1]) / (c[2] - c[1]))), e = 1 - Math.pow(1 - u, 3);
      document.getElementById(c[0]).textContent = (Math.round((c[3] + (c[4] - c[3]) * e) / 1000) * 1000).toLocaleString("en-US"); }}); }};
  tl.fromTo(P, {{u: 0}}, {{u: 1, duration: {self.T}, ease: "none", onUpdate: paint, immediateRender: false}}, 0); paint(); }})();""")

    def _css(self, px, py):
        return f"""
@font-face {{ font-family: "PT Serif"; font-weight: 700; src: url(assets/fonts/PT_Serif-Bold.ttf); }}
#face, #face video {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; }}
#face {{ transform-origin: {px:.0f}px {py:.0f}px; z-index: 0; }}
.scene {{ position: absolute; inset: 0; opacity: 0; overflow: hidden; background: #1E1D1B; z-index: 2; }}
.scene .cam {{ position: absolute; inset: 0; }}
.cutvid {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; }}
.lay {{ position: absolute; inset: 0; opacity: 0; z-index: 3; pointer-events: none; }}
.sgrain {{ position: absolute; inset: 0; background: url(assets/grain.png); background-size: 480px; opacity: .12; mix-blend-mode: overlay; pointer-events: none; }}
#grain {{ position: absolute; inset: 0; background: url(assets/grain.png); background-size: 480px; opacity: .05; mix-blend-mode: overlay; pointer-events: none; z-index: 8; }}
.papr {{ position: absolute; left: -30px; right: -30px; background-color: {PAL["paper_bg"]}; }}
.papr::before {{ content: ""; position: absolute; inset: 0; background: url(assets/paper-texture.png) center / 480px; mix-blend-mode: multiply; opacity: .75; }}
.vign {{ position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(60,40,10,.28) 100%); }}
.mount {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; }}
.ovl {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; overflow: visible; }}
.stk {{ position: absolute; transform-origin: 50% 50%; filter: drop-shadow(0 16px 20px rgba(0,0,0,.38)); }}
.stk img {{ display: block; width: 100%; }}
.rkw {{ position: absolute; inset: 0; }}
.lw {{ position: absolute; z-index: 5; transform-origin: 50% 50%; filter: drop-shadow(0 10px 14px rgba(0,0,0,.35)); }}
.lb {{ position: relative; white-space: nowrap; line-height: 1.15; font-family: "PT Serif", serif; font-weight: 700; padding: .24em .42em .30em; }}
.lb.paper {{ background: {PAPER}; color: {INK}; }}
.lb.paper::before {{ content: ""; position: absolute; inset: 0; background: url(assets/paper-texture.png) center / 480px; mix-blend-mode: multiply; opacity: .6; }}
.lb .num {{ color: {RED}; margin-right: .3em; }}
.lb.black {{ background: {PAL["black_label"]}; color: {PAPER}; letter-spacing: .02em; }}
.lb.yellow {{ background: #F6C92B; color: {INK}; }}
.sun {{ position: absolute; border-radius: 50%; background: {YEL}; mix-blend-mode: multiply; opacity: .95; }}
.rdash {{ fill: none; stroke: {RED}; stroke-width: 12; stroke-dasharray: 28 20; stroke-linecap: round; stroke-linejoin: round; }}
.rmask {{ fill: none; stroke: #fff; stroke-width: 40; stroke-dasharray: 1000 1000; stroke-dashoffset: 1000; }}
.mark {{ fill: none; stroke: {RED}; stroke-width: 11; stroke-linecap: round; stroke-linejoin: round; stroke-dasharray: 1000 1000; stroke-dashoffset: 1000; }}
.phone {{ position: absolute; z-index: 2; left: 220px; top: 190px; width: 640px; height: 1000px; border-radius: 84px; background: #131313; transform-origin: 50% 50%;
  box-shadow: 0 0 0 16px {PAPER}, 0 34px 50px rgba(0,0,0,.42); }}
.phone .notch {{ position: absolute; left: 260px; top: 40px; width: 120px; height: 34px; border-radius: 17px; background: #131313; z-index: 2; }}
.phone .scr {{ position: absolute; inset: 22px; border-radius: 64px; background: #FBFAF6; overflow: hidden; padding: 96px 46px 0; box-sizing: border-box; }}
.phead {{ display: flex; align-items: center; gap: 22px; }}
.phead i {{ width: 86px; height: 86px; border-radius: 50%; background: #CFC9BE; }}
.phead b {{ display: block; width: 230px; height: 24px; border-radius: 12px; background: #DAD5CB; margin: 8px 0; }} .phead b.s {{ width: 150px; }}
.ptext {{ font-family: "PT Serif", serif; font-weight: 700; font-size: 58px; line-height: 1.14; color: {INK}; margin: 40px 0 22px; }}
.pviews {{ display: flex; align-items: center; gap: 16px; margin: 0 0 34px; padding-bottom: 26px; border-bottom: 3px solid #E6E1D7; }}
.pviews .eye {{ width: 60px; height: 38px; }}
.pviews span {{ font-family: Inter, sans-serif; font-weight: 800; font-size: 52px; color: {INK}; }}
.prow {{ display: flex; align-items: center; gap: 22px; margin: 0 0 26px; }}
.prow span {{ font-family: Inter, sans-serif; font-weight: 800; font-size: 46px; color: {INK}; width: 34px; }}
.prow i {{ display: block; height: 34px; border-radius: 17px; background: #DDD7CC; }}
.copy {{ position: absolute; z-index: 1; left: 430px; top: 700px; width: 230px; height: 170px; background: #FFFFFF; border-radius: 12px; padding: 18px; box-sizing: border-box; opacity: 0;
  box-shadow: 0 0 0 8px {PAPER}, 0 14px 22px rgba(0,0,0,.3); }}
.copy i {{ display: block; width: 40px; height: 40px; border-radius: 50%; background: #CFC9BE; margin-bottom: 14px; }}
.copy b {{ display: block; height: 18px; background: #E1DCD2; border-radius: 9px; margin-bottom: 12px; }} .copy b.s {{ width: 60%; }}
.big4 {{ position: absolute; z-index: 4; left: 100px; top: 936px; font-family: "Playfair Display", serif; font-weight: 900; font-size: 600px; line-height: 1.25;
  font-variant-numeric: lining-nums; font-feature-settings: "lnum" 1; color: {RED}; opacity: 0; text-shadow: 0 22px 30px rgba(0,0,0,.35); transform-origin: 50% 60%; }}
.pcirc {{ position: absolute; width: 760px; height: 760px; border-radius: 50%; mix-blend-mode: multiply; opacity: .92; }}
.cap {{ position: absolute; left: 30px; right: 30px; top: 1548px; display: flex; justify-content: center; z-index: 6; }}
.cap .cd {{ font-family: Inter, Arial, sans-serif; font-weight: 700; font-size: 56px; line-height: 1.15; color: #FFFFFF; -webkit-text-stroke: 8px #000000; paint-order: stroke fill;
  text-shadow: 2px 2px 0 #000000; text-align: center; max-width: 1000px; }}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", help="the reel project $P: assets/, build/ (builds index.html)")
    ap.add_argument("--plan", default="collage.json", help="the plan, relative to the project (default collage.json)")
    ap.add_argument("--plate", help="the plate, if it is not assets/plate.mp4")
    ap.add_argument("--init", metavar="P", help="copy example-plan.json to P/collage.json")
    ap.add_argument("--new", metavar="P", help="make project P from an approved cut (--from DIR)")
    ap.add_argument("--from", dest="src")
    a = ap.parse_args()
    if a.init:
        os.makedirs(a.init, exist_ok=True)
        shutil.copy(os.path.join(HERE, "example-plan.json"), os.path.join(a.init, "collage.json"))
        print(f"{a.init}/collage.json: edit the words (word refs must be said in the voice), then --project {a.init}")
        return
    if a.new:
        if not a.src:
            raise BuildError("--new P needs --from <approved cut dir>")
        new_project(a.new, a.src)
        return
    if not a.project:
        ap.error("--project P (or --init P / --new P --from DIR)")
    P = os.path.abspath(os.path.expanduser(a.project))
    pp = a.plan if os.path.isabs(a.plan) else os.path.join(P, a.plan)
    if not os.path.exists(pp):
        raise BuildError(f"{pp} is missing: python3 {os.path.basename(__file__)} --init {P}")
    plan = json.load(open(pp, encoding="utf-8"))
    for k in ("hook", "scenes"):
        if k not in plan:
            raise BuildError(f"the plan has no {k!r}")
    Collage(P, plan, plate=a.plate, fixes=plan.get("fixes")).build()


if __name__ == "__main__":
    main()
