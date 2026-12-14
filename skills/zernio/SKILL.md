---
name: zernio-publish
description: Post, publish, schedule or save as a draft a finished video or Ghost Editor reel on Instagram, TikTok or YouTube Shorts through Zernio. Use when the user says "post this video", "publish this reel", "schedule it for tomorrow", "upload to TikTok", "save it as a draft", "выложи", "опубликуй", "запости", "запланируй", "в черновик", also right after an edit. Editing or exporting alone never triggers publishing.
---

# Post a finished reel with Zernio

Ghost Editor edits; this skill posts the finished file through the user's Zernio MCP connection. No Zernio account is
needed for editing.

**Hard stop.** The turn that receives the request ends with the preview (step 3) and a question. Upload, `create_post`,
`posts_create` and the other write tools run only after the user answers yes in a later message, also when the request
already said "post now" and gave the caption. Read-only calls (`list_accounts`, `accounts_list`) are fine before that.

`$S` is the ghost-editor checkout: two folders up from this file, which is `$S/skills/zernio/SKILL.md` (normally
`~/.claude/skills/ghost-editor`; follow the link when this skill was opened as `zernio-publish`).

## 0. Is Zernio connected?

Look for Zernio tools in this session: `list_accounts` / `create_post` (v2 server, `https://mcp.zernio.com/v2/mcp`) or
`accounts_list` / `posts_create` (v1 server, `https://mcp.zernio.com/mcp`). Use whichever set is there.

None there: still run step 1 (the dry run works offline), then tell the user how to connect, and stop:
- Codex: `codex mcp add zernio --url https://mcp.zernio.com/v2/mcp` then `codex mcp login zernio`, then a new session.
- Claude Code: `claude mcp add --transport http zernio https://mcp.zernio.com/v2/mcp`, then `/mcp` to sign in.
- Others: https://docs.zernio.com/mcp/setup
Never ask for an API key or password in chat.

## 1. Dry run (always first)

```bash
python3 $S/scripts/publish_prep.py "<final.mp4>" --platforms instagram,tiktok,youtube --mode draft \
  [--caption "…" | --caption-file F] [--title "YouTube title"] [--mode schedule --when "2026-12-15 10:00" --tz America/Los_Angeles]
```

- The video is the final render (`<name>.mp4` from `finals.py render`), never a preview or a source take. Several
  finals: ask which one.
- Caption: the user's own text, passed through exactly. With none given, the script reads `<name>.caption.txt` next to
  the video. Write the user's caption into that file when they give it, so it travels with the reel. Do not invent a
  caption: offer one only if asked, and show it.
- Mode: `draft` unless the user said schedule (a time) or post now. Turn "tomorrow 10 am" into a date, time and IANA
  time zone.
- It writes `<name>.post.json` and prints the preview. Fix any FAIL line before going on. "dry run" / "just show me"
  from the user: stop here. If the script cannot run, build the same preview by hand (ffprobe for size and length);
  never skip the preview.

## 2. Pick the accounts

`list_accounts` (v2) or `accounts_list` (v1); follow cursors. Match the platform and handle the user named. Missing or
ambiguous: leave that platform out and say so. Never connect or add accounts.

## 3. The user approves

Show per platform: file, handle, exact caption, YouTube title, mode and time (with zone), then ask "Post this?" and end
the turn. Only an explicit yes in the user's next message continues to step 4. A standing "don't post" instruction
wins. Uploading the file to Zernio counts as sending it out, so it waits for the same yes.

## 4. Upload the video once

- v2: `create_media_upload` (filename, contentType = the `mime` in post.json, size), then `PUT` the file to `uploadUrl`
  with that same `Content-Type` and no Authorization header:
  `curl -sf -X PUT -H "Content-Type: video/mp4" --data-binary @"<final.mp4>" "$UPLOAD_URL"` (expect an empty 200).
  If the server lists `complete_media_upload`, call it as its schema says. Use the returned `publicUrl`.
- v1: `media_get_media_presigned_url` (same fields, then the same PUT) when the tool exists; otherwise
  `media_generate_upload_link`, give the user the link to drop the file on, then `media_check_upload_status`.
- Keep signed URLs out of messages and logs. Reuse the one `publicUrl` for every platform.

## 5. Create the post

Take the arguments from `<name>.post.json`, replace `<publicUrl>` and the account ids:

- v2 `create_post`: `content`, `mediaItems: [{url, type: "video"}]`, `platforms: [{platform, accountId}]` (YouTube's
  title goes in that target's `platformSpecificData.title`; the root `title` is not used), and exactly one of `isDraft: true` | `scheduledFor` + `timezone` | `publishNow: true`.
  A `scheduledFor` in the past publishes AT ONCE: recheck the time just before the call. HTTP 207 means only some
  platforms worked: read each platform's status. Before the first real call, `validate_post` via `search_operations`
  + `call_operation` when available.
- v1 `posts_create`, once per platform: `platform`, `account_id`, `content`, `media_urls`, `title` for YouTube, and
  `is_draft=true` | `publish_now=false` with `schedule_minutes` recomputed from the approved time right before the
  call (never the default 60) | `publish_now=true`.

## 6. Report

`get_post` / `posts_get` for each id: the real status (draft, scheduled, published, failed), the time and the link.
A timeout or partial failure: look it up with `list_posts` / `posts_list` before any retry. Never send a platform
twice.
