# Validation report — December 19, 2026

## Checks actually performed

- Parsed the generated workflow JSON, checked unique node names/IDs and all connection targets.
- Compiled all 16 JavaScript Code node bodies and all 20 n8n field expressions with Node.js.
- Passed **38 local workflow behavior/structure checks**, including nested AI response parsing, topic-array handling, source attribution, future-source rejection, evergreen fallback, duration guardrails, source history, manual-publishing safeguards, upload-host validation and publication-state checks.
- Passed **16 Python API/renderer tests**, including authentication, invalid jobs, request-key idempotency, concurrency limits, no download before completion, mixed Bangla/English font handling and layout overflow rejection.
- Exercised a real local renderer API path: authenticated job creation, polling, actual FFmpeg rendering, authenticated MP4 and cover download, and rejection of an unauthenticated video download. No renderer mock was used for this integration check.
- Inspected the generated storyboard cards visually, including Bengali conjuncts, punctuation, English text and the original logo. A mixed-script font fallback was corrected during validation.
- Probed the actual sample MP4: **30.000 seconds; 720 × 1280; H.264; 30 fps; yuv420p; AAC silent audio; approximately 4.7 MB**. It is a real encoded video, not a renamed image or HTML file.
- Parsed the Render YAML and confirmed that the service selects `plan: free` and no paid database/disk.

The sample is an evergreen automation tip with a programmatic brand graphic. It does not claim to be a current news item or a live Cloudflare-generated image.

## Not tested or deployed

- Importing/executing inside YOUR n8n instance.
- Live Cloudflare generation using your account and free quota.
- Building/deploying the Docker image on your Render account.
- Runtime performance and reliability under Render Free's CPU/RAM limits.
- Facebook Page-token permissions, byte-upload acceptance, processing or public visibility for your app and Page.
- Native behavior of n8n's IF/Wait nodes and credential wiring in a live n8n execution. Local tests mock node context; they do not replace a full end-to-end workflow test.
- 30-minute videos, AI voiceover, music, other social-network publishing or transactional exactly-once delivery.

No third-party API tokens were used or embedded. The import is inactive, `publish_enabled=false`, and `allow_manual_publish=false`. Inspect initial drafts and perform a deliberate live test before enabling daily publication.

## Repeat local tests

From this kit's root:

```bash
node tests/test_workflow.js
# Python tests additionally need httpx for FastAPI TestClient.
pip install -r renderer/requirements.txt httpx
python tests/test_renderer.py
```

Rendering locally also needs FFmpeg, ffprobe, Noto Sans Bengali, Noto Sans and RAQM support. The supplied Dockerfile installs the runtime dependencies; no font binaries are distributed in this kit.

## Voiceover upgrade
See VOICEOVER_UPGRADE.md for the new validation results; earlier silent-video results below/above refer to the original version.
