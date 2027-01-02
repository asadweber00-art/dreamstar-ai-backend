# Dreamstar ZeroGPU prototype

This folder contains a short proof Space using the official Wan 2.2 TI2V-5B native inference implementation. It is not the production Dreamstar backend.

## Hugging Face Space settings
1. Open the existing Space: https://huggingface.co/spaces/asadullah89/dreamstar-ai-studio-gpu
2. Set SDK to Gradio and hardware to ZeroGPU.
3. Copy this folder's app.py and requirements.txt to the Space repository ROOT (not inside deploy/zerogpu).
4. Wait for build and model download. The first cold start clones the Wan source and downloads the model weights (large download).
5. Run one prompt-only test, then repeat with exactly one reference image.

## API contract
The Gradio function is exposed as /generate and takes two inputs: prompt and one optional reference image. It returns an MP4 file and a status string.
The backend /api/test-engine endpoint calls this function when ENGINE_API_URL is hf-space://asadullah89/dreamstar-ai-studio-gpu and ENGINE_ACCESS_TOKEN contains an HF token with access to the Space.

## Limits
- Test output target: 49 frames (about 2 seconds), 1280×704, 24 FPS, 12 inference steps.
- Wan TI2V-5B official single-GPU 720p inference requires at least 24GB VRAM; the ZeroGPU large allocation is 48GB VRAM.
- Free ZeroGPU quota is 5 GPU minutes per 24-hour quota window. This Space requests a maximum of 180 seconds per generation. Actual completion time is not guaranteed.
- This is a short test, not a 10–45 minute renderer, and it does not provide native 4K output.
- The Space may fail during build, model download, memory allocation or inference. Only a real MP4 proves success.
- ZeroGPU is shared and quota-limited, not an always-on private GPU API.
- Never place the Hugging Face access token in the browser or frontend.
- The main FastAPI backend still needs a separate reachable, persistent production GPU provider before /api/generate can render feature films.
