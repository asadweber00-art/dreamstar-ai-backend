# DREAMSTAR AI STUDIO — 30–45 Minute Feature-Film Engine (Core v0.3)

This build improves the orchestration backend: 30–45 minute validation, story-beat scene planning, per-shot prompts, persistent SQLite job status, retry handling, MP4 validation, FFmpeg assembly, health diagnostics and a static `/generated` output route.

## Non-negotiable output target
- 30 minutes = 1,800 seconds (180 scenes at 10 seconds each)
- 45 minutes = 2,700 seconds (270 scenes at 10 seconds each)
- Short shots are internal components only; the intended output is one feature-length MP4.

## Critical limitation — not a live generator until GPU is connected
This package is the backend/orchestration layer. It does not bundle model weights or GPU compute. Actual rendering requires a reachable external service configured with `ENGINE_API_URL`. No free always-on GPU endpoint is included or guaranteed. The health endpoint reports this honestly. Voice profile IDs can be saved and forwarded in the generation request, but voice synthesis, music, sound effects and lip-sync are not implemented in this version. A compatible audio provider must be added before these features can produce sound. Audio supplied by the video provider is retained; clips without audio receive a silent track so mixed clips can be assembled reliably.

## Compatible GPU provider contract
`POST {ENGINE_API_URL}/generate` accepts JSON: `prompt`, `image`, `ratio`, `duration`, `quality`, `sceneNumber`, `totalScenes`, `storyDurationMinutes`, `storyBeat`, `characterBible`, `voiceProfiles`.
Return either `{ "videoUrl": "https://.../clip.mp4" }` or `{ "jobId": "..." }`. For async jobs, `GET {ENGINE_API_URL}/status/{jobId}` must return `status` and eventually `videoUrl`.

## Run
```bash
pip install -r requirements.txt
export APP_ACCESS_KEY='your-secret'
export ENGINE_API_URL='https://your-compatible-gpu-provider'
uvicorn dreamstar_engine.app:app --host 0.0.0.0 --port 7860
```
Docker includes FFmpeg. Mount persistent storage at `/data` to retain jobs and outputs.

## API
`POST /api/generate` with `X-API-Key` and JSON:
```json
{
  "prompt": "A cinematic 3D cartoon adventure...",
  "image": null,
  "ratio": "16:9",
  "storyDurationMinutes": 30,
  "quality": "1080p",
  "sceneSeconds": 10,
  "characterBible": "Sheru: ...; Bunty: ...",
  "voiceProfiles": {}
}
```
Poll `GET /api/status/{jobId}`. Final video is served under `/generated/{jobId}/dreamstar_final.mp4`.

## Validation
Run `pytest -q`. Planner tests confirm exact 30- and 45-minute scene totals. An end-to-end render test still requires a real compatible GPU provider and has not been claimed as passed.
