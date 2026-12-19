# Upgrade your existing working deployment

1. Disable the scheduled Reel workflow temporarily and back up its current settings. Do not change your image workflow.
2. In the existing GitHub repository replace `renderer/app.py`, `renderer/render_video.py`, `renderer/Dockerfile`, `renderer/requirements.txt` and add `renderer/voiceover.py`. Keep assets, existing Render service URL and RENDER_API_KEY unchanged. Commit. Do not upload .git, credentials or .env.
3. In your existing Render service, Environment: set `TTS_PROVIDER=edge` and `TTS_VOICE=bn-BD-PradeepNeural` (or `bn-BD-NabanitaNeural`). Edge is unofficial online synthesis, no API key; availability and permission for publication are not guaranteed. Check Microsoft terms before publishing. For offline, no external TTS service or subscription, set `TTS_PROVIDER=offline`; this uses eSpeak NG, with a robotic Bengali voice. Existing hosting quotas apply. No automatic switch between providers.
4. Manual Deploy > Deploy latest commit. Check /health returns version 1.1.0. Do not create a second Render service.
5. The existing n8n workflow can already generate narrated videos after this deployment (scene body is spoken when narration is absent). For shorter dedicated narration and a guard against silent output, copy the full Code node contents from the supplied JSON into your existing nodes: Create Video Brief, Prepare Storyboard, Inspect Render Status, Preview Reel. No other nodes or credentials need changing. Alternatively import the supplied JSON as a new inactive workflow, re-enter settings/select credentials, and disable the old workflow before activating the new one. Importing a new workflow may reset duplicate history.
6. Keep publish_enabled and allow_manual_publish false. Run Manual Preview, download MP4 from Preview Reel and listen to all five scenes before restoring the original scheduled publishing configuration. Voice errors stop the job; shorten narration if it exceeds the scene timing guard. Use 30 seconds and 720p initially.

The renderer sends only narration text to the online provider when Edge is selected. Offline mode does not send narration outside the renderer. The offline sample is not representative of neural voice quality.

Local validation: 38 workflow checks, 16 renderer tests, and actual 30-second 720x1280 H.264/AAC video rendered with local eSpeak (not the Docker eSpeak NG binary). ffmpeg volume check measured mean -19.2 dB, peak -1.1 dB. No live Edge, Docker build, Render, Cloudflare, Facebook or n8n account testing performed for this upgrade.

Edge library: https://github.com/rany2/edge-tts ; offline engine: https://github.com/espeak-ng/espeak-ng
