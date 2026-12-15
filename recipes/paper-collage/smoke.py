#!/usr/bin/env python3
"""Smoke test: a synthetic project (test plate with a placeholder face, a sine-tone voice, hand-written words, a face box, plate
images, a matte) built with collage.py + example-plan.json, then hyperframes lint and one snapshot per beat.

    python3 recipes/paper-collage/smoke.py [PROJECT_DIR]        # default: ./collage-smoke (needs ffmpeg, node / npx)
    python3 recipes/paper-collage/smoke.py PROJECT_DIR --no-render      # only build index.html

Nothing in it is a real person or a real recording: the "face" is a flat skin-coloured box that face.json describes.
"""
import glob
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.abspath(os.path.join(HERE, "..", ".."))
SENTENCES = [
    "Big team, slow launch?",
    "Small teams ship faster, and here is why.",
    "A post went viral last year: only four kinds of teams will keep shipping.",
    "Number one, small teams.",
    "Because every extra person adds a line of talk, and talk is slow.",
    "Designers who can code, and engineers who can sell, beat a long chain of hand offs.",
    "Especially in startups, where everything moves in every direction at once.",
    "So today a small team does five different jobs: design, code, support, sales, and ops, and keeps learning new skills.",
    "And that path, however crooked, leads to the best result.",
    "If you stay small, you ship.",
]
FACE = dict(top=470, bottom=1110, left=340, right=770)       # what face.json says; the placeholder below is drawn inside it


def words():
    out, t = [], 0.3
    for s in SENTENCES:
        for w in s.split():
            d = 0.16 + 0.03 * len(w.strip(",.?:"))
            out.append({"word": w, "start": round(t, 3), "end": round(t + d, 3)})
            t += d + 0.04 + (0.14 if w.endswith(",") else 0)
        t += 0.45
    return out, round(t, 2)


def run(*a, **k):
    print("$", " ".join(a[0]) if isinstance(a[0], list) else a[0])
    return subprocess.run(*a, check=True, **k)


def make(P):
    for d in ("assets", "build", "assets/collage"):
        os.makedirs(os.path.join(P, d), exist_ok=True)
    ws, T = words()
    json.dump(ws, open(os.path.join(P, "build", "words.json"), "w"), indent=1)
    samples = [[round(i * 0.2, 2), FACE["top"], FACE["bottom"], FACE["left"], FACE["right"], 740, 900] for i in range(int(T / 0.2) + 2)]
    json.dump({"fps": 5, "w": 1080, "h": 1920, "samples": samples}, open(os.path.join(P, "build", "face.json"), "w"))
    ff = ["ffmpeg", "-v", "error", "-y"]
    # plate: a flat room, a shoulders block and a placeholder face inside the face box
    run(ff + ["-f", "lavfi", "-i", f"color=c=0x5c7384:s=1080x1920:r=30:d={T}", "-vf",
              "drawbox=x=250:y=1130:w=580:h=790:color=0x2d3e4d:t=fill,drawbox=x=370:y=620:w=390:h=470:color=0xd9a77e:t=fill,"
              "drawbox=x=350:y=520:w=430:h=110:color=0x3a2a20:t=fill",
              "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "30", "-an", os.path.join(P, "assets", "plate.mp4")])
    run(ff + ["-f", "lavfi", "-i", f"sine=frequency=220:sample_rate=48000:duration={T}", "-af", "volume=0.2", "-ac", "1",
              os.path.join(P, "assets", "voice.wav")])
    # the matte: a silhouette with alpha, the same shape as the placeholder (cut-out scenes)
    run(ff + ["-f", "lavfi", "-i", f"color=c=black:s=1080x1920:r=30:d={T}", "-vf",
              "format=rgba,colorchannelmixer=aa=0,drawbox=x=250:y=1130:w=580:h=790:color=0x2d3e4d@1:t=fill:replace=1,"
              "drawbox=x=370:y=620:w=390:h=470:color=0xd9a77e@1:t=fill:replace=1,"
              "drawbox=x=350:y=520:w=430:h=110:color=0x3a2a20@1:t=fill:replace=1,format=yuva420p", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "45",
              "-deadline", "realtime", "-cpu-used", "8", "-auto-alt-ref", "0", os.path.join(P, "assets", "matte.webm")])
    # plate images: 1080x1920 test cards (a real reel draws them with tools/gen_elements.py + tools/engraving_plate.py)
    for name, col in (("plate_startups", "0xe9dfc8"), ("plate_mountain", "0xe3d8bd")):
        run(ff + ["-f", "lavfi", "-i", f"color=c={col}:s=1080x1920:d=1", "-vf",
                  "drawbox=x=60:y=60:w=960:h=1800:color=0x3b3328:t=8,drawbox=x=120:y=1200:w=840:h=500:color=0x8c8271:t=fill,"
                  "drawbox=x=300:y=800:w=480:h=420:color=0x6d6454:t=fill", "-frames:v", "1", os.path.join(P, "assets", "collage", name + ".jpg")])
    plan = json.load(open(os.path.join(HERE, "example-plan.json")))
    json.dump(plan, open(os.path.join(P, "collage.json"), "w"), indent=1)
    return T


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    P = os.path.abspath(args[0] if args else "collage-smoke")
    T = make(P)
    run([sys.executable, os.path.join(HERE, "collage.py"), "--project", P])
    if "--no-render" in sys.argv:
        return
    ver = open(os.path.join(SKILL, "scripts", "HF_VERSION")).read().strip()
    hf = ["npx", "--yes", f"hyperframes@{ver}"]
    run(hf + ["lint"], cwd=P)
    beats = json.load(open(os.path.join(P, "build", "beats.json")))["beats"]
    ats = sorted({round(k, 2) for b in beats for k in b["keys"]})
    print(f"{len(beats)} beats, {len(ats)} snapshot times")
    run(hf + ["snapshot", "--at", ",".join(str(a) for a in ats)], cwd=P)
    snaps = sorted(glob.glob(os.path.join(P, ".hyperframes", "artifacts", "snapshots", "*", "frame-*.png")))
    print(f"{len(snaps)} snapshots in {os.path.dirname(snaps[-1]) if snaps else '?'} ({T:.1f} s reel)")


if __name__ == "__main__":
    main()
