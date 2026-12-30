import base64
import io
import os
import re
import secrets
import threading
import uuid
from pathlib import Path

import torch
from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanImageToVideoPipeline, WanPipeline
from diffusers.utils import export_to_video
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError

MODEL_ID = os.getenv("WAN_MODEL_ID", "Wan-AI/Wan2.2-TI2V-5B-Diffusers")
OUTPUT_DIR = Path(os.getenv("WAN_OUTPUT_DIR", "/data/wan22"))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
API_KEY = os.getenv("WAN_PROVIDER_API_KEY", "")
STEPS = int(os.getenv("WAN_STEPS", "50"))
CPU_OFFLOAD = os.getenv("WAN_CPU_OFFLOAD", "true").lower() == "true"
MAX_IMAGE_BYTES = 10 * 1024 * 1024
NEGATIVE_PROMPT = (
    "blurry, pixelated, low detail, distorted face, malformed anatomy, "
    "extra limbs, flicker, jitter, text, subtitles, watermark, compression artifacts"
)

app = FastAPI(title="Dreamstar Wan2.2 Provider", docs_url=None, redoc_url=None, openapi_url=None)
_pipe = None
_pipe_kind = None
_pipe_lock = threading.RLock()


def authorize(authorization: str | None):
    if not API_KEY or len(API_KEY) < 32:
        raise HTTPException(503, "WAN_PROVIDER_API_KEY is not configured with at least 32 characters.")
    expected = "Bearer " + API_KEY
    if not isinstance(authorization, str) or not secrets.compare_digest(authorization, expected):
        raise HTTPException(401, "Invalid provider credentials.")


def decode_reference_image(value):
    if not isinstance(value, str) or not value.startswith("data:image/"):
        raise HTTPException(422, "Reference image must be a PNG, JPEG or WEBP data URL.")
    match = re.fullmatch(r"data:image/(png|jpeg|jpg|webp);base64,([A-Za-z0-9+/=\s]+)", value)
    if not match:
        raise HTTPException(422, "Reference image data URL is malformed or unsupported.")
    try:
        raw = base64.b64decode(match.group(2), validate=True)
        if not raw or len(raw) > MAX_IMAGE_BYTES:
            raise ValueError("image size is invalid")
        image = Image.open(io.BytesIO(raw)).convert("RGB")
        image.load()
        return image
    except (ValueError, UnidentifiedImageError) as exc:
        raise HTTPException(422, "Reference image could not be decoded.") from exc


def get_pipeline(with_image: bool):
    global _pipe, _pipe_kind
    kind = "i2v" if with_image else "t2v"
    if _pipe is not None and _pipe_kind == kind:
        return _pipe
    if _pipe is not None:
        del _pipe
        _pipe = None
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
    if with_image:
        pipe = WanImageToVideoPipeline.from_pretrained(MODEL_ID, torch_dtype=dtype)
    else:
        pipe = WanPipeline.from_pretrained(MODEL_ID, torch_dtype=dtype)
    pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=5.0)
    if CPU_OFFLOAD and torch.cuda.is_available():
        pipe.enable_model_cpu_offload()
    elif torch.cuda.is_available():
        pipe.to("cuda")
    if hasattr(pipe.vae, "enable_tiling"):
        pipe.vae.enable_tiling()
    _pipe, _pipe_kind = pipe, kind
    return pipe


