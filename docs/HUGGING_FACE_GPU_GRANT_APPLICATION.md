# Hugging Face Community GPU Grant — Dreamstar AI Studio

## Application type
Personal project

## Proposed Space title
Dreamstar AI Studio — Open-Source Animated Story & Video Generation Demo

## Discussion title
Apply for a GPU community grant: Personal project

## Description of the app
Dreamstar AI Studio is a public, open-source creative AI project for turning written story prompts and an optional reference image into structured animated-film projects. It is intended for independent creators, learners, and small creative teams who want to experiment with AI-assisted storytelling and consistent recurring characters. The project plans scenes, tracks character continuity, orchestrates generated clips, and combines completed clips into a longer film. The long-form target is 30–45 minutes, assembled from many shorter generated scenes. The current public repository contains the application interface and backend orchestration/planning code; a real GPU video-generation model/provider is not connected yet.

## Justification
This is a personal, publicly accessible open-source project, and the developer cannot afford dedicated GPU hardware. GPU access is needed to evaluate and demonstrate open PyTorch video-generation models, measure practical scene-generation limits, and integrate a working inference pipeline with the existing orchestration backend. A community GPU grant would let the project provide a reproducible public demo and share implementation improvements with other creators. The project will clearly disclose model limitations, generation time, queueing, and resource limits; it will not claim unlimited generation or production readiness unless verified.

## Current status (accurate as of 20 December 2026)
- Public source repository: https://github.com/asadweber00-art/dreamstar-ai-backend
- Public web interface: https://asadweber00-art.github.io/dreamstar-ai-backend/
- Backend planning/orchestration and API validation checks are present.
- The backend health check previously reported `engineConfigured: false`.
- No live GPU video model/provider is connected.
- Voice synthesis, music generation, and sound-effects generation are not yet implemented.
- The 30–45 minute duration is a project target; it has not yet been validated by an end-to-end generated film.

## Requested support
Please consider a community GPU grant or guidance toward the smallest suitable ZeroGPU/dedicated-GPU allocation for a public PyTorch-based prototype. The initial goal is to run a short, verifiable inference test, then measure whether the selected model and available quota can support multi-scene film workflows.

## Important scope note
The project is open-source and intended as a free public demo. A GPU grant would provide compute for experimentation and public demonstration; it would not by itself guarantee unlimited video generation, 24/7 availability, or completion of 30–45 minute films. Those capabilities will only be claimed after successful end-to-end testing.
