<div align="center">

<h1>ghost-editor</h1>

<p>ghost-editor is a Claude video editor skill that turns a raw talking-head phone recording into a finished 1080x1920 reel.</p>

<p><b>Three minutes of you stumbling through a script in.<br>A 30-second reel that looks paid-for out.</b></p>

<p>Open-source AI video editor for Claude Code. A skill that edits talking-head reels in 21 styles and renders on your Mac.</p>

<p>No Mac or Claude Code? Send clips to the <a href="https://t.me/ghosteditor_agent_bot?start=site100-61459149">Ghost Editor Telegram bot</a> and get a finished vertical reel back in the chat. The first 100 people get one free reel; paid plans follow.</p>

[![ghost-editor.dev](https://img.shields.io/badge/site-ghost--editor.dev-black?style=flat)](https://ghost-editor.dev)
[![Stars](https://img.shields.io/github/stars/kurbaitaev/ghost-editor?style=flat&color=black)](https://github.com/kurbaitaev/ghost-editor/stargazers)
[![MIT](https://img.shields.io/badge/license-MIT-black?style=flat)](LICENSE)
[![Follow @kurbaitaev](https://img.shields.io/badge/follow-%40kurbaitaev-black?logo=x&style=flat)](https://x.com/kurbaitaev)

<img src="docs/media/styles-grid.gif" width="100%" alt="34 tiles playing at once, each with its name underneath. Green dot: the 21 styles in the repo today (Clean OS, Seoul list, RESULT, stan style, Explainer, POV montage, Face RESULT, Kinetic doc, Whiteboard, Step Deck, Product page, Tactile paper, Caption News, News Package, Telestrator, Halftone Dossier, Swiss Grid, Data Story, Hologram HUD, Paper collage, Solomon). Purple: lab experiments from my own reels.">

<sub>green: the 21 styles in the repo today &nbsp;·&nbsp; purple: lab, tried on my own reels</sub>

</div>

## Raw take in, reels out

<img src="docs/media/raw-to-ready.gif" width="100%" alt="Left: my raw phone take at 10x speed while a counter climbs to try 14 of the last line. Right: that same last line in five finished styles: Clean OS, Seoul list, Face RESULT, Kinetic doc and Product page.">

<img src="docs/media/pipeline.svg" width="100%" alt="How it works, animated: 33 spoken tries in a 2:57 raw take; the bad tries turn red and drop out; the best take of each line slides into a 0:30 reel; you approve a page with a frame at every cut; captions, scenes and sound fill in; the self-check ticks pauses, sound levels, caption size, B-roll budget and nothing on your face; then the finished reel.">

<p align="center"><sub>FROM MY LAST BATCH: <b>21 reels in 3 h 40 min</b> on one Mac mini · <b>2 of its own mistakes caught</b> before delivery</sub></p>

## Effects

<img src="docs/media/effects-grid.gif" width="100%" alt="18 effects close up: route maps, live counters, big word captions, photo stacks, cut-out collage, hand-drawn board, paper with highlights, growing diagrams, search and reveal, kinetic type, screen callouts, chalk writing, step numbers, engraving with a lens, live app demo, life in weeks, product drop, B-roll with captions.">

## I paid an editor once

Same raw recording. The human edit on the left, ghost-editor on the right.

https://github.com/user-attachments/assets/312f6910-a8a0-4424-9dd4-612cd079a2e7

## Publish a reel

Publish or schedule finished reels on Instagram, TikTok or YouTube Shorts with [Zernio](https://zernio.link/magomed-kurbaitaev).
Your first two connected social accounts are free. No credit card required. [Pricing](https://zernio.com/pricing)

[Connect Zernio](https://docs.zernio.com/mcp) once, then ask Ghost Editor to schedule your finished reel. Editing works without it. [Publishing skill](skills/zernio/SKILL.md)

> Post my finished reel to Instagram and TikTok tomorrow at 10 AM. Show me the preview first.

It runs a dry run first, shows you the file, accounts, caption and time, and posts only after your yes.

## How do I edit a video with Claude Code?

Use ghost-editor with a paid Claude plan to render video on your own Mac with Apple silicon. Browser chat alone cannot render the video; the skill runs local tools.

## Can Claude edit a talking-head video into a reel?

Yes, ghost-editor turns a raw talking-head phone recording with retakes and pauses into a finished 1080x1920 reel. It includes word-timed captions and motion graphics, with 21 styles.

## Install

Paste into [Claude Code](https://claude.com/claude-code) or [Codex](https://openai.com/codex) on your Mac:

```text
Install the ghost-editor skill: clone https://github.com/kurbaitaev/ghost-editor into ~/.claude/skills/ghost-editor (in Codex, also link it into ~/.codex/skills/ghost-editor) and follow its docs/INSTALL.md.
```

Or install it as a Claude Code plugin, then ask Claude to "set up ghost-editor by following its docs/INSTALL.md":

```text
/plugin marketplace add kurbaitaev/ghost-editor
/plugin install ghost-editor@ghost-editor
```

It installs on your own computer, so the ChatGPT and Claude chat apps can't do it: they can't reach your Mac.

Already installed? Update to the latest version (your own edits stay):

```bash
git -C ~/.claude/skills/ghost-editor pull --ff-only && bash ~/.claude/skills/ghost-editor/scripts/link_skills.sh
```

Then start a new session. From v0.4.1 on, Ghost Editor tells you when a newer version is out.

Then:

> Edit ~/Downloads/my-video.mov into a reel in Clean OS.

> Make my video look like this reel: ~/Downloads/reel-i-love.mp4

<details>
<summary><b>The 21 styles you can ask for today</b></summary>

| ask | you get |
|---|---|
| `edit this in Clean OS` | an Apple-ad talking head that lives inside your phone |
| `make a Seoul list` | a voice-over list over fast B-roll and white collage pages |
| `edit this in RESULT style` | a warm podcast edit with navy cards and polaroids |
| `edit this in stan style` | a tool tutorial with your screen behind your head |
| `make an animated explainer` | no camera: a narrator and a world that draws itself |
| `cut these POV clips into a reel` | smart-glasses or GoPro clips cut into a story |
| `edit this in Face RESULT` | RESULT around your face: paper props, polaroids and quote cards beside you, never on you |
| `make a kinetic doc` | a black-and-white archive documentary with one red accent, words popping on as you say them |
| `edit this in Whiteboard` | a split screen: a marker board above draws each thought live, you below |
| `make a Step Deck` | a numbered tips deck: giant italic numerals, word cards and prints cut between your face |
| `edit this as a Product page` | a tool review laid out like a product page: real pictures, rebuilt UI, hairline drawings |
| `edit this in Tactile paper` | your talk on printed paper that moves like stop-motion, with real page folds |
| `edit this in Caption News` | big chunked captions, the keyword on a yellow block, source tags |
| `make a News Package` | you as the anchor of a TV news segment |
| `edit this in Telestrator` | freeze the frame and draw on it like a sports replay |
| `make a Halftone Dossier` | a retro printed case file |
| `edit this in Swiss Grid` | a strict grid poster with one red |
| `make a Data Story` | pencil charts of real, sourced numbers |
| `edit this in Hologram HUD` | a wireframe scan with target boxes |
| `edit this in Paper collage` | key lines turn into vintage paper-and-engraving pictures on one red thread |
| `edit this in Solomon style` | your face full screen with a small box of reaction pictures beside it |
| `edit mine like this reel` | it studies a reel you love and edits yours the same way |

Plus one-word presets: `clean`, `editorial`, `meme`, `cinematic`, `launch`, `kinetic`, `pop`.
</details>

<details>
<summary><b>What you need</b></summary>

- [Claude Code](https://claude.com/claude-code) on a paid Claude plan. ghost-editor itself is free.
- A Mac with Apple silicon. Windows 10/11 is a community port that has not been run on Windows since v0.3.0 (run the shell steps from Git Bash; see [docs/INSTALL.md](docs/INSTALL.md#windows)). Linux and Intel Macs are untested.
- About 4 GB of disk; the install sets up ffmpeg, Node, Python, Whisper and OpenCV.
- A free [Gemini API key](https://aistudio.google.com/apikey) for the B-roll check (the frames it checks go to Google). Without it, that check is skipped.
- An ElevenLabs key, only for the explainer's narrator.

A 60-second reel takes about 15 to 25 minutes of machine time on an M3 MacBook Air.
</details>

<details>
<summary><b>Questions</b></summary>

**How many styles?** 21 named styles in version 0.5.0. Older listings may show 7.

**Is this Leanpub's GhostAI or Ghost's editor?** No. ghost-editor, also written Ghost Editor, edits videos. Leanpub's GhostAI is a set of Claude Code skills for writing books. ghost-editor is not related to the Ghost blogging platform, its editor or the `ghost-editor` npm package.

**Languages?** Tested in English and Russian. The demos are in Russian because I post in Russian.

**Can it make a style that isn't here?** Yes. Describe it or show it a reel and it writes the recipe. That's how the named styles were made.

**Sounds and music?** Mixkit's free library, downloaded during the install, plus a pack of CC0 meme sounds that ships in the repo.

More: [how it works](docs/HOW-IT-WORKS.md) · [every building block](docs/PLAYBOOK.md) · [licences](docs/THIRD_PARTY/README.md)
</details>

---

<p align="center">Code: MIT. The demo clips are me and my reels: watch, don't reuse. Reels you make are yours.<br>
<b>Star it if it saved you an edit. Follow <a href="https://x.com/kurbaitaev">@kurbaitaev</a> for new styles.</b></p>
