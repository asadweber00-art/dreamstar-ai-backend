---
title: Dreamstar ZeroGPU Test Provider
emoji: 🎬
colorFrom: indigo
colorTo: purple
sdk: gradio
sdk_version: 6.0.0
python_version: "3.12"
app_file: app.py
startup_duration_timeout: 1h
---

# Dreamstar ZeroGPU test provider

This is a proof-of-connection provider for one short text-to-video test clip. It uses the official Wan2.1 T2V 1.3B Diffusers model (Apache-2.0).

## Important limits
- Text-to-video only; reference-image animation is not implemented here.
- One generated clip is about 5 seconds at 480p.
- This is not the 10–45 minute production renderer. Do not point full story jobs at this proof-of-connection endpoint.
- Hugging Face ZeroGPU free accounts have a limited daily quota. A single test may use most or all of it.
- The model is large and first startup downloads model weights; generation can time out or fail depending on queue/runtime.

## Setup
Create a Gradio Space with ZeroGPU hardware, then upload this folder's files (app.py, requirements.txt, README.md) to the Space. Keep the Space public for the backend connection test.

The backend setting is:
ENGINE_API_URL=hf-space://YOUR_HF_USERNAME/YOUR_SPACE_NAME

The backend uses the Gradio Client and calls the /generate endpoint. Set ENGINE_ACCESS_TOKEN only if the Space is private (a public Space does not need it).

Do not put Hugging Face tokens in the frontend or public GitHub files.
