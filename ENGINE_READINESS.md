# Dreamstar AI Studio — Engine Readiness

Last reviewed: 2026-12-30

## Current verified state
- Backend API and multi-scene orchestration code are present.
- Story planner supports 10, 15, 20, 25, 30, 35, 40 and 45 minute plans.
- Resume endpoint and scene-recovery logic are implemented; saved scene recovery requires durable storage.
- FFmpeg assembly can upscale completed renders to 720p, 1080p or 4K output. This is output upscaling, not native 4K generation.
- CI validates Python syntax, frontend JavaScript syntax, scene planning, duration constraints and character-bible propagation.
- The current ZeroGPU adapter is a short experimental HunyuanVideo 1.5 text-to-video test only. It is not the production feature-film provider.

## Production blockers
1. No production GPU provider is connected to the feature-film API.
2. The ZeroGPU test adapter is not accepted by the production generation route.
3. The test model is text-to-video only; reference-image conditioning is not wired into the model call.
4. Voice synthesis, music generation and sound-effects generation are not implemented.
5. Persistent storage is not confirmed on the current Space; /tmp is ephemeral and cannot guarantee scene recovery after restart.
6. The current ZeroGPU function has a 110-second runtime ceiling. The free shared quota is insufficient for a dependable 10–45 minute feature-film service.

## Model review

### Preferred production candidate to prototype: Wan2.2 TI2V-5B
- Official model card lists Apache 2.0.
- Supports text-to-video and image-to-video at 720p/24fps.
- Official instructions specify at least 24GB VRAM for 720p inference.
- Requires native Wan2.2 runtime integration; do not assume the Diffusers pipeline is a drop-in solution.
- Must pass a real GPU inference, quality, runtime, memory and global-use test before selection.
- Official model: https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B

### Not selected as worldwide production default: HunyuanVideo 1.5
Its community license has territorial restrictions excluding the EU, UK and South Korea. It may remain an experimental test only, not the worldwide app's sole production engine.

### Not feasible on the current free ZeroGPU setup: LTX-2.5
It supports text/image/video and audio workflows, but the official pipeline uses a 22B distilled transformer plus a large text encoder and other components. Hardware requirements and ZeroGPU time/quota constraints make it unsuitable as a dependable free 110-second Space backend without a separate successful optimization and GPU test. The LTX-2.x Community License also has a $10M annual revenue threshold for no-cost commercial production use.

## Honest readiness rule
The app must display Engine not connected until a production provider passes a real end-to-end generation test. A successful syntax check, health endpoint, model download, or short demo does not prove feature-film generation or cinematic quality.