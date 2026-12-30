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

# Dreamstar AI Studio — experimental HunyuanVideo 1.5 build

This Space hosts the Dreamstar FastAPI backend and an experimental HunyuanVideo 1.5 text-to-video quality test.

## Setup required in Space Settings
1. Select ZeroGPU hardware.
2. Add a Space Secret named APP_ACCESS_KEY with a long random value you keep private.
3. Keep the Space public only if you are comfortable with its source being public; the API remains protected by APP_ACCESS_KEY.

## Current honest limitations
- The experimental provider uses the HunyuanVideo 1.5 480p text-to-video checkpoint with 30 denoising steps.
- This is a short quality comparison test, not native 4K output or the 10–45 minute production renderer.
- HunyuanVideo 1.5 has higher memory and runtime requirements than the previous Wan2.1 1.3B test. Free ZeroGPU quota and per-call runtime limits may prevent a successful run.
- Reference-image animation, 4K super-resolution, voice, music and sound effects are not enabled in this experimental provider.
- Do not mark the production engine Ready until a real test MP4 is returned successfully and visually checked.

The backend API is at /api/generate, /api/status/{job_id}, /health and /api/test-engine. The model demo is mounted at /studio.
