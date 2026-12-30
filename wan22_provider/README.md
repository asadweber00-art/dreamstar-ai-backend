# Dreamstar Wan2.2 Provider (production candidate)

This is a separate provider adapter for a compatible persistent CUDA GPU host. It is deliberately not wired into the currently deployed free ZeroGPU demo.

## Model

- Base model: Wan-AI/Wan2.2-TI2V-5B-Diffusers
- License: Apache 2.0 on the official model card.
- Supports text-to-video and image-to-video.
- Official model card describes 720p at 24 fps. The official reference implementation reports a 5-second 720p clip can take under 9 minutes on a consumer GPU without specific optimizations.
- Diffusers pipeline support and exact model revision must be validated on the target host before production.

## Hardware and hosting

Use a CUDA GPU with enough VRAM for the 5B model and activations. The official Wan instructions cite a 24 GB GPU as the straightforward 720p configuration. CPU offload is enabled by default but can make rendering slower. A persistent disk is required for outputs and scene recovery.

This cannot run as a dependable full-film service inside the current free Hugging Face ZeroGPU function: the function is capped at 110 seconds and the free account quota is 5 GPU minutes/day. Do not set this provider as production until a real end-to-end test succeeds.

## Run

Build this directory's Dockerfile on a CUDA-capable host, attach persistent storage at /data, and set:

- WAN_PROVIDER_API_KEY: random secret, at least 32 characters
- WAN_OUTPUT_DIR: persistent output directory (default /data/wan22)
- WAN_MODEL_ID: optional model revision override
- WAN_STEPS: default 50
- WAN_CPU_OFFLOAD: default true

Then set the Dreamstar backend's ENGINE_API_URL to this provider's base URL and ENGINE_ACCESS_TOKEN to the same secret. The Dreamstar orchestrator calls POST /generate and downloads the returned /videos/{file}.mp4 with Bearer authentication.

## API

- GET /health — provider and GPU diagnostics
- POST /generate — JSON with prompt, optional one-image data URL, duration (6–10), ratio
- GET /videos/{filename} — authenticated MP4 download

The adapter uses one reference image per scene when supplied. The same image is passed to each planned scene by the current orchestration layer; future character continuity work should evolve this to per-scene reference/keyframe conditioning rather than assuming one still guarantees identity across a full film.
