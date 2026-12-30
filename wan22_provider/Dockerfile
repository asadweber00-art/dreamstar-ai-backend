FROM nvidia/cuda:12.4.1-cudnn-runtime-ubuntu22.04
ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends software-properties-common ffmpeg git && add-apt-repository -y ppa:deadsnakes/ppa && apt-get update && apt-get install -y --no-install-recommends python3.11 python3.11-venv python3.11-dev && rm -rf /var/lib/apt/lists/*
RUN python3.11 -m ensurepip --upgrade || true
RUN python3.11 -m pip install --upgrade pip
WORKDIR /app
COPY requirements.txt .
RUN python3.11 -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124 && python3.11 -m pip install -r requirements.txt
COPY app.py .
ENV WAN_OUTPUT_DIR=/data/wan22 WAN_CPU_OFFLOAD=true WAN_STEPS=50
EXPOSE 8001
CMD ["python3.11","-m","uvicorn","app:app","--host","0.0.0.0","--port","8001","--workers","1"]
