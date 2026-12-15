#!/usr/bin/env python3
"""Solomon builder: the speaker's face full screen, one lowercase word at a time, a small picture box that swaps
reaction pictures on the lines they react to, an optional quiet bed. Plain ffmpeg (no HyperFrames).

Project layout ($P): talk.mp4 (the cut, 1080x1920, the face as shot), words.json (whisper of talk.mp4, word times),
queries.tsv (beat <TAB> search words), pics/<beat>/ (candidates), solomon.json (the plan), script.txt.

    solomon.py cut     $P --src RAW --segments segs.json [--crop W:H:X:Y] [--first-frames T]   -> talk.mp4
    solomon.py fetch   $P [beat ...]           Google Images candidates per queries.tsv row (6 each; APIFY_TOKEN).
                                               Or skip it: drop your own pictures into pics/<beat>/
    solomon.py sheet   $P [beat ...]           pics/sheet.jpg: every candidate labelled <beat>.<n>; LOOK at it
    solomon.py check   $P                      the plan against the rules (no render)
    solomon.py build   $P preview|final        build/<name>-preview.mp4 (540x960) or build/<name>-final.mp4
    solomon.py master  $P                      final -> "build/<name>.mp4" (-14 LUFS, -1.5 dBTP, Instagram H.264)
                                                  + "build/<name> (phone).mp4" 720x1280 for the chat; black/freeze QA
    solomon.py audit   $P                      Gemini (gemini-4-argon, agentic video) pre-post audit -> build/audit.json

Pictures in solomon.json: [beat, pick, in_ms, out_ms]; pick = the n of the sheet label (beat.n) or a file name.
The build resolves picks to files and writes build/pictures_used.json, so a later re-fetch cannot swap a picture.
"""
import argparse, glob, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(os.path.dirname(HERE))
X264_THREADS = open(os.path.join(SKILL, "scripts", "X264_THREADS")).read().strip()  # every libx264 encode (scripts/x264.py)
PY = os.path.expanduser("~/.venvs/media/bin/python")
PY = PY if os.path.exists(PY) else sys.executable
DEFAULTS = {
    "box": {"x": 80, "y": 1180, "w": 340, "h": 390},          # low left, beside the chin, never over the face
    "caption": {"x": 470, "y": 1375, "size": 72, "font": "Helvetica Neue"},
    "voice_lufs": -16, "fixes": {}, "keep_case": [],
    "music": None,                                              # {"file": "x.mp3", "offset": 5.0, "under_voice_lu": 18}
    "hold_gap": 0.3, "tail": 0.15,
}
RULES = {"min_pic": 0.8, "max_pic": 3.6, "face_tail": 0.4}


def die(m): sys.exit(f"solomon: {m}")
def run(cmd, **k): return subprocess.run(cmd, check=True, **k)
def probe_dur(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))


