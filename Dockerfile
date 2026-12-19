FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY dreamstar_engine ./dreamstar_engine
RUN mkdir -p /data/generated
ENV OUTPUT_DIR=/data/generated
EXPOSE 7860
CMD ["uvicorn","dreamstar_engine.app:app","--host","0.0.0.0","--port","7860"]
