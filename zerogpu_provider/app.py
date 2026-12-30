import os
import tempfile
import spaces
import gradio as gr
import torch
from diffusers import AutoencoderKLWan, WanPipeline
from diffusers.utils import export_to_video

MODEL_ID = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"
NEGATIVE_PROMPT = (
    "static image, blurry, low quality, deformed, distorted, extra limbs, "
    "text, subtitles, watermark, flicker, poor anatomy"
)

# ZeroGPU expects model initialization at module scope.
vae = AutoencoderKLWan.from_pretrained(
    MODEL_ID, subfolder="vae", torch_dtype=torch.float32
)
pipe = WanPipeline.from_pretrained(
    MODEL_ID, vae=vae, torch_dtype=torch.bfloat16
)
@spaces.GPU(duration=180)
def generate(prompt: str):
    # ZeroGPU allocates the GPU only while this decorated function runs.
    # Keep the pipeline on CPU at Space startup and move it after allocation.
    pipe.to("cuda")
    prompt = (prompt or "").strip()
    if len(prompt) < 3:
        raise gr.Error("Please enter a descriptive prompt.")
    frames = pipe(
        prompt=prompt,
        negative_prompt=NEGATIVE_PROMPT,
        height=480,
        width=832,
        num_frames=81,
        guidance_scale=5.0,
        num_inference_steps=8,
    ).frames[0]
    output = os.path.join(tempfile.gettempdir(), f"dreamstar_zerogpu_test_{os.getpid()}.mp4")
    export_to_video(frames, output, fps=16)
    if not os.path.isfile(output) or os.path.getsize(output) < 1024:
        raise gr.Error("The model did not produce a valid MP4 file.")
    return output


demo = gr.Interface(
    fn=generate,
    inputs=gr.Textbox(
        label="Story scene prompt",
        lines=4,
        placeholder="A cinematic 3D cartoon fox explores a glowing forest..."
    ),
    outputs=gr.File(label="Generated 5-second test video"),
    title="Dreamstar AI Studio — GPU Connection Test",
    description=(
        "Wan2.1 1.3B text-to-video proof of connection. "
        "480p, approximately 5 seconds. Free ZeroGPU quota is limited."
    ),
    api_name="generate",
)

if __name__ == "__main__":
    demo.queue().launch()