def output_size(ratio, mod_value=32):
    if ratio == "9:16":
        target_w, target_h = 704, 1280
    elif ratio == "1:1":
        target_w, target_h = 896, 896
    else:
        target_w, target_h = 1280, 704
    width = max(mod_value, (target_w // mod_value) * mod_value)
    height = max(mod_value, (target_h // mod_value) * mod_value)
    return width, height


@app.get("/health")
def health():
    return {
        "ok": True,
        "provider": "wan2.2-ti2v-5b",
        "model": MODEL_ID,
        "gpuAvailable": torch.cuda.is_available(),
        "gpuName": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "referenceImageSupported": True,
        "sourceResolution": "up to 1280x704 landscape / 704x1280 portrait",
        "steps": STEPS,
        "productionReady": bool(API_KEY and len(API_KEY) >= 32 and torch.cuda.is_available()),
        "note": "Requires compatible persistent GPU hosting. This provider is not deployed on the current free ZeroGPU Space."
    }


@app.post("/generate")
def generate(payload: dict, request: Request, authorization: str | None = Header(default=None)):
    authorize(authorization)
    prompt = payload.get("prompt")
    if not isinstance(prompt, str) or len(prompt.strip()) < 3 or len(prompt) > 50000:
        raise HTTPException(422, "prompt must contain 3 to 50000 characters")
    duration = payload.get("duration", 6)
    if not isinstance(duration, int) or duration < 6 or duration > 10:
        raise HTTPException(422, "duration must be between 6 and 10 seconds")
    ratio = payload.get("ratio", "16:9")
    if ratio not in {"16:9", "9:16", "1:1"}:
        raise HTTPException(422, "ratio must be 16:9, 9:16 or 1:1")
    if not torch.cuda.is_available():
        raise HTTPException(503, "Wan2.2 requires a CUDA GPU; CPU-only rendering is disabled.")

    reference = decode_reference_image(payload["image"]) if payload.get("image") else None
    filename = f"{uuid.uuid4().hex}.mp4"
    target = OUTPUT_DIR / filename

    try:
        with _pipe_lock, torch.inference_mode():
            pipe = get_pipeline(reference is not None)
            mod_value = pipe.vae_scale_factor_spatial * pipe.transformer.config.patch_size[1]
            width, height = output_size(ratio, mod_value)
            if reference is not None:
                reference = reference.resize((width, height), Image.Resampling.LANCZOS)
            requested_frames = duration * 24 + 1
            num_frames = ((requested_frames - 1) // 4) * 4 + 1
            generator = torch.Generator(device="cuda").manual_seed(secrets.randbits(31))
            kwargs = {
                "prompt": prompt,
                "negative_prompt": NEGATIVE_PROMPT,
                "height": height,
                "width": width,
                "num_frames": num_frames,
                "num_inference_steps": STEPS,
                "guidance_scale": 5.0,
                "generator": generator,
            }
            if reference is not None:
                kwargs["image"] = reference
            frames = pipe(**kwargs).frames[0]
            export_to_video(frames, str(target), fps=24)
    except HTTPException:
        raise
    except Exception as exc:
        target.unlink(missing_ok=True)
        # Keep implementation details and stack traces in private server logs only.
        print(f"Wan2.2 inference failed: {type(exc).__name__}: {exc}", flush=True)
        raise HTTPException(502, "Wan2.2 video generation failed. Check private provider logs.") from exc

    if not target.is_file() or target.stat().st_size < 1024:
        target.unlink(missing_ok=True)
        raise HTTPException(502, "Wan2.2 did not produce a valid MP4 file.")
    return {"status": "completed", "videoUrl": str(request.base_url).rstrip("/") + f"/videos/{filename}", "durationSeconds": duration,
            "fps": 24, "width": width, "height": height, "model": MODEL_ID}


@app.get("/videos/{filename}")
def video(filename: str, authorization: str | None = Header(default=None)):
    authorize(authorization)
    if not re.fullmatch(r"[a-f0-9]{32}\.mp4", filename):
        raise HTTPException(404, "Video not found.")
    target = (OUTPUT_DIR / filename).resolve()
    try:
        target.relative_to(OUTPUT_DIR.resolve())
    except ValueError:
        raise HTTPException(404, "Video not found.")
    if not target.is_file():
        raise HTTPException(404, "Video not found.")
    return FileResponse(target, media_type="video/mp4", filename=filename)
