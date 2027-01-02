# Dreamstar AI Studio — Wan 2.2 TI2V-5B ZeroGPU prototype
# Deploy these files at the ROOT of a Hugging Face Gradio ZeroGPU Space.
# Short-clip proof only; this is not the 10–45 minute production renderer.

import os, gc, uuid
from pathlib import Path
import spaces  # Import before torch.
import gradio as gr
import torch
from PIL import Image
from diffusers import AutoencoderKLWan, WanPipeline
from diffusers.utils import export_to_video

MODEL_ID = 'Wan-AI/Wan2.2-TI2V-5B-Diffusers'
OUTPUT_DIR = Path('/tmp/dreamstar-output')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
_pipeline = None

def load_pipeline():
    global _pipeline
    if _pipeline is None:
        print(f'Loading {MODEL_ID}; first cold start downloads several GB.')
        vae = AutoencoderKLWan.from_pretrained(MODEL_ID, subfolder='vae', torch_dtype=torch.float32)
        _pipeline = WanPipeline.from_pretrained(MODEL_ID, vae=vae, torch_dtype=torch.bfloat16)
        print('Wan 2.2 pipeline loaded.')
    return _pipeline

@spaces.GPU(duration=180)
def generate_video(prompt: str, reference_image: Image.Image | None):
    if not isinstance(prompt, str) or len(prompt.strip()) < 3:
        raise gr.Error('Please enter a video prompt (at least 3 characters).')
    try:
        pipe = load_pipeline()
        pipe.to('cuda')
        params = {
            'prompt': prompt.strip(),
            'negative_prompt': 'low quality, blurry, flicker, jitter, distorted anatomy, extra limbs, text, subtitles, watermark, static frame',
            'height': 480, 'width': 832, 'num_frames': 49,
            'num_inference_steps': 12, 'guidance_scale': 5.0,
            'generator': torch.Generator(device='cuda').manual_seed(int.from_bytes(os.urandom(4), 'big')),
        }
        if reference_image is not None:
            if not isinstance(reference_image, Image.Image):
                raise gr.Error('Reference input must be one image.')
            params['image'] = reference_image.convert('RGB')
        with torch.inference_mode():
            result = pipe(**params)
        frames = result.frames[0]
        output_path = OUTPUT_DIR / f'dreamstar_{uuid.uuid4().hex}.mp4'
        export_to_video(frames, str(output_path), fps=24)
        if not output_path.is_file() or output_path.stat().st_size < 1024:
            raise RuntimeError('The model did not produce a valid MP4 file.')
        del result, frames
        gc.collect()
        if torch.cuda.is_available(): torch.cuda.empty_cache()
        return str(output_path), 'Video generated. Short 480p ZeroGPU proof only.'
    except gr.Error:
        raise
    except torch.cuda.OutOfMemoryError:
        gc.collect()
        if torch.cuda.is_available(): torch.cuda.empty_cache()
        raise gr.Error('GPU memory ran out. The short test could not complete.')
    except Exception as exc:
        gc.collect()
        if torch.cuda.is_available(): torch.cuda.empty_cache()
        print(f'Dreamstar ZeroGPU error: {type(exc).__name__}: {exc}')
        raise gr.Error(f'Generation failed: {type(exc).__name__}. Check Space logs.')

with gr.Blocks(title='Dreamstar AI Studio — Wan 2.2 Test') as demo:
    gr.Markdown('# DREAMSTAR AI STUDIO — Wan 2.2\nShort proof only. Text prompt + one optional reference image. Output target: about 2 seconds, 832×480, 24 FPS.')
    with gr.Row():
        with gr.Column():
            prompt_input = gr.Textbox(label='Story scene prompt', lines=4, value='A cinematic 3D cartoon fox explores a glowing forest at sunrise, natural character movement, detailed fur, smooth camera motion.')
            image_input = gr.Image(label='One reference image (optional)', type='pil', sources=['upload'])
            generate_button = gr.Button('Generate short test video', variant='primary')
        with gr.Column():
            video_output = gr.Video(label='Generated MP4')
            status_output = gr.Textbox(label='Status', interactive=False)
    generate_button.click(fn=generate_video, inputs=[prompt_input, image_input], outputs=[video_output, status_output], api_name='generate')

demo.queue(max_size=1)
demo.launch()