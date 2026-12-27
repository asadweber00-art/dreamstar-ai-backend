import os

# The backend API and ZeroGPU model run in this same Space.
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
    outputs=gr.File(label="Generated 5-second test video"),
    title="Dreamstar AI Studio — GPU Test",
    description=(
        "Wan2.1 1.3B text-to-video proof of connection. "
        "480p, approximately 5 seconds. Free ZeroGPU quota is limited."
    ),
    api_name="generate",
)

app = gr.mount_gradio_app(
    api,
    model_demo,
    path="/studio",
    gradio_api_url="http://localhost:7860/",
)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
