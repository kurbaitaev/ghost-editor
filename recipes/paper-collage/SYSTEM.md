# Paper collage as a system

The invariants and the house look make it this style; the slots follow the content; catalog.json lists the components so
the next reel does not repeat them.

## Thesis
**The talk, illustrated like an old print shop would have done it.** The speaker talks to camera; on the few lines that carry
the argument, the picture becomes a literal paper-and-engraving illustration of that line, and one drawn red line (a career,
an idea, a path) runs from the first second to the last.

## Invariants
1. **No split screen.** The plate is full screen and as shot whenever the speaker is on screen.
2. **Clean talking shots.** No stickers scattered on the room. On the plate: the hook label, at most one key-word label at a
   time over the top of the frame, snap zooms. Everything else lives in the collage scenes.
3. **One story thread.** One drawn device (a red dashed zigzag) appears in the hook and returns in the finale, where it
   resolves (it climbs to a summit). Every scene in between belongs to the same paper world.
4. **Few, big, literal pictures.** 2-3 full-screen scenes and 1-2 cut-out scenes per minute, each showing exactly what the
   line says (a post that went viral = a phone with that post and a views counter; "in different directions" = arrows in every
   direction). No metaphors that need explaining.
5. **One art style for every picture.** Cream paper, 19th-century engraving plates and cut-outs, one red marker colour, one
   yellow, one blue. No shiny photo objects next to engravings.
6. **One type family, always on solid paper.** PT Serif Bold on paper / black / yellow labels with torn edges; red numbers;
   the giant number in Playfair 900 with lining figures. Never outlined text over a picture.
7. **Safe zones, measured.** Nothing under the Instagram top bar (labels at y >= 210), nothing in the caption band
   (1540-1640), nothing off the frame, nothing on the face or cap (the generator's guard fails the build).
8. **Budgets.** Face on screen >= 65 % (aim for 75 %), full-screen scenes <= 25 % of the reel and <= 5 s each, cut-out scenes
   count as face on screen.
9. **Voice only** unless sound is asked for.

## Story (plan this before any picture)
- Write the reel's argument in one line, then mark the 4-6 lines that carry it.
- Choose the thread device from the hook line (a path, a line chart, a string, a road) and decide how it resolves.
- Give each carrying line one literal picture; assign it a slot (below). The rest of the lines stay on the speaker's face.
- Hook = challenge + promise (+ dream), simple words, aimed at the widest audience.

## Slots (the components are NEW every reel; catalog.json lists the building blocks)
| slot | what it does | example |
|---|---|---|
| P1 hook device | the thread's first appearance + the hook labels | red dashed zigzag across the bottom |
| P2 claim scene (full) | the claim or the news that starts the argument | phone with the post, views rolling up, paper copies spreading, giant red number |
| P3 key-word label (plate) | the term the reel is about | a black tag + the term on a paper label over the top of the frame |
| P4 cut-out contrast | the speaker stands inside a two-sided idea | two paper circles, the speaker is the overlap |
| P5 context scene (full) | where the idea applies | an engraved plate with red arrows in every direction |
| P6 cut-out list | a count or a list around the speaker | numbered paper labels under the chin |
| P7 finale (full) | the thread resolves on the payoff line | the zigzag climbs an engraved mountain to a red flag |

In `collage.py` the scene types are `phone`, `plate`, `circles`, `list` and `finale`; a new picture, device or layout is a new
scene type or a new marker kind in the generator, added the way the existing ones are.

## House look (fixed; house.json)
Palette, type, label kinds, the caption style and the motion rules stay; the pictures, devices, scene layouts and the thread
device change every reel.

## Rejected on the way (do not repeat)
- **Flat explainer** (judged very weak): flat vector icons and diagram boxes, cards on the chest, small sans labels.
- **Split screen** (the layout of the reference reels): collage in the top half, the face in the bottom half for the whole reel.
- **Stickers around the speaker** (bad selection of pictures, positioning, unreadable fonts): AI clip-art stickers in every free
  corner of the room, a new random metaphor per line, a display face with a cream outline over busy pictures, small tags, an AI
  clock with gibberish numerals.