def lufs(f, a_filter=None, ss=None, t=None):
    cmd = ["ffmpeg", "-hide_banner", "-nostats"] + (["-ss", str(ss)] if ss is not None else []) + \
          (["-t", str(t)] if t else []) + ["-i", f, "-vn", "-af", (a_filter + "," if a_filter else "") + "ebur128", "-f", "null", "-"]
    err = subprocess.run(cmd, capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    return float(m[-1]) if m else None



def people_rules():
    """The summary line of people-rules.json (the skill's B-roll people rules), or a neutral default."""
    f = os.path.join(SKILL, "people-rules.json")
    try:
        return json.load(open(f)).get("summary") or "none set"
    except (OSError, ValueError):
        return "none set"


def load(P):
    f = os.path.join(P, "solomon.json")
    if not os.path.exists(f): die(f"no {f}: copy recipes/solomon/example/solomon.json and fill it")
    C = {**DEFAULTS, **json.load(open(f))}
    C["name"] = C.get("name") or os.path.basename(os.path.abspath(P))
    return C


def candidates(P, beat):
    """The sheet's order: originals only (the _a. alpha copies out), jpg + png + webp, sorted, first 6."""
    fs = [f for e in ("jpg", "jpeg", "png", "webp") for f in glob.glob(os.path.join(P, "pics", beat, f"*.{e}"))]
    return sorted(f for f in fs if "_a." not in os.path.basename(f))[:6]


def resolve(P, pick):
    beat, sel = pick[0], pick[1]
    fs = candidates(P, beat)
    if isinstance(sel, int):
        if sel >= len(fs): die(f"{beat}.{sel}: only {len(fs)} candidates in pics/{beat}")
        return fs[sel]
    f = os.path.join(P, "pics", beat, sel)
    if not os.path.exists(f): die(f"no {f}")
    return f


# ---------------------------------------------------------------- cut
def cmd_cut(a):
    P = a.project; segs = json.load(open(a.segments))
    crop = f",crop={a.crop}" if a.crop else ""
    fc = []
    for i, (s, e) in enumerate(segs):
        afade = f"afade=t=in:d=0.008,afade=t=out:st={e - s - 0.008:.4f}:d=0.008"
        if i == 0 and a.first_frames is not None:
            # frames 0-2 from another moment (open eyes: frame 1 is the cover); the voice is untouched
            f0 = a.first_frames
            fc.append(f"[0:v]trim=start={f0:.6f}:end={f0 + 0.1:.6f},setpts=PTS-STARTPTS[p0a];"
                      f"[0:v]trim=start={s + 0.1:.6f}:end={e},setpts=PTS-STARTPTS[p0b];"
                      f"[p0a][p0b]concat=n=2:v=1:a=0{crop},scale=1080:1920,setsar=1[v0];"
                      f"[0:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,{afade}[a0]")
            continue
        fc.append(f"[0:v]trim=start={s}:end={e},setpts=PTS-STARTPTS{crop},scale=1080:1920,setsar=1[v{i}];"
                  f"[0:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,{afade}[a{i}]")
    fc.append("".join(f"[v{i}][a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
    out = os.path.join(P, "talk.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", a.src, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
         "-r", "30", "-c:v", "libx264", "-threads", X264_THREADS, "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "256k", out])
    print(f"{out}  {probe_dur(out):.3f} s  ({len(segs)} pieces). Next: whisper it to words.json (word timestamps)")


# ---------------------------------------------------------------- pictures
def cmd_fetch(a):
    P = a.project; rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(P, "queries.tsv")) if l.strip()]
    rows = [r for r in rows if not a.beats or r[0] in a.beats]
    procs = []
    for beat, q, *other in rows:
        d = os.path.join(P, "pics", beat); os.makedirs(d, exist_ok=True)
        cmd = [PY, os.path.join(SKILL, "scripts", "google_images.py"), "search", q, "--other", other[0] if other else q,
               "--dir", d, "--n", "4", "--take", "6", "--min-image", "300", "--beat", beat]
        procs.append((beat, subprocess.Popen(cmd, stdout=open(d + ".log", "w"), stderr=subprocess.STDOUT)))
        time.sleep(1.5)   # be gentle with the web search
    for beat, p in procs:
        p.wait(); n = len(candidates(P, beat))
        print(f"{beat}: {n} candidate(s)" + ("" if n else f"  (see pics/{beat}.log)"))
    print("Next: solomon.py sheet", P)


def cmd_sheet(a):
    import cv2, numpy as np
    P = a.project
    beats = a.beats or sorted(os.path.basename(d) for d in glob.glob(os.path.join(P, "pics", "*")) if os.path.isdir(d))
    rows = []
    for b in beats:
        tiles = []
        for i, f in enumerate(candidates(P, b)):
            im = cv2.imread(f)
            if im is None: continue
            h, w = im.shape[:2]; s = 230 / max(h, w); im = cv2.resize(im, (int(w * s), int(h * s)))
            t = np.full((240, 240, 3), 60, np.uint8); y = (240 - im.shape[0]) // 2; x = (240 - im.shape[1]) // 2
            t[y:y + im.shape[0], x:x + im.shape[1]] = im
            cv2.putText(t, f"{b}.{i}", (4, 20), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 255), 2); tiles.append(t)
        while len(tiles) < 6: tiles.append(np.full((240, 240, 3), 30, np.uint8))
        rows.append(np.hstack(tiles))
    if not rows: die("no pics/<beat>/ folders: run fetch first")
    out = os.path.join(P, "pics", "sheet.jpg"); cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(out, "-- look at it: your people rules (people-rules.json), no swear words, readable at 340 px")


# ---------------------------------------------------------------- plan check
def words_of(P, C):
    W = [w for s in json.load(open(os.path.join(P, C.get("words", "words.json"))))["segments"] for w in s["words"]]
    out = []
    for w in W:
        t = w["word"].strip(); parts = C["fixes"].get(t, [t]); n = len(parts); d = (w["end"] - w["start"]) / n
        for j, p in enumerate(parts): out.append([w["start"] + j * d, w["start"] + (j + 1) * d, p])
    return out


def check(P, C, dur):
    fails, warns = [], []
    pics = sorted(C["pictures"], key=lambda p: p[2])
    for p in pics:
        resolve(P, p)
        s, e = p[2] / 1000, p[3] / 1000
        if e <= s: fails.append(f"{p[0]}: out before in")
        if e > dur + 0.01: fails.append(f"{p[0]}: ends at {e:.2f} s, the cut is {dur:.2f} s")
        if e - s < RULES["min_pic"]: warns.append(f"{p[0]} at {s:.2f} s is {e - s:.2f} s: too short to read")
        if e - s > RULES["max_pic"]: warns.append(f"{p[0]} at {s:.2f} s holds {e - s:.2f} s: swap sooner (1-3 s)")
    for x, y in zip(pics, pics[1:]):
        if y[2] < x[3]: fails.append(f"{x[0]} and {y[0]} overlap at {y[2] / 1000:.2f} s")
    if pics and pics[0][2] > 0: warns.append(f"the first picture starts at {pics[0][2] / 1000:.2f} s: frame 1 should already show one (hook)")
    if pics and pics[-1][3] / 1000 > dur - RULES["face_tail"]:
        warns.append("a picture is on in the last 0.4 s: end on the face alone (the loop point)")
    on = sum(p[3] - p[2] for p in pics) / 1000
    gaps = [(x[3] / 1000, y[2] / 1000) for x, y in zip(pics, pics[1:]) if y[2] - x[3] >= 300]
    b = C["box"]; cy = C["caption"]["y"]
    if b["x"] + b["w"] > C["caption"]["x"] - 20: warns.append("the box runs into the caption column")
    if b["y"] < 1000: warns.append(f"box top y={b['y']}: it may cover the face (keep it below the chin)")
    print(f"plan: {len(pics)} pictures, box on {on:.1f} of {dur:.1f} s ({100 * on / dur:.0f} %; aim for ~80 %), "
          f"{len(gaps)} empty-box reset(s) " + ", ".join(f"{s:.1f}-{e:.1f}" for s, e in gaps))
    for w in warns: print("WARN", w)
    for f in fails: print("FAIL", f)
    return not fails


def cmd_check(a):
    C = load(a.project); dur = probe_dur(os.path.join(a.project, C.get("talk", "talk.mp4")))
    sys.exit(0 if check(a.project, C, dur) else 1)


# ---------------------------------------------------------------- build
def ts(x): x = max(0, x); return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"


def cmd_build(a):
    import cv2
    P = a.project; C = load(P); preview = a.mode == "preview"; SC = 0.5 if preview else 1.0
    talk = os.path.join(P, C.get("talk", "talk.mp4")); dur = probe_dur(talk)
    if not check(P, C, dur): die("fix the FAILs first")
    B = os.path.join(P, "build"); os.makedirs(B, exist_ok=True)
    # pictures fitted into the box (aspect kept, no crop: the caption on a reaction picture must stay whole)
    pics = []
    for p in sorted(C["pictures"], key=lambda p: p[2]):
        src = resolve(P, p); im = cv2.imread(src)
        if im is None: die(f"cannot read {src}")
        h, w = im.shape[:2]; k = min(C["box"]["w"] / w, C["box"]["h"] / h)
        im = cv2.resize(im, (max(2, int(w * k * SC) // 2 * 2), max(2, int(h * k * SC) // 2 * 2)), interpolation=cv2.INTER_AREA)
        out = os.path.join(B, f"p_{len(pics):02d}.png"); cv2.imwrite(out, im)
        pics.append({"png": out, "in": p[2] / 1000, "out": p[3] / 1000, "beat": p[0], "source": os.path.relpath(src, P)})
    json.dump(pics, open(os.path.join(B, "pictures_used.json"), "w"), indent=1, ensure_ascii=False)
    # captions: one word, lowercase, no punctuation, hard in/out; held to the next word across short gaps
    words = words_of(P, C); keep = set(C["keep_case"])
    def clean(t):
        t = re.sub(r'[«»“”.,!?:;"…]', "", t)
        return t if t in keep else t.lower()
    cx, cy, fs = [int(v * SC) for v in (C["caption"]["x"], C["caption"]["y"], C["caption"]["size"])]
    o = max(1, round(2 * SC))
    ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {int(1080 * SC)}", f"PlayResY: {int(1920 * SC)}", "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
           "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
           f"Style: W,{C['caption'].get('font', 'Helvetica Neue')},{fs},&H00FFFFFF,&H00FFFFFF,&H64000000,&H78000000,0,0,0,0,100,100,0,0,1,{o},{o},4,0,0,0,1",
           "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for k, (s, e, t) in enumerate(words):
        t = clean(t)
        if not t: continue
        nxt = words[k + 1][0] if k + 1 < len(words) else dur
        end = nxt if nxt - e < C["hold_gap"] else e + C["tail"]
        ass.append(f"Dialogue: 0,{ts(s)},{ts(min(end, dur))},W,,0,0,0,,{{\\pos({cx},{cy})}}{t}")
    assf = os.path.join(B, "captions.ass"); open(assf, "w").write("\n".join(ass) + "\n")
    # graph: the face as shot -> picture overlays -> captions; voice to its level, bed under it, one limiter
    bx, by = int(C["box"]["x"] * SC), int(C["box"]["y"] * SC)
    inp = ["-i", talk]; fc = [f"[0:v]scale={int(1080 * SC)}:{int(1920 * SC)}:flags=lanczos,format=yuv420p[b0]"]; last = "b0"
    M = C.get("music"); base = 2 if M else 1
    if M:
        mf = M["file"] if os.path.isabs(M["file"]) else os.path.join(SKILL, "library", "music", M["file"])
        if not os.path.exists(mf): die(f"no music file {mf}")
        inp += ["-ss", str(M.get("offset", 0)), "-i", mf]
    for p in pics: inp += ["-loop", "1", "-t", f"{dur:.3f}", "-i", p["png"]]
    for n, p in enumerate(pics):
        fc.append(f"[{last}][{n + base}:v]overlay=x={bx}:y={by}:enable='gte(t,{p['in']:.3f})*lt(t,{p['out']:.3f})'[b{n + 1}]"); last = f"b{n + 1}"
    fc.append(f"[{last}]subtitles='{assf}'[v]")
    vin = C.get("voice_in_lufs") or lufs(talk)
    vl = C["voice_lufs"]
    fc.append(f"[0:a]volume={vl - vin:.2f}dB,alimiter=limit=0.84:attack=2:release=50:level=0,aresample=48000[va]")
    if M:
        min_ = M.get("in_lufs") or lufs(mf, ss=M.get("offset", 0), t=dur)
        ml = vl - M.get("under_voice_lu", 18)
        fc.append(f"[1:a]atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,volume={ml - min_:.2f}dB,aresample=48000,"
                  f"afade=t=out:st={dur - 0.12:.3f}:d=0.12[ma]")
        fc.append("[va][ma]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.79:attack=1:release=60:level=0[a]")
    else:
        fc.append("[va]anull[a]")
    slug = re.sub(r"[^\w]+", "-", C["name"]).strip("-")
    out = os.path.join(B, f"{slug}-preview.mp4" if preview else f"{slug}-final.mp4")
    run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}",
         "-r", "30", "-c:v", "libx264", "-threads", X264_THREADS, "-crf", "20" if preview else "16", "-preset", "medium", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])
    json.dump({"voice_in_lufs": vin, "music_in_lufs": (min_ if M else None)}, open(os.path.join(B, "levels.json"), "w"))
    print(out, f"({lufs(out):.1f} LUFS)")
    if preview: print("Look at it (or send it for approval) before `build final`.")


# ---------------------------------------------------------------- master + QA
def cmd_master(a):
    P = a.project; C = load(P); B = os.path.join(P, "build"); slug = re.sub(r"[^\w]+", "-", C["name"]).strip("-")
    src = os.path.join(B, f"{slug}-final.mp4")
    if not os.path.exists(src): die(f"no {src}: build final first")
    prev = os.path.join(B, f"{slug}-preview.mp4")
    if not os.path.exists(prev): die("no preview: build and look at the preview before the final")
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-af",
                          "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(err[err.rindex("{"):err.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000")
    out = os.path.join(B, f"{C['name']}.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-c:v", "libx264", "-threads", X264_THREADS, "-profile:v", "high", "-level", "4.2", "-crf", "16",
         "-maxrate", "20M", "-bufsize", "40M", "-preset", "slow", "-pix_fmt", "yuv420p", "-r", "30",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-af", ln, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", out])
    phone = os.path.join(B, f"{C['name']} (phone).mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", out, "-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264", "-threads", X264_THREADS, "-b:v", "4.5M",
         "-maxrate", "5M", "-bufsize", "10M", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", phone])
    # QA: loudness, true peak, black, frozen
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", out, "-af", "ebur128=peak=true", "-vf",
                        "blackdetect=d=0.1:pix_th=0.1,freezedetect=n=0.003:d=0.5", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]; tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1]
    blacks = e.count("black_start"); freezes = e.count("freeze_start")
    print(f"{out}\n  {I} LUFS, {tp} dBTP, {probe_dur(out):.2f} s, black {blacks}, frozen {freezes}"
          + ("" if blacks == freezes == 0 else "  <- LOOK at these before delivery"))
    print(f"{phone}  {os.path.getsize(phone) / 1e6:.0f} MB (the chat copy)\nNext: solomon.py audit {P}")


