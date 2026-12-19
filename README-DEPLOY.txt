DREAMSTAR AI STUDIO — BACKEND DEPLOYMENT

Repository: asadweber00-art/dreamstar-ai-backend
Dockerfile listens on port 7860 and installs FFmpeg.
The application code is in dreamstar_engine/.

REQUIRED SERVER ENVIRONMENT VARIABLES:
- APP_ACCESS_KEY: a long private key chosen by the owner.
- ENGINE_API_URL: base URL for a compatible video provider exposing POST /generate and GET /status/{job_id}.
- ENGINE_ACCESS_TOKEN: provider token, if required.
- OUTPUT_DIR: defaults to /data/generated.

DEPLOYMENT CHECK:
1. Deploy this repository as a Docker web service on a host that supports Docker and FFmpeg.
2. Set the private environment variables above in that host's dashboard.
3. Open /health. Confirm engineConfigured=true, ffmpeg=true, and readyForRendering=true.
4. In Dreamstar's Generation settings, set the API URL to https://YOUR-HOST/api/generate and the backend access key to APP_ACCESS_KEY.
5. Run a short provider test before attempting a 30–45 minute feature film.

FEATURE-FILM TARGET:
- 30 minutes at 10-second scenes = 180 scenes.
- 45 minutes at 10-second scenes = 270 scenes.
- 4K (3840x2160) is the final export/upscale target. For a 4K request, scene clips are requested at 1080p then upscaled during final assembly.
- Existing audio in provider clips is retained during assembly; clips without audio receive a silent track to keep concatenation compatible. Voice profile IDs are passed through to the video provider, but this backend does not itself synthesize character voices, music, or sound effects. Those features require a separate compatible audio provider/workflow and are not active yet.

IMPORTANT HONEST LIMITS:
No GPU video provider is bundled or configured by this repository. Without a working ENGINE_API_URL and any required token, generation returns an error instead of pretending a video exists.
A free GPU host, unlimited generation, persistent storage, or native 4K generation cannot be guaranteed. Upscaling 1080p to 4K does not add native detail.
