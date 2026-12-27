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

EXPERIMENTAL COMBINED HUGGING FACE ZEROGPU SPACE:
- A combined Gradio Space source is in hf_zerogpu_space/; it hosts the Dreamstar FastAPI backend and the Wan2.1 test model together, avoiding the paused Docker backend.
- Create a new Hugging Face Space named dreamstar-ai-studio-gpu under account asadullah89. Choose Gradio SDK. Then select ZeroGPU hardware in Space Settings.
- In Hugging Face Settings > Access Tokens, create a write token. In this GitHub repository, add it as Actions secret HF_TOKEN (Settings > Secrets and variables > Actions). Never paste the token into chat or source code.
- In the new Space's Settings > Variables and secrets, add APP_ACCESS_KEY with a long private value. Enter the same value in Dreamstar's backend access-key setting.
- Run the GitHub Actions workflow named Deploy Dreamstar ZeroGPU Space. It uploads the combined Space files automatically.
- Frontend default API URL is https://asadullah89-dreamstar-ai-studio-gpu.hf.space/api/generate.
- Call POST /api/test-engine with X-API-Key and an optional JSON prompt. It attempts one approximately 5-second, 480p text-to-video sample.
- This is only a connection proof. It does not support reference-image animation or full 10–45 minute film rendering. Free ZeroGPU daily quota is limited; one test may use most or all of it.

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
