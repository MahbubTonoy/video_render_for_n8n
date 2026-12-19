# Implementation references

Checked December 19, 2026. Vendor documentation and account rules can change.

## n8n

HTTP Request: JSON bodies, binary uploads and file responses.
```text
https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/
```
Execute Command availability: self-hosted only, not n8n Cloud. This workflow does not use that node.
```text
https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.executecommand/
```
Binary-buffer access uses the supported helper, rather than decoding n8n's internal binary storage references.
```text
https://docs.n8n.io/code/cookbook/code-node/get-binary-data-buffer/
```
Execution mode, run index and static-data behavior.
```text
https://docs.n8n.io/code/builtin/n8n-metadata/
```

## Cloudflare

Existing text and image models; structured output still needs validation.
```text
https://developers.cloudflare.com/workers-ai/models/llama-3.3-70b-instruct-fp8-fast/
https://developers.cloudflare.com/workers-ai/models/flux-1-schnell/
https://developers.cloudflare.com/workers-ai/features/json-mode/
```
Free allocation, per-model pricing and daily failure behavior. The account's combined usage matters.
```text
https://developers.cloudflare.com/workers-ai/platform/pricing/
https://developers.cloudflare.com/workers-ai/platform/errors/
```

## Rendering / hosting

FFmpeg zoom/pan, fade and overlay documentation.
```text
https://ffmpeg.org/ffmpeg-filters.html
```
Render Free: sleeping, ephemeral files, included hours, bandwidth/build allowances and suspension/billing distinctions.
```text
https://render.com/docs/free
https://render.com/docs/compute-plans
```
Blueprint fields: Docker context/path, explicit free plan, generated environment variables, and disabling auto-deployment.
```text
https://render.com/docs/blueprint-spec
```

## Meta

Meta's official Postman collection documents start, binary upload, finish and status calls. The upload example uses Authorization: OAuth, while Graph calls can use the Page token through the existing Bearer credential.
```text
https://www.postman.com/meta/facebook/documentation/r56bjfd/facebook-api
https://www.postman.com/meta/facebook/documentation/r56bjfd/facebook-api?entity=request-23987686-0b79260c-96bd-49de-875b-6076213785fc
https://github.com/fbsamples/Facebook-Reels-Publishing-API-Postman-Collection
```
Meta's primary Reels guide was not directly fetchable in this research session. The official collection contains older 4–60 second requirements, while other documentation references differ. This kit deliberately uses a 30-second default and a 15–60-second application guardrail; it does NOT assert a universal current 60-second Facebook limit or support 30-minute Reels uploads. Check the current guide and your app's actual acceptance before expanding that range.
```text
https://developers.facebook.com/docs/video-api/guides/reels-publishing/
```
