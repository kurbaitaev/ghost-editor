# Solomon: a face full screen, a small box of reaction pictures beside it

Call it with: **"Solomon"**, **"Solomon style"**, **"pictures in a box"**, **"reaction pictures beside my face"**.

The talking head fills the frame the whole time, as shot. One lowercase word at a time sits under the chin. A small
box low on the left swaps a captioned reaction picture every 1-3 s, on the line it reacts to. An optional quiet, flat
instrumental bed plays under the voice. Nothing else: no cards, no zooms, no B-roll, no SFX.

**When to use:** a 25-45 s talking head with one relatable idea per line (psychology, a paradox, advice, a common
mistake), where a viewer would send the picture to a friend. Not for tool tutorials (stan style, Product page) or
lists of places (Seoul list). **Read SYSTEM.md before planning a reel.**

## Build

```
PB=<skill>/recipes/solomon/solomon.py     # needs opencv-python for `sheet`; ffmpeg with libass for `build`
python3 $PB cut    $P --src RAW.mov --segments segs.json --crop 1080:1920:X:Y --first-frames T   # or any 1080x1920 talk.mp4
#   then transcribe talk.mp4 -> $P/words.json (word timestamps; scripts/transcribe.py)
python3 $PB fetch  $P             # queries.tsv -> pics/<beat>/ via Google Images (APIFY_TOKEN, billed per result)
#   ...or skip fetch and drop your own pictures into pics/<beat>/ (pictures you have the rights to use)
python3 $PB sheet  $P             # pics/sheet.jpg, labels <beat>.<n>: LOOK at it (people rules, readable at 340 px)
#   write $P/solomon.json from example/solomon.json
python3 $PB check  $P             # overlaps, lengths, frame-1 picture, last 0.4 s, coverage + resets
python3 $PB build  $P preview     # 540x960: look at it before the final
python3 $PB build  $P final
python3 $PB master $P             # "<name>.mp4" -14 LUFS / -1.5 dBTP + "<name> (phone).mp4" + black/freeze QA
python3 $PB audit  $P             # optional Gemini pre-post audit (GEMINI_API_KEY): captions, glitches, cut words, pictures
```

`example/` holds an English `solomon.json` and `queries.tsv` to start from.

## solomon.json

| key | what |
|---|---|
| `name` | output name, e.g. "Why advice fails - Solomon" |
| `talk`, `words` | the cut and its transcript json (default talk.mp4, words.json) |
| `pictures` | `[beat, n or file name, in_ms, out_ms]`, in order; n = the sheet label |
| `fixes` | transcript word -> [the words actually said] (one word can become two) |
| `keep_case` | words that stay capitalised (names) |
| `music` | optional `{"file": "x.mp3", "offset": 5.0, "under_voice_lu": 18}` (library/music/ or absolute); leave null for voice only |
| `box`, `caption`, `voice_lufs` | house defaults; change them only on purpose |

## Rights
Captioned reaction pictures found online belong to whoever made them. They are shown small and framed, never full
screen, and you are responsible for what you publish. Your own pictures, or pictures from free-licence hosts, are the
safe choice.

## Calls
- "Solomon"
- "Solomon style"
- "pictures in a box"
