# Solomon as a system

Same method as recipes/clean-os/SYSTEM.md section 5: the invariants and the house look make it Solomon, the slots
follow the content, and catalog.json records what each reel used so the next one does not repeat it.

## Thesis
**The face never leaves; the pictures react beside it, like a friend holding up a picture while you talk.**
Reels in this format travel on shares: people share the funny captioned picture next to a line they recognise, not
the edit. Everything else stays out of the way: no cards, no zooms, no B-roll.

## Invariants (never change: this is the style)
1. The face full screen 100 % of the time, as shot: no grade, no zoom, no cover, no split. The pictures sit BESIDE
   the face, never on it.
2. Frame 1 is speech: the cut starts on the first voice onset (cut the lead-in breath, even milliseconds of it), the
   eyes are open on frame 1 (swap frames 0-2 from a nearby open-eye moment: `solomon.py cut --first-frames T`), and a
   picture is already in the box. No headline card, no title.
3. One small box low on the left (340x390 at x 80, y 1180 on 1080x1920), below the chin. It holds one picture at a
   time, fitted whole (never cropped: the caption on the picture must stay readable). It has no frame, no shadow and
   no animation. Hard cuts in and out, timed to the line.
4. A picture is a reaction to the line that is playing: it lands on that line and swaps on the next one, 1-3 s each
   (0.8 s minimum to read it). Leave 1-2 planned empty-box resets (0.5-2 s), so the next picture lands as a hit.
5. The pictures are captioned reaction pictures and animals in human situations. No swear words, nothing your
   people-rules.json excludes, no posed stock models. People-free cats and dogs are the safe default.
6. Captions: one word at a time, lowercase, no punctuation, white Helvetica Neue 72 at (470, 1375), right of the box,
   with a thin dark outline and a soft shadow. Hard in and out on the spoken word, held across gaps under 0.3 s. Fix
   transcript spelling to the words actually said (`fixes`), and keep proper names capitalised (`keep_case`).
7. Sound: the voice at -16 LUFS through a limiter. Optionally a quiet flat instrumental bed (ambient guitar or piano,
   ~72 BPM) 18 LU under it with no ducking. No SFX. The master is -14 LUFS, -1.5 dBTP.
8. The last 0.4 s is the face alone (the loop point).

## House look (fixed)
`house.json` in this folder: the box geometry, the caption type and position, the levels and the face as shot stay
reel to reel. The PICTURES are new every reel: never reuse a picture an earlier reel showed (`catalog.json`
`pictures_used`).

## Slots and their generators (new every reel)

| slot | its job | generator: the question that fills it from a new script |
|---|---|---|
| S1 hook picture | frame 1: the box already holds a reaction to the opening claim | what face would a friend pull at this first sentence? (confusion, "wait, what?") |
| S2 line pictures | one per line: the viewer's own reaction or the situation the line names | what does this line look like as a captioned picture someone would send to a friend? |
| S3 resets | an empty box for a beat before a turn, so the next picture hits | where does the argument turn ("but", "and now")? empty the box just before it |
| S4 last picture | the punch line's reaction, then off before the last 0.4 s | the viewer's face at the punch line |
| S5 bed (optional) | quiet, flat, under everything | rotate: ambient guitar or piano, no drums, no drops |

## Planning procedure
1. Cut the take (best takes, no pauses longer than about 0.3 s, a jump cut per sentence) into `$P/talk.mp4`,
   1080x1920. Use the normal ghost-editor cut, or `solomon.py cut` with segments starting at each voice onset. Then
   transcribe it into `$P/words.json`, with word timestamps.
2. Write `$P/queries.tsv`: one row per line or reaction (`b01 <TAB> words [<TAB> the same in a second language]`).
   Name the reaction or the situation, not the topic. "meme" in a query finds captioned pictures.
3. Run `solomon.py fetch $P` (or fill pics/<beat>/ yourself), then `solomon.py sheet $P`, and look at the sheet. Use
   the people rules and drop anything unreadable at 340 px.
4. Write `$P/solomon.json` (start from example/solomon.json): `pictures` as [beat, n or file, in_ms, out_ms] on the
   word times, `fixes`, `keep_case`, `music`. Then `solomon.py check $P`.
5. Run `solomon.py build $P preview` (540x960) and look at it.
6. Then `build $P final`, `master $P` (Instagram master + phone copy + black/freeze QA), and optionally `audit $P`
   (Gemini flags captions, glitches, cut words and pictures that break the rules). Swap whatever it flags and run
   final + master again.
