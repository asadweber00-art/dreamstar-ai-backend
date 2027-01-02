# Dreamstar ZeroGPU prototype

This folder is a short test Space, not the production Dreamstar backend.

## Hugging Face Space settings
1. Open the existing Space: https://huggingface.co/spaces/asadullah89/dreamstar-ai-studio-gpu
2. Set SDK to Gradio and hardware to ZeroGPU.
3. Put this folder's app.py and requirements.txt at the Space repository root (not inside deploy/zerogpu).
4. Wait for the build and model download to finish; the first start downloads several GB.
5. Run one prompt-only test, then repeat with exactly one reference image.

## API contract
The Gradio function is exposed as /generate and accepts a prompt plus one optional uploaded image. It returns an MP4 file and a status string.
The backend /api/test-engine endpoint can call it when ENGINE_API_URL is hf-space://asadullah89/dreamstar-ai-studio-gpu and ENGINE_ACCESS_TOKEN contains a Hugging Face token with permission to access the Space.

## Limits
- Prototype target: about 2 seconds at 832×480, 24 FPS, 12 inference steps.
- This is not a 720p/4K quality test and is not the feature-film renderer.
- Free ZeroGPU quota is 5 GPU minutes per 24-hour quota window; this Space requests at most 180 seconds per call.
- The model may still fail due to memory, cold-start, queue or runtime constraints. A real MP4 is required before calling this test successful.
- ZeroGPU is shared and quota-limited, not an always-on private GPU API.
- Never put the Hugging Face token in the browser or frontend.
- The main FastAPI backend still needs a separate reachable, persistent production GPU provider before /api/generate can render films.