def cmd_audit(a):
    P = a.project; C = load(P); out = os.path.join(P, "build", f"{C['name']}.mp4")
    if not os.path.exists(out): die(f"no {out}: master first")
    sf = os.path.join(P, "script.txt")
    script = open(sf).read() if os.path.exists(sf) else " ".join(w[2] for w in words_of(P, C))
    sys.path.insert(0, os.path.join(SKILL, "scripts"))
    from google import genai
    from google.genai import types
    from image_sources import gemini_key
    key = gemini_key()
    c = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=900_000))
    Q = ("This is a FINISHED vertical Instagram reel: a person talking to camera, one-word captions, a small picture box low on "
         "the left that changes often, quiet background music. The spoken script:\n" + script + "\n\nAudit it like a strict "
         "editor before posting. List EVERY real problem, with the time in SECONDS (one decimal):\n"
         "- CAPTION: on-screen caption word that does not match the spoken word.\n"
         "- FREEZE / GLITCH: frozen picture, black or flash frame, stutter or visible jump that looks broken.\n"
         "- AUDIO: a word cut off at its start or end, a click, a level jump, music too loud.\n"
         "- PICTURE: a picture with swear words, one that breaks these people rules: " + people_rules() + ", or one that is "
         "unreadable at that size; say which picture.\n"
         "Intentional jump cuts between sentences are not problems. Do not invent problems. Reply with JSON only: "
         "{\"problems\":[{\"t\":0.0,\"kind\":\"CAPTION\",\"detail\":\"...\"}],\"first_word_clean\":true,\"notes\":\"...\"}")
    f = c.files.upload(file=out)
    while f.state.name == "PROCESSING": time.sleep(5); f = c.files.get(name=f.name)
    it = c.interactions.create(model="gemini-4-argon", background=True, input=[
        {"type": "video", "uri": f.uri, "mime_type": f.mime_type, "processing": "agentic"}, {"type": "text", "text": Q}])
    while it.status == "in_progress": time.sleep(5); it = c.interactions.get(it.id)
    res = {"status": it.status, "text": it.output_text}
    json.dump(res, open(os.path.join(P, "build", "audit.json"), "w"), ensure_ascii=False, indent=1)
    print(it.status); print(it.output_text)
    used = json.load(open(os.path.join(P, "build", "pictures_used.json")))
    print("pictures by time (to find a flagged one):")
    for u in used: print(f"  {u['in']:6.2f}-{u['out']:6.2f}  {u['beat']}  {u['source']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("cut"); c.add_argument("project"); c.add_argument("--src", required=True)
    c.add_argument("--segments", required=True); c.add_argument("--crop"); c.add_argument("--first-frames", type=float)
    for n in ("fetch", "sheet"):
        c = sp.add_parser(n); c.add_argument("project"); c.add_argument("beats", nargs="*")
    for n in ("check", "master", "audit"):
        c = sp.add_parser(n); c.add_argument("project")
    c = sp.add_parser("build"); c.add_argument("project"); c.add_argument("mode", choices=["preview", "final"])
    a = ap.parse_args(); a.project = os.path.abspath(os.path.expanduser(a.project))
    {"cut": cmd_cut, "fetch": cmd_fetch, "sheet": cmd_sheet, "check": cmd_check, "build": cmd_build,
     "master": cmd_master, "audit": cmd_audit}[a.cmd](a)


if __name__ == "__main__":
    main()
