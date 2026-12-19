# Mahbub Tonoy — Bangla animated Reels

This kit contains a NEW n8n workflow plus the small video-rendering service it calls.
Keep your existing image-post workflow unchanged.

## What is included

- `mahbub_tonoy_animated_reels_n8n.json`: import into n8n.
- `renderer/`: the actual Python + FFmpeg renderer, with your original logo assets.
- `render.yaml`: a Render Blueprint explicitly using **Free** compute.
- `examples/`: a sample Bangla storyboard and caption.
- `tests/`: local workflow and renderer tests.
- `VALIDATION.md`: exactly what was and was not tested.
- `SOURCES.md`: technical documentation used for this implementation.

**Important: the JSON file is not a hosted video-generation service.** Deploy the companion renderer once. No service has been deployed in your accounts. n8n Cloud cannot run an Execute Command node, so this workflow uses HTTP requests and works with either n8n Cloud or self-hosted n8n after the renderer is reachable.

## Video format and the 30-minute ceiling

You specified a maximum length of 30 minutes. This implementation makes **30-second short Reels by default**, not 30-minute long-form videos. Its editable range is **15–60 seconds**, intentionally conservative for the Facebook Reels API and small free hosting. Do not change the duration to 1800: validation will stop it.

Five scenes, 9:16 portrait, 720 × 1280 pixels by default, 30 fps, H.264 MP4, properly rendered Bangla headings and short supporting lines. The background gently moves, text enters and scenes fade. Set `video_width=1080` only after testing your renderer's resources.

**This version is silent.** It includes a silent AAC audio track, not a Bangla voiceover or music. It does not use copyrighted background music, scraped voices or a paid TTS API. On-screen scene text is not speech transcription.

## Brand and editorial rules

The renderer uses your actual uploaded Mahbub Tonoy logo, without redrawing or stretching it. Colors are taken from the pack: `#111C31`, `#152139`, `#356BFF`, `#7D9FFF`, white and the supplied muted subtitle color. The logo's existing lettering is unchanged. Bangla type is drawn with a shaping-capable renderer, not by FLUX. The Docker image installs fonts from its package repository; font files are not included in this kit.

The workflow reads Cloudflare Blog, GitHub Changelog, n8n Blog and web.dev feeds. It picks the newest suitable unseen item within 72 hours. This is not an exhaustive news search. RSS text may be incomplete. The writing prompt forbids invented facts, prices, release dates, experiences and exaggerated clickbait. Article publication time is not automatically treated as the event date. Source link and publication date are appended by code, not invented by the model.

No eligible story means a clearly labelled evergreen developer tip. AI can still make mistakes; review early drafts and the source. If source content is inadequate or script validation fails, the run stops instead of publishing a guessed story.

One conceptual background image is requested per Reel. It is NOT a photograph proving the news. If that image request fails, the video falls back to a clean abstract brand graphic; script-generation failures do not silently become publishable content.

## Setup A — Free hosted renderer (usable with n8n Cloud)

### 1. Put the code in a GitHub repository

Create a new repository in your GitHub account; a private repository is fine. Extract this ZIP. Upload its contents so that `render.yaml` is at the top level and `renderer/` is a folder beside it. Do not put the entire extracted folder one level deeper.

Do not upload tokens, passwords, `.env` files or a credential-filled n8n export. The supplied files contain no live credentials. You do not need GitHub Actions.

Your repository should look like:

```text
render.yaml
renderer/
  Dockerfile
  requirements.txt
  app.py
  render_video.py
  assets/
    logo-dark.png
    logo-light.png
mahbub_tonoy_animated_reels_n8n.json
...
```

### 2. Deploy the Blueprint on Render

Log in to Render, select **New → Blueprint**, and connect that repository. The supplied `render.yaml` defines one Docker web service on the **Free** plan, with no database and no paid disk. Review the displayed service and confirm its price is $0 before creating it. Do not select a paid workspace or paid compute plan.

The Blueprint creates an environment variable named `RENDER_API_KEY`. Once deployment succeeds, open the service's **Environment** area and copy that value privately. It is a secret for your own renderer, not a Cloudflare or Facebook token.

Copy the public service base URL, for example:

```text
https://YOUR-SERVICE.onrender.com
```

Open its `/health` path in your browser. A correct response includes:

```json
{"ok":true,"renderer":"mahbub-tonoy-reels","version":"1.0.0","max_seconds":60}
```

If the dashboard does not offer a Free service for your account, do not buy a plan for this workflow. The alternative is running the supplied Docker container on a computer or server you already have, described below.

### 3. Keep hosting free

Render Free can sleep after inactivity, restart and lose temporary files. It is a hobby/testing option, not a guaranteed production service. This workflow wakes the service, creates one render job, polls it and downloads the MP4 before the publishing wait. It does not depend on a public hosted MP4 URL.

Stay within Render's included hours, bandwidth and build allowances. If no payment method is on file, the documented response to exhausted bandwidth/build allowances is suspension or disabled builds instead of buying more usage. If you already have billing enabled, check its controls rather than assuming a free compute instance prevents every possible charge. Do not enable paid overages. The Blueprint disables automatic redeploys; trigger a deployment deliberately when you update code.

Keep Cloudflare on Workers Free. Its free AI allocation is shared with your image workflow and any other workloads. If a quota is reached, jobs can fail or use the background-art fallback. This is not unlimited free compute.

## Setup B — Existing computer/server instead of Render

You may skip Setup A if you already have a Docker-capable host. From the `renderer` folder:

```bash
# Create a private .env file with a NEW random secret, at least 32 characters.
# Never commit this file.
printf 'RENDER_API_KEY=%s\n' "$(openssl rand -hex 32)" > .env
chmod 600 .env
docker build -t mahbub-tonoy-reels .
docker run -d --name mahbub-tonoy-reels --restart unless-stopped \
  --env-file .env -p 127.0.0.1:10000:10000 mahbub-tonoy-reels
```

Use your existing HTTPS reverse proxy to expose the service to n8n Cloud. Do not assume `localhost` in n8n Cloud points to your laptop. If n8n and the renderer run in separate Docker containers, connect them to the same private Docker network and use the renderer's service name and port. Do not expose an unauthenticated renderer to the internet. The service refuses startup without a sufficiently long secret.

An existing computer must remain on and reachable at execution time. Electricity, internet and existing hosting resources are not newly supplied by this kit.

## n8n setup — import and connect

### 4. Import as a new workflow

In n8n choose **Create Workflow → ... → Import from File**, then select `mahbub_tonoy_animated_reels_n8n.json`. The imported workflow is inactive and publication is off.

### 5. Open Reel Settings

| Field | Value |
|---|---|
| `cloudflare_account_id` | Same Account ID as your working image automation |
| `facebook_page_id` | Same Page ID |
| `renderer_base_url` | Your renderer's HTTPS base URL; no `/health` or `/jobs` suffix |
| `page_name` | Already `Mahbub Tonoy` |
| `duration_seconds` | Keep `30` for your first test |
| `video_width` | Keep `720` for free hosting |
| `facebook_graph_version` | Defaults to the `v26.0` used in your existing supplied workflow; use a supported version for your app |
| `publish_hour` | `7` by default, in Asia/Dhaka |
| `publish_minute` | `0` |
| `publish_enabled` | Keep Boolean `false` |
| `allow_manual_publish` | Keep Boolean `false` |

Do not paste any tokens into Reel Settings. Tokens belong in n8n Credentials.

### 6. Select your existing Cloudflare credential

In **Generate Reel Script** and **Generate Background Art**, select your existing Cloudflare AI Header Auth credential:

```text
Name: Authorization
Value: Bearer YOUR_CLOUDFLARE_TOKEN
```

The Cloudflare Browser/Browser Run credential from your image workflow is NOT needed for this renderer. Leave the old image workflow unchanged.

### 7. Create the renderer credential

Open **Start Render Job**. Under Authentication select Generic Credential Type → Header Auth → Create New Credential.

```text
Credential display name: Mahbub Reel Renderer
Name: Authorization
Value: Bearer YOUR_RENDER_API_KEY
```

Replace `YOUR_RENDER_API_KEY` with the environment-variable value from your Render service or `.env` file. Keep one space after `Bearer`.

Select that SAME credential in:

- Start Render Job
- Check Render Job
- Download Reel

**Wake Renderer** only checks a non-sensitive health endpoint and requires no credential.

### 8. Select your existing Facebook credential

Select your existing Facebook Page Header Auth credential in:

- Start Facebook Reel
- Finish Facebook Reel
- Check Facebook Status

These three nodes use:

```text
Authorization: Bearer YOUR_PAGE_ACCESS_TOKEN
```

### 9. Create the upload-specific Facebook credential

Meta's byte-upload example uses an `OAuth` authorization scheme. Open **Upload Reel Bytes** and create a separate Header Auth credential:

```text
Credential display name: Facebook Reels Upload
Name: Authorization
Value: OAuth YOUR_PAGE_ACCESS_TOKEN
```

Use the SAME Page access token as before, but put `OAuth` rather than `Bearer` before it. This does not require a new Facebook account or another token purchase. Keep one space after `OAuth`.

This credential is selected only in **Upload Reel Bytes**. Never post tokens in screenshots or messages. Page permissions, app mode/review, eligibility and token validity still apply.

## Preview first

### 10. Run Manual Preview

Keep BOTH switches false:

```text
publish_enabled = false
allow_manual_publish = false
```

Run the workflow from **Manual Preview**. The wait/check loop will repeat while the renderer works. Inspect **Prepare Storyboard** for the Bangla text, caption, hashtags and original source. At **Preview Reel**, open the **Binary** tab and download `data` to watch the MP4.

The Publishing Gate stops before any Facebook call when publishing is off. With manual publication off, manual runs remain previews even if scheduled publishing is enabled.

Do not execute Facebook upload/publishing nodes individually to preview: individual node execution can bypass the earlier gate. Preview by running the workflow from its manual trigger.

### 11. Optional controlled live test

Only after reviewing the draft, set BOTH `publish_enabled=true` and `allow_manual_publish=true`. A full manual execution then publishes a real Reel immediately. Afterwards set `allow_manual_publish=false` again.

Do not use retries as a shortcut if a Facebook request timed out: the request may have succeeded remotely. Inspect the video ID and your Page before another attempt.

### 12. Activate daily posting

For unattended scheduled posting:

```text
publish_enabled = true
allow_manual_publish = false
```

Publish/activate the workflow. Its trigger starts at **6:30 AM Asia/Dhaka**, and its publishing wait targets **7:00 AM**. Rendering/network delays and Facebook processing can make the Reel visible later. If preparation finishes after the target, the wait is already in the past and the upload proceeds.

The existing image automation remains independent. Both will target 7:00 AM unless you change the Reel timing. To change the Reel schedule, edit both the trigger time and the publishing-hour/minute settings, keeping preparation before publication.

## Troubleshooting

| Problem | Check |
|---|---|
| Error at Check Settings | Replace the account ID and renderer URL placeholders; duration is in seconds |
| Wake Renderer returns HTML or errors | Deployment must be live; use the base URL of the supplied service, not the Render dashboard URL |
| 401 on renderer nodes | Renderer credential must match `RENDER_API_KEY`, including `Bearer ` prefix |
| Renderer unavailable/404 job | Free service may have restarted and lost its job; rerender only if Facebook publication has not begun |
| 429 renderer busy | There is one render slot; stop overlapping runs and let the current job finish |
| Invalid AI JSON or long text | Inspect Generate Reel Script; regenerate shorter, factual copy rather than removing validation |
| Artwork fails | A clean abstract brand background is used instead; it does not bypass script validation |
| Missing fonts/RAQM | Deploy the supplied Dockerfile, not a bare Python service |
| Cloudflare quota error | Check combined account usage and wait for its free allowance reset; do not upgrade just for this workflow |
| Facebook upload authorization error | Upload Reel Bytes uses `OAuth TOKEN`; the three graph nodes use `Bearer TOKEN` |
| Facebook status remains pending | Inspect that video's ID on Facebook; do not blindly republish |
| Same story as the image post | These are separate workflows with separate histories; cross-workflow deduplication is not included |

## Limits you should know

No voiceover, music, long-form 30-minute rendering, Instagram publishing, YouTube publishing or TikTok publishing is included. The resulting MP4 can be reused manually on other platforms subject to their requirements.

Duplicate protection is best effort: it uses n8n static data, saved after successful active executions, not manual tests. It is not a transaction or an exactly-once guarantee. Running duplicate workflow copies, simultaneous executions, token failures or uncertain network responses needs manual inspection. Only confirmed published Reels are added to the normal history. The API's publication confirmation does not by itself prove that every viewer can see the post; check Page visibility during your live test.

The code and a real video were checked locally. Deployment on your account, n8n execution and live Cloudflare/Meta calls have NOT been tested with your credentials.
