# Dreamstar AI Studio — Engine Readiness

Last reviewed: 2026-12-30

## Current verified state
- Backend API and multi-scene orchestration code are present.
- Story planner supports 10, 15, 20, 25, 30, 35, 40 and 45 minute plans.
- Resume endpoint and scene-recovery logic are implemented; saved scene recovery requires durable storage.
- FFmpeg assembly can upscale completed renders to 720p, 1080p or 4K output. This is output upscaling, not native 4K generation.
- CI validates Python syntax, frontend JavaScript syntax, scene planning, duration constraints and character-bible propagation.
- The current ZeroGPU adapter remains a short experimental HunyuanVideo 1.5 text-to-video test only. It is not the production feature-film provider.
- A separate Wan2.2 TI2V-5B provider adapter and CUDA Dockerfile have now been added under `wan22_provider/`. It supports text-to-video and one reference image per scene, 6–10 second scenes, and 24fps. It is a deployment candidate only; it has not yet completed a real GPU inference test.
- Backend readiness now fails closed unless a live production provider reports ready, FFmpeg is present, output storage is writable, a strong API key exists, and persistent storage is explicitly confirmed.

## Production blockers
1. No production GPU provider is deployed or connected to the feature-film API. The Wan2.2 adapter is code-complete as a candidate, not live.
2. The ZeroGPU test adapter is not accepted by the production generation route; the Wan2.2 Docker provider needs a compatible persistent CUDA host.
3. The current deployed test model is text-to-video only. Reference-image support exists in the separate Wan2.2 candidate but is not yet GPU-verified.
4. Voice synthesis, music generation and sound-effects generation are not implemented.
5. Persistent storage is not confirmed on the current Space; /tmp is ephemeral and cannot guarantee scene recovery after restart.
6. The current ZeroGPU function has a 110-second runtime ceiling and free personal accounts receive 5 GPU minutes/day. This cannot provide a dependable 10–45 minute feature-film service.

## Model review

### Preferred production candidate to prototype: Wan2.2 TI2V-5B
- Official model card lists Apache 2.0.
- Supports text-to-video and image-to-video at 720p/24fps.
- Official instructions specify at least 24GB VRAM for 720p inference.
- A separate Diffusers-based adapter has been added in `wan22_provider/`; it still needs a successful container build and real GPU validation.
- Must pass a real GPU inference, quality, runtime, memory and global-use test before selection.
- Official model: https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B

### Not selected as worldwide production default: HunyuanVideo 1.5
Its community license has territorial restrictions excluding the EU, UK and South Korea. It may remain an experimental test only, not the worldwide app's sole production engine.

### Not feasible on the current free ZeroGPU setup: LTX-2.5
It supports text/image/video and audio workflows, but the official pipeline uses a 22B distilled transformer plus a large text encoder and other components. Hardware requirements and ZeroGPU time/quota constraints make it unsuitable as a dependable free 110-second Space backend without a separate successful optimization and GPU test. The LTX-2.x Community License also has a $10M annual revenue threshold for no-cost commercial production use.

## Honest readiness rule
The app must display Engine not connected until a production provider passes a real end-to-end generation test. A successful syntax check, Docker build, health endpoint, model download, or short demo does not prove feature-film generation or cinematic quality.