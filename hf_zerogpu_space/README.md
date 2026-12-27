---
title: Dreamstar AI Studio
emoji: 🎬
colorFrom: indigo
colorTo: purple
sdk: gradio
sdk_version: 6.0.0
python_version: "3.12"
app_file: app.py
startup_duration_timeout: 1h
---

# Dreamstar AI Studio — experimental ZeroGPU build

This Space hosts the Dreamstar FastAPI backend and a Gradio ZeroGPU Wan2.1 text-to-video test provider in one service. It is intended to prove that the app can reach a real video model without a paid Docker/Render host.

## Setup required in Space Settings
1. Select ZeroGPU hardware.
2. Add a Space Secret named APP_ACCESS_KEY with a long random value you keep private.
3. Keep the Space public only if you are comfortable with its source being public; the API remains protected by APP_ACCESS_KEY.

## Current honest limitations
- The GPU provider creates one approximately 5-second, 480p text-to-video test clip.
- Free ZeroGPU quota is limited; a single generation can use most of the daily free quota.
- Reference-image animation and 10–45 minute film rendering are not enabled on this experimental provider.
- Do not mark the production engine Ready until a real test MP4 is returned successfully.

The backend API is at /api/generate, /api/status/{job_id}, /health and /api/test-engine. The Gradio model demo is mounted at /studio.
