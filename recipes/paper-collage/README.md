# Paper collage: a talking head inside a vintage paper-cutout explainer

Call it with: **"paper collage"**, **"vintage collage"**, **"collage style"**.

The speaker talks to camera, full screen and as shot. On the few lines that carry the argument the picture becomes ONE literal
paper-and-engraving illustration of that line, and one drawn red thread runs from the first second to the last, where it
resolves. Read SYSTEM.md before planning a reel: the invariants there are what makes it this style, and the rejected
versions are listed so they are not repeated.

**When to use:** a talking-head monologue that explains an idea or a trend in steps (a claim, a reason, an example, a
payoff), where each key line can be shown by ONE literal picture: a phone with a post, a number, two overlapping circles, a
rocket, a list of jobs, a path up a mountain. Not for vlogs, stories with real places or tool tutorials with screen recordings.

## Anatomy (1080x1920)

| block | look | timing |
|---|---|---|
| talking shots | the speaker's plate full screen, as shot (never graded, never split); only the hook label, at most one key-word label, and 2-3 snap zooms (1.08, 2 frames in) on key words | ~75 % of the reel |
| hook (frame 0) | a torn paper label over the top of the frame (not under the Instagram bar: y >= 210) with the challenge line in PT Serif Bold 86 px, a yellow paper label under it with the promise (60 px), a red dashed zigzag drawn across the bottom: the story thread | 0-5 s, captions hidden for the first ~3 s |
| full-screen collage scenes | 2-3 scenes, each ONE literal picture of its line on cream paper or a 19th-century engraving plate (2K, 9:16), a paper label title, a red marker device (arrows, a ring, a path), a slow camera push | 3-5 s each, <= 25 % of the reel in total |
| cut-out scenes | the speaker's matte (colour as shot) in front of a paper backdrop: two paper circles they stand in the overlap of, or a list of numbered paper labels under the chin; titles above the head | ~5 s each; the speaker stays on screen |
| finale | the hook's zigzag returns as the path up an engraved plate to a red flag under a yellow sun; the payoff on a paper label | the last line before the closing clause |
| type | ONE family: PT Serif Bold on paper (#F4EDDC, torn edges, ink #161514), on black (#1B1A18, cream text) or on yellow (#F6C92B); numbers in red #D8432F; the giant number in Playfair 900 with LINING figures | every label |
| captions | house style: bold sans 56, white, black outline, lower third (top 1548) | always, except the hook's first ~3 s |
| sound | voice only by default; no music bed, no sound effects unless asked | |

## Build

The generator is `collage.py`, a builder on `scripts/lib/facereel.py` (the shared talking-head base, like the other custom
styles). It is driven by a plan file, `collage.json` in the project: hook labels, thread device, the scenes (plate, phone,
circles, list, finale), key-word labels, snap zooms and hand-set caption breaks. `example-plan.json` is a complete neutral plan.

1. Project: `python3 recipes/paper-collage/collage.py --new $P --from <approved cut dir>` (plate, voice, words, and
   `build/face.json` tracked on the plate), or lay out `assets/plate.mp4`, `assets/voice.wav`, `build/words.json`,
   `build/face.json` by hand. Then `python3 recipes/paper-collage/collage.py --init $P` copies `example-plan.json` to `$P/collage.json`.
2. Plan the story first (SYSTEM.md "Story"): one thread device, 2-3 full scenes, 1-2 cut-out scenes, every picture literal.
   Edit `collage.json`: every time is a word ref (`"word"`, `"word#2"`, `"^word"`, `"word-0.1"` or seconds).
3. Plates and props: write a prompts file and run `python3 recipes/paper-collage/tools/gen_elements.py plates.json OUTDIR`
   (needs GEMINI_API_KEY; `"size": "2K"`, `"aspect": "9:16"`). Then `tools/engraving_plate.py plate IN OUT.jpg` (crops a drawn
   border, fits 1080x1920) or `tools/engraving_plate.py cutout IN OUT.png` (white-background line art to an opaque cut-out with
   a cream edge). Photo objects on chroma green: `tools/key_sticker.py IN OUT --edge cream|red|none`. **Check every generated
   picture at full size** for AI text, clock faces, extra limbs, drawn frames and repeated landmarks.
4. Cut-out scenes need a matte for exactly their windows: `scripts/matte.py assets/plate.mp4 -o assets/matte.webm --ranges 20.0-25.0,37.9-43.6`.
5. Build: `python3 recipes/paper-collage/collage.py --project $P`. It writes `index.html` and `build/*.json` and fails on: a graphic
   box touching the face (snap zooms and slaps included), anything in the caption band or off the frame, a label under the
   Instagram top bar, a full-screen scene over 5 s (facereel's default 2.5 s is overridden for this style), full-screen scenes
   over 25 %, the face under 65 % on screen, an unused caption break.
6. Check: `npx hyperframes@$(cat scripts/HF_VERSION) lint`, `snapshot --at ...` at every beat (`build/beats.json`), look at each
   frame at phone size.

## Smoke test

A synthetic project (flat test plate with a placeholder face, a sine-tone voice, hand-written words, a face box, test-card plates,
a matte) built from `example-plan.json`, then lint and one snapshot per beat. Needs ffmpeg and node:

    python3 recipes/paper-collage/smoke.py /tmp/collage-smoke              # build + lint + snapshots
    python3 recipes/paper-collage/smoke.py /tmp/collage-smoke --no-render  # only index.html

## Files

| file | what |
|---|---|
| SYSTEM.md | thesis, invariants, story rules, house look, slots, rejected versions |
| house.json | the fixed look: palette, type, label kinds, captions, motion |
| catalog.json | the components a reel can use (new components every reel) |
| collage.py | the generator (facereel builder, plan-driven) |
| example-plan.json | a neutral example plan |
| smoke.py | the synthetic-project smoke test |
| fonts/PT_Serif-Bold.ttf | the label font (SIL Open Font License) |
| tools/gen_elements.py | image generation, one object or plate per prompt, resumable |
| tools/key_sticker.py | chroma-green object to a keyed, toned, dot-screened sticker with a cream/red edge |
| tools/engraving_plate.py | engraving plates (border crop, 1080x1920) and engraving cut-outs |
