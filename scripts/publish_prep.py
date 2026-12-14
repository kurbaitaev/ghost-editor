#!/usr/bin/env python3
"""Dry run of publishing a finished reel through Zernio: checks the file and writes the post preview. Sends nothing.

    publish_prep.py <final.mp4> [--platforms instagram,tiktok,youtube] [--caption TEXT | --caption-file F]
                    [--title "YouTube title"] [--mode draft|schedule|now] [--when "2026-12-15 10:00"] [--tz America/Los_Angeles]

Caption: --caption, else --caption-file, else <video name>.caption.txt next to the video, else caption.txt there.
The text goes into the post exactly as written (no trimming, no added hashtags).
Mode: draft (default; saved in Zernio, never published), schedule (needs --when, must be in the future), now.
Writes <video name>.post.json next to the video: the checks, the preview the user approves, and the arguments for both
Zernio MCP servers (v2 `create_post`, v1 `posts_create`), with the media URL left as <publicUrl> until the upload.
Exit 1 when a check fails (nothing to post yet). The Zernio skill (skills/zernio/SKILL.md) takes it from there.
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys

try:
    from zoneinfo import ZoneInfo
except ImportError:                       # Python < 3.9
    ZoneInfo = None

PLATFORMS = ("instagram", "tiktok", "youtube")
MAX_SECONDS = {"instagram": 900, "tiktok": 600, "youtube": 180}   # Reels via API, TikTok upload, YouTube Shorts
MAX_CAPTION = {"instagram": 2200, "tiktok": 2200, "youtube": 5000}
MIME = {".mp4": "video/mp4", ".mov": "video/quicktime", ".m4v": "video/x-m4v", ".webm": "video/webm"}
ZERNIO_MAX_BYTES = 5 * 2**30


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height:format=duration",
                          "-of", "json", path], capture_output=True, text=True)
    if out.returncode:
        return None
    d = json.loads(out.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    return {"codec": v.get("codec_name"), "width": v.get("width"), "height": v.get("height"),
            "seconds": round(float(d.get("format", {}).get("duration") or 0), 2), "audio": a is not None}


def read_caption(a, video):
    if a.caption is not None:
        return a.caption, "--caption"
    base = os.path.splitext(video)[0]
    for f in [a.caption_file, base + ".caption.txt", os.path.join(os.path.dirname(video), "caption.txt")]:
        if f and os.path.isfile(f):
            return open(f, encoding="utf-8").read().rstrip("\n"), f
    return "", None


def when_iso(a):
    if a.mode != "schedule":
        return None, None
    if not a.when:
        sys.exit("--mode schedule needs --when \"YYYY-MM-DD HH:MM\" (and --tz, default: this computer's time zone)")
    t = dt.datetime.fromisoformat(a.when.replace(" ", "T"))
    tz = a.tz or os.environ.get("TZ")
    if not tz and "zoneinfo/" in os.path.realpath("/etc/localtime"):
        tz = os.path.realpath("/etc/localtime").split("zoneinfo/", 1)[1]    # this computer's IANA zone
    if tz and ZoneInfo:
        t = t.replace(tzinfo=ZoneInfo(tz))
    elif t.tzinfo is None:
        t = t.astimezone()             # local zone
        tz = str(t.tzinfo)
    return t, tz


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video")
    p.add_argument("--platforms", default="instagram")
    p.add_argument("--caption")
    p.add_argument("--caption-file")
    p.add_argument("--title", default="")
    p.add_argument("--mode", choices=("draft", "schedule", "now"), default="draft")
    p.add_argument("--when")
    p.add_argument("--tz")
    a = p.parse_args()

    video = os.path.abspath(os.path.expanduser(a.video))
    plats = [x.strip().lower() for x in a.platforms.split(",") if x.strip()]
    fails, notes = [], []
    for x in plats:
        if x not in PLATFORMS:
            fails.append(f"unknown platform {x!r} (use {', '.join(PLATFORMS)})")
    if not os.path.isfile(video):
        sys.exit(f"STOP: no file {video}")
    ext = os.path.splitext(video)[1].lower()
    size = os.path.getsize(video)
    info = probe(video) or {}
    if not info:
        fails.append("ffprobe cannot read the video")
    if ext not in MIME:
        fails.append(f"{ext or 'no extension'}: Zernio takes MP4, MOV, M4V or WebM")
    if size > ZERNIO_MAX_BYTES:
        fails.append(f"{size / 2**30:.1f} GB: over Zernio's 5 GB limit")
    if " (preview)" in os.path.basename(video):
        fails.append("this is a preview render: post the final (finals.py render), not the preview")
    w, h, sec = info.get("width") or 0, info.get("height") or 0, info.get("seconds") or 0
    if w and h and abs(w / h - 9 / 16) > 0.02:
        notes.append(f"{w}x{h} is not 9:16: it will not post as a full-screen reel/short")
    if info and info.get("codec") not in ("h264", "hevc"):
        notes.append(f"video codec {info.get('codec')}: H.264 is the safe choice")
    if info and not info.get("audio"):
        notes.append("no audio track")
    for x in plats:
        if x in MAX_SECONDS and sec > MAX_SECONDS[x]:
            fails.append(f"{sec:.0f} s: too long for {x} (max {MAX_SECONDS[x]} s)")
    caption, src = read_caption(a, video)
    if not caption:
        notes.append("no caption: give one (--caption, or <video>.caption.txt) or confirm posting without one")
    for x in plats:
        if x in MAX_CAPTION and len(caption) > MAX_CAPTION[x]:
            fails.append(f"caption is {len(caption)} characters: {x} takes {MAX_CAPTION[x]}")
    title = a.title or ""
    if "youtube" in plats:
        if not title:
            fails.append("YouTube needs a title (--title)")
        elif len(title) > 100:
            fails.append(f"YouTube title is {len(title)} characters (max 100)")
    t, tz = when_iso(a)
    if t is not None and t <= dt.datetime.now(t.tzinfo):
        fails.append(f"{t.isoformat()} is not in the future: Zernio would publish it at once")

    media = "<publicUrl>"
    v2 = {"content": caption, "mediaItems": [{"url": media, "type": "video"}],
          "platforms": [{"platform": x, "accountId": "<accountId from list_accounts>",
                         **({"platformSpecificData": {"title": title}} if x == "youtube" and title else {})} for x in plats]}
    if a.mode == "draft":
        v2["isDraft"] = True
    elif a.mode == "now":
        v2["publishNow"] = True
    else:
        v2["scheduledFor"] = t.replace(tzinfo=None).isoformat(timespec="minutes")
        v2["timezone"] = tz
    v1 = [{"platform": x, "account_id": "<id from accounts_list>", "content": caption, "media_urls": media,
           "is_draft": a.mode == "draft", "publish_now": a.mode == "now",
           **({"schedule_minutes": "<minutes from now to the approved time, recomputed just before the call>"} if a.mode == "schedule" else {}),
           **({"title": title} if x == "youtube" else {})} for x in plats]
    preview = {"file": os.path.basename(video), "path": video, "bytes": size, "mime": MIME.get(ext, "video/mp4"),
               "video": info, "platforms": plats, "mode": a.mode, "when": t.isoformat() if t else None, "timezone": tz,
               "caption": caption, "caption_from": src, "youtube_title": title or None}
    out = {"dry_run": True, "sent": False, "ok": not fails, "fails": fails, "notes": notes, "preview": preview,
           "zernio_v2_create_post": v2, "zernio_v1_posts_create": v1}
    dst = os.path.splitext(video)[0] + ".post.json"
    try:
        with open(dst, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1, ensure_ascii=False)
    except OSError:                           # read-only folder or sandbox: keep the preview in the temp folder
        import tempfile
        dst = os.path.join(tempfile.gettempdir(), os.path.basename(dst))
        try:
            with open(dst, "w", encoding="utf-8") as f:
                json.dump(out, f, indent=1, ensure_ascii=False)
        except OSError:
            dst = "(not saved: no writable folder)"
            print(json.dumps(out, indent=1, ensure_ascii=False))

    print(f"DRY RUN (nothing sent) -> {dst}")
    print(f"  file      {preview['file']}  {size / 2**20:.1f} MB  {w}x{h}  {sec:.1f} s")
    print(f"  where     {', '.join(plats)}   mode: {a.mode}" + (f"   at {t.strftime('%Y-%m-%d %H:%M')} {tz}" if t else ""))
    if title:
        print(f"  title     {title}")
    print("  caption   " + (caption.replace("\n", "\n            ") if caption else "(none)"))
    for n in notes:
        print(f"  NOTE  {n}")
    for x in fails:
        print(f"  FAIL  {x}")
    print("  next      show this preview to the user; upload and create the post only after their yes (skills/zernio/SKILL.md)"
          if not fails else "  next      fix the FAIL lines, then run this again")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
