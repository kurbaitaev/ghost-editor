---
name: zernio-publish
description: Prepare, draft, schedule or publish a finished Ghost Editor reel to Instagram, TikTok or YouTube Shorts through Zernio. Use for explicit posting requests, including after an edit. Editing or exporting alone never triggers publishing.
---

# Publish a finished reel

Use the existing Zernio MCP connection. If unavailable, provide a local preview and point to [connection instructions](https://docs.zernio.com/mcp). Never ask for credentials in chat. No account is needed for editing.

1. Use the selected final video. For a combined request wait for Ghost Editor’s final checks. If several cuts exist, resolve which one before upload. Never use a source take or preview by default.
2. Find destinations with `accounts_list` (filter by platform, follow cursors). Match the intended profile and handle. If missing or ambiguous, leave that destination pending. Never connect extra accounts automatically.
3. Preview the filename, platform, handle, exact caption, YouTube title, visibility and mode for each destination. Use the user's text or approved writing workflow. Resolve relative times to a future date, local time and time zone. For a preview only, stop locally. Before uploading, ensure the user authorized external transfer. Require explicit approval of the final preview before scheduling or publishing. Respect any standing hold on posting.
4. Reuse an authorized direct video URL if available. Otherwise call `media_get_media_presigned_url` with filename, MIME type and byte size. PUT the file once to uploadUrl with the identical Content-Type and no authorization header. Check for success before using publicUrl. Keep signed URLs out of logs. Reuse the uploaded file for all approved targets.
5. Inspect the current connector schema. Verify the requested reel/short format, visibility and any required platform options. If unavailable, stop for that target and report what is missing. Use `validate_post` when available with approved media only (it fetches URLs and does not verify account ownership).
6. Call `posts_create` once per approved destination with platform (`instagram`, `tiktok` or `youtube`), account_id, content, media_urls and, for YouTube, title. Set exactly one mode:
   - Explicit remote draft: is_draft=true. Verify the saved destination.
   - Schedule: publish_now=false, is_draft=false and explicit schedule_minutes. Recalculate from the approved instant immediately before each call. Never rely on the default delay. If the time passed or cannot be represented accurately, stop.
   - Immediate: publish_now=true only after explicit approval to post now.
7. Record each returned ID and check `posts_get`. Report actual status, scheduled time and links when available. On timeout or partial failure, reconcile via `posts_list` by account, time and content before any retry. Never resubmit successful or uncertain destinations.
