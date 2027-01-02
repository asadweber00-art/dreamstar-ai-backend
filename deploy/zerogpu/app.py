# Dreamstar AI Studio — Wan 2.2 TI2V-5B ZeroGPU proof Space.
# Copy this file and requirements.txt to the ROOT of a Gradio ZeroGPU Space.

import os, gc, uuid, subprocess, sys
from pathlib import Path
import spaces  # Must be imported before torch.
import gradio as gr
import torch
from PIL import Image
from huggingface_hub import snapshot_download

MODEL_ID = 'Wan-AI/Wan2.2-TI2V-5B'
WAN_SOURCE = Path('/tmp/Wan2.2')
MODEL_DIR = Path('/tmp/models/Wan2.2-TI2V-5B')
OUTPUT_DIR = Path('/tmp/dreamstar-output')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Use the official Wan implementation: TI2V-5B supports both text and one image.
if not WAN_SOURCE.exists():
    subprocess.run(['git', 'clone', '--depth', '1', 'https://github.com/Wan-Video/Wan2.2.git', str(WAN_SOURCE)], check=True)
sys.path.insert(0, str(WAN_SOURCE))
# Wan's package initializer eagerly imports every pipeline (including speech-to-video),
# which pulls in unrelated optional audio/video packages. Dreamstar only uses TI2V-5B.
# Restrict package initialization to the modules required by the TI2V pipeline.
(WAN_SOURCE / 'wan' / '__init__.py').write_text(
    "from . import configs, distributed, modules\n"
    "from .textimage2video import WanTI2V\n",
    encoding='utf-8',
)
import wan
from wan.configs import WAN_CONFIGS, SIZE_CONFIGS, MAX_AREA_CONFIGS
from wan.utils.utils import save_video

# Wan's model.py calls flash_attention() directly, whose implementation asserts
# that the external flash-attn package exists. ZeroGPU images may not include it.
# Use PyTorch SDPA instead; CUDA SDPA selects its supported fused kernels itself.
def _dreamstar_sdpa(q, k, v, q_lens=None, k_lens=None, dropout_p=0.0,
                    softmax_scale=None, q_scale=None, causal=False,
                    window_size=(-1, -1), deterministic=False,
                    dtype=torch.bfloat16, **kwargs):
    out_dtype = q.dtype
    q = q.transpose(1, 2).to(dtype)
    k = k.transpose(1, 2).to(dtype)
    v = v.transpose(1, 2).to(dtype)
    if q_scale is not None:
        q = q * q_scale
    mask = None
    if k_lens is not None and int(k_lens.max().item()) < k.shape[-2]:
        positions = torch.arange(k.shape[-2], device=k.device)
        mask = positions[None, :] < k_lens.to(k.device)[:, None]
        mask = mask[:, None, None, :]
    out = torch.nn.functional.scaled_dot_product_attention(
        q, k, v, attn_mask=mask, dropout_p=dropout_p,
        is_causal=causal, scale=softmax_scale)
    return out.transpose(1, 2).contiguous().to(out_dtype)

# Patch the function imported directly by WanModel before the model is created.
import wan.modules.model as wan_model
wan_model.flash_attention = _dreamstar_sdpa

# Download model weights during Space startup, before any user's GPU quota is used.
MODEL_DIR.parent.mkdir(parents=True, exist_ok=True)
print('Downloading Wan 2.2 model weights at Space startup...')
CKPT_DIR = snapshot_download(MODEL_ID, local_dir=str(MODEL_DIR))

_engine = None

def load_engine():
    global _engine
    if _engine is None:
        _engine = wan.WanTI2V(
            config=WAN_CONFIGS['ti2v-5B'],
            checkpoint_dir=CKPT_DIR,
            device_id=0,
            rank=0,
            t5_fsdp=False,
            dit_fsdp=False,
            use_sp=False,
            t5_cpu=True,
            convert_model_dtype=True,
        )
    return _engine

@spaces.GPU(duration=180)
def generate_video(prompt: str, reference_image: Image.Image | None):
    if not isinstance(prompt, str) or len(prompt.strip()) < 3:
        raise gr.Error('Please enter a video prompt (at least 3 characters).')
    try:
        engine = load_engine()
        image = reference_image.convert('RGB') if reference_image is not None else None
        seed = int.from_bytes(os.urandom(4), 'big')
        with torch.inference_mode():
            video = engine.generate(
                prompt.strip(),
                img=image,
                size=SIZE_CONFIGS['1280*704'],
                max_area=MAX_AREA_CONFIGS['1280*704'],
                frame_num=49,  # 2 seconds at 24 FPS; must be 4n+1
                shift=5.0,
                sample_solver='unipc',
                sampling_steps=12,
                guide_scale=5.0,
                seed=seed,
                offload_model=True,
            )
        output_path = OUTPUT_DIR / f'dreamstar_{uuid.uuid4().hex}.mp4'
        save_video(tensor=video[None], save_file=str(output_path), fps=WAN_CONFIGS['ti2v-5B'].sample_fps, nrow=1, normalize=True, value_range=(-1, 1))
        if not output_path.is_file() or output_path.stat().st_size < 1024:
            raise RuntimeError('The model did not produce a valid MP4 file.')
        del video
        gc.collect()
        if torch.cuda.is_available(): torch.cuda.empty_cache()
        return str(output_path), 'MP4 generated. Short 720p ZeroGPU proof only.'
    except gr.Error:
        raise
    except torch.cuda.OutOfMemoryError:
        gc.collect()
        if torch.cuda.is_available(): torch.cuda.empty_cache()
        raise gr.Error('GPU memory ran out. The short test could not complete.')
    except Exception as exc:
        gc.collect()
        if torch.cuda.is_available(): torch.cuda.empty_cache()
        print(f'Dreamstar Wan 2.2 error: {type(exc).__name__}: {exc}')
        raise gr.Error(f'Generation failed: {type(exc).__name__}. Check Space build/runtime logs.')

with gr.Blocks(title='Dreamstar AI Studio — Wan 2.2 TI2V-5B') as demo:
    gr.Markdown('# DREAMSTAR AI STUDIO — Wan 2.2 TI2V-5B\nText prompt + one optional reference image. Short test target: about 2 seconds, 1280×704, 24 FPS.')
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