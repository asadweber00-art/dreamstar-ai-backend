DREAMSTAR AI STUDIO — BACKEND DEPLOYMENT

Repository: asadweber00-art/dreamstar-ai-backend
Dockerfile listens on port 7860 and installs FFmpeg.
The deployed application entry point is dreamstar_engine.app:app.

SUPPORTED STORY LENGTHS:
10, 15, 20, 25, 30, 35, 40 and 45 minutes.
At 10-second scene length these require 60, 90, 120, 150, 180, 210, 240 and 270 scenes respectively.

REQUIRED SERVER ENVIRONMENT VARIABLES:
- APP_ACCESS_KEY: a long private key chosen by the owner.
- ENGINE_API_URL: base URL for a compatible video provider exposing POST /generate and GET /status/{job_id}; for the experimental ZeroGPU test only use hf-space://OWNER/SPACE.
- ENGINE_ACCESS_TOKEN: provider token, if required.
- OUTPUT_DIR: defaults to /data/generated.

EXPERIMENTAL HUGGING FACE ZEROGPU TEST:
- Source files are in zerogpu_provider/ (Gradio Space, Wan2.1 T2V 1.3B).
- Create a separate Gradio Space with ZeroGPU hardware and upload zerogpu_provider/app.py, requirements.txt and README.md.
- Set the backend ENGINE_API_URL to hf-space://YOUR_USERNAME/YOUR_SPACE_NAME.
- Set ENGINE_ACCESS_TOKEN only if the Space is private; never put HF tokens in the frontend or repository.
- Rebuild/redeploy the backend so gradio_client is installed.
- Call POST /api/test-engine with X-API-Key and an optional JSON prompt. It attempts one approximately 5-second, 480p text-to-video sample.
- This is only a connection proof. It does not support image-to-video or full 10–45 minute film rendering. A free ZeroGPU account has a small daily quota and a test may use most or all of it.

DEPLOYMENT CHECK:
1. Deploy this repository as a Docker web service on a host that supports Docker and FFmpeg.
2. Set APP_ACCESS_KEY and provider variables privately in that host's dashboard.
3. Open /health. Confirm accessKeyConfigured=true, engineConfigured=true, ffmpeg=true, and readyForRendering=true.
4. In Dreamstar's Generation settings, set the API URL to https://YOUR-HOST/api/generate and the backend access key to APP_ACCESS_KEY.
5. Run a short provider test before attempting a feature-length film.

QUALITY:
The backend accepts 720p, 1080p and 4K final export. For a 4K request, scene clips are requested at 1080p then upscaled during final assembly. Upscaling does not create native 4K detail.

AUDIO:
Existing audio in provider clips is retained during assembly; clips without audio receive a silent track. Voice profile IDs are forwarded, but this backend does not synthesize character voices, music or sound effects yet. A separate audio provider/workflow is required.

IMPORTANT HONEST LIMITS:
No GPU video provider is bundled or configured by this repository. Without a working ENGINE_API_URL and any required token, generation returns an error instead of pretending a video exists.
A free GPU host, unlimited generation, persistent storage, or native 4K generation cannot be guaranteed.
