import os
import tempfile
import threading

import spaces
import gradio as gr
import torch
from diffusers import HunyuanVideo15Pipeline
from diffusers.utils import export_to_video

# HunyuanVideo 1.5 is a substantially larger, newer video model than the
# previous Wan2.1 1.3B proof model. This test checkpoint is the 480p T2V
# variant; it is an experimental quality comparison, not a 4K renderer.
MODEL_ID = "hunyuanvideo-community/HunyuanVideo-1.5-Diffusers-480p_t2v"
NEGATIVE_PROMPT = (
    "blurry, pixelated, low detail, distorted face, malformed anatomy, "
    "extra limbs, flicker, jitter, text, subtitles, watermark, compression artifacts"
)

pipe = HunyuanVideo15Pipeline.from_pretrained(
    MODEL_ID,
    torch_dtype=torch.bfloat16,
)
pipe_lock = threading.Lock()


@spaces.GPU(duration=110)
def generate(prompt: str):
    prompt = (prompt or "").strip()
    if len(prompt) < 3:
        raise gr.Error("Please enter a descriptive prompt.")

    output = os.path.join(
        tempfile.gettempdir(),
        f"dreamstar_hunyuan15_{os.getpid()}.mp4",
    )
    try:
        with pipe_lock:
            # Keep weights in CPU RAM between jobs and move modules on demand.
            pipe.enable_model_cpu_offload()
            pipe.vae.enable_tiling()
            frames = pipe(
                prompt=prompt,
                negative_prompt=NEGATIVE_PROMPT,
                num_frames=61,
                num_inference_steps=30,
            ).frames[0]
            export_to_video(frames, output, fps=15)
    except Exception as exc:
        raise gr.Error(f"HunyuanVideo generation failed: {exc}") from exc

    if not os.path.isfile(output) or os.path.getsize(output) < 1024:
        raise gr.Error("The model did not produce a valid MP4 file.")
    return output


demo = gr.Interface(
    fn=generate,
    inputs=gr.Textbox(
        label="Story scene prompt",
        lines=4,
        placeholder="A cinematic 3D cartoon fox explores a glowing forest...",
    ),
    outputs=gr.File(label="HunyuanVideo 1.5 test video"),
    title="Dreamstar AI Studio — HunyuanVideo 1.5 Quality Test",
    description=(
        "Experimental HunyuanVideo 1.5 text-to-video test. "
        "480p source generation, 30 denoising steps, approximately 4 seconds. "
        "This is not native 4K and free GPU quota/time limits apply."
    ),
    api_name="generate",
)

if __name__ == "__main__":
    demo.queue().launch()
