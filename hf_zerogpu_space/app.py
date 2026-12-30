import os
import spaces

# The backend API and HunyuanVideo 1.5 test model run in this same Space.
os.environ.setdefault("ENGINE_API_URL", "gradio-local://studio")
os.environ.setdefault("OUTPUT_DIR", "/tmp/dreamstar_generated")

import gradio as gr
import uvicorn
from dreamstar_engine.app import app as api
from zerogpu_provider.app import generate as generate_video

model_demo = gr.Interface(
    fn=generate_video,
    inputs=gr.Textbox(
        label="Story scene prompt",
        lines=4,
        placeholder="A cinematic 3D cartoon fox explores a glowing forest..."
    ),
    outputs=gr.File(label="HunyuanVideo 1.5 test video"),
    title="Dreamstar AI Studio — HunyuanVideo 1.5 Quality Test",
    description=(
        "Experimental HunyuanVideo 1.5 test provider. "
        "480p source generation, 30 denoising steps, approximately 4 seconds. "
        "Not native 4K; free GPU quota and runtime limits apply."
    ),
    api_name="generate",
)

model_demo.queue()

app = gr.mount_gradio_app(
    api,
    model_demo,
    path="/studio",
)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
