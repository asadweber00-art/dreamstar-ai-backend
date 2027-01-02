import os, uuid, threading, shutil, secrets, time, json, hmac, hashlib, base64, re
from collections import defaultdict, deque
from pathlib import Path
from typing import Optional, Literal
import requests
from fastapi import FastAPI, Header, HTTPException, Request, Query
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from .store import JobStore
from .orchestrator import run_story_job, run_gradio_test

APP_ACCESS_KEY=os.getenv("APP_ACCESS_KEY","")
ENGINE_API_URL=os.getenv("ENGINE_API_URL","").rstrip("/")
ENGINE_ACCESS_TOKEN=os.getenv("ENGINE_ACCESS_TOKEN","")
OUTPUT_DIR=Path(os.getenv("OUTPUT_DIR","/data/generated"))
OUTPUT_DIR.mkdir(parents=True,exist_ok=True)
DB_PATH=os.getenv("JOB_DB_PATH",str(OUTPUT_DIR/"jobs.sqlite3"))

# Set CORS_ALLOWED_ORIGINS to a comma-separated list if the frontend uses a
# custom domain. The public GitHub Pages origin is the only default browser origin.
ALLOWED_ORIGINS=[x.strip().rstrip("/") for x in os.getenv(
    "CORS_ALLOWED_ORIGINS","https://asadweber00-art.github.io"
).split(",") if x.strip()]

app=FastAPI(
    title="Dreamstar AI Studio — Feature Film Engine",
    version="0.4.5",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET","POST","OPTIONS"],
    allow_headers=["Content-Type","X-API-Key","Accept"],
    allow_credentials=False,
    max_age=600,
)

# Add browser security headers to API and health responses.
@app.middleware("http")
async def security_headers(request: Request, call_next):
    response=await call_next(request)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Referrer-Policy"]="strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"]="camera=(), microphone=(), geolocation=()"
    response.headers["Cache-Control"]="no-store"
    return response

store=JobStore(DB_PATH)
store.mark_interrupted_jobs()

# Basic per-client throttle for repeated invalid API-key attempts.
_auth_failures=defaultdict(deque)
_auth_lock=threading.Lock()
_AUTH_WINDOW_SECONDS=900
_AUTH_MAX_FAILURES=10

class GenerateRequest(BaseModel):
    prompt: str=Field(min_length=3,max_length=50000)
    image: Optional[str]=None
    ratio: Literal["16:9","9:16","1:1"]="16:9"
    storyDurationMinutes: int=Field(default=30,ge=10,le=45)
    quality: Literal["720p","1080p","4k"]="4k"
    sceneSeconds: int=Field(default=10,ge=6,le=10)
    characterBible: Optional[str]=Field(default=None,max_length=12000)
    voiceProfiles: Optional[dict]=None

    @field_validator("storyDurationMinutes")
    @classmethod
    def supported_story_lengths(cls,v):
        if v not in {10,15,20,25,30,35,40,45}:
            raise ValueError("storyDurationMinutes must be 10, 15, 20, 25, 30, 35, 40 or 45")
        return v

    @field_validator("image")
    @classmethod
    def one_image_only(cls,v):
        if v and not (v.startswith("data:image/") or v.startswith("https://")):
            raise ValueError("image must be one image data URL or HTTPS URL")
        if v and len(v)>14*1024*1024:
            raise ValueError("image payload exceeds the 10 MB upload limit")
        return v

    @field_validator("voiceProfiles")
    @classmethod
    def limit_voice_profiles(cls,v):
        if v is not None and len(json.dumps(v,ensure_ascii=False))>20000:
            raise ValueError("voiceProfiles payload is too large")
        return v

def signed_video_url(relative_path: str, lifetime_seconds: int = 86400):
    """Create a time-limited bearer URL for one generated MP4."""
    if not APP_ACCESS_KEY or len(APP_ACCESS_KEY)<32:
        raise HTTPException(503,"Secure video links are unavailable until APP_ACCESS_KEY is configured.")
    safe_path=Path(relative_path)
    if safe_path.is_absolute() or ".." in safe_path.parts:
        raise HTTPException(400,"Invalid generated file path")
    expires=int(time.time())+lifetime_seconds
    message=f"{safe_path.as_posix()}:{expires}".encode()
    signature=hmac.new(APP_ACCESS_KEY.encode(),message,hashlib.sha256).hexdigest()
    return f"/generated/{safe_path.as_posix()}?expires={expires}&signature={signature}"

def authorize(key, request: Request):
    # Fail closed: no generation/status access until a strong server-side key exists.
    if not APP_ACCESS_KEY or len(APP_ACCESS_KEY)<32:
        raise HTTPException(503,"Backend access is not securely configured; set a random APP_ACCESS_KEY of at least 32 characters.")
    client_ip=request.client.host if request.client else "unknown"
    now=time.time()
    with _auth_lock:
        attempts=_auth_failures[client_ip]
        while attempts and now-attempts[0]>_AUTH_WINDOW_SECONDS:
            attempts.popleft()
        if len(attempts)>=_AUTH_MAX_FAILURES:
            raise HTTPException(429,"Too many failed authentication attempts. Try again later.")
        if not isinstance(key,str) or not secrets.compare_digest(key,APP_ACCESS_KEY):
            attempts.append(now)
            raise HTTPException(401,"Invalid API key")
        attempts.clear()

@app.get("/")
def home():
    return {"name":"Dreamstar AI Studio Feature Film Engine","version":"0.4.5",
            "targetMinutes":"10–45","supportedMinutes":[10,15,20,25,30,35,40,45],
            "qualityOptions":["720p","1080p","4k"],"defaultQuality":"4k",
            "mode":"multi-scene orchestration","apiAccess":"protected"}

def inspect_production_provider():
    if not ENGINE_API_URL or ENGINE_API_URL.startswith(("hf-space://","gradio-local://")):
        return {"reachable":False,"ready":False,"model":None}
    try:
        response=requests.get(ENGINE_API_URL+"/health",timeout=3)
        response.raise_for_status()
        data=response.json()
        return {"reachable":True,"ready":data.get("productionReady") is True,
                "model":data.get("model") or data.get("provider")}
    except Exception:
        return {"reachable":False,"ready":False,"model":None}

def production_readiness_blockers():
    provider=inspect_production_provider()
    blockers=[]
    if not APP_ACCESS_KEY or len(APP_ACCESS_KEY)<32:
        blockers.append("APP_ACCESS_KEY must be configured with at least 32 characters")
    if not ENGINE_API_URL:
        blockers.append("production GPU provider URL is not configured")
    elif ENGINE_API_URL.startswith(("hf-space://","gradio-local://")):
        blockers.append("current provider is test-only, not a production renderer")
    if not provider["reachable"]:
        blockers.append("production GPU provider is unreachable")
    elif not provider["ready"]:
        blockers.append("production GPU provider reports not ready")
    if shutil.which("ffmpeg") is None:
        blockers.append("FFmpeg is missing")
    if not os.access(OUTPUT_DIR,os.W_OK):
        blockers.append("output directory is not writable")
    if os.getenv("PERSISTENT_STORAGE_CONFIGURED","false").lower()!="true":
        blockers.append("persistent storage is not confirmed")
    return blockers,provider

@app.get("/health")
def health():
    ffmpeg=shutil.which("ffmpeg") is not None
    blockers,provider=production_readiness_blockers()
    persistent=os.getenv("PERSISTENT_STORAGE_CONFIGURED","false").lower()=="true"
    return {"ok":True,"version":"0.4.5","engineConfigured":bool(ENGINE_API_URL),
            "engineProvider":("local-zerogpu-test" if ENGINE_API_URL.startswith("gradio-local://") else ("huggingface-zerogpu-test" if ENGINE_API_URL.startswith("hf-space://") else ("http" if ENGINE_API_URL else None))),
            "testEngineSupported":ENGINE_API_URL.startswith(("hf-space://","gradio-local://")),
            "accessKeyConfigured":bool(APP_ACCESS_KEY and len(APP_ACCESS_KEY)>=32),
            "ffmpeg":ffmpeg,"outputWritable":os.access(OUTPUT_DIR,os.W_OK),
            "readyForRendering":not blockers,
            "audioConfigured":False,"voiceSynthesis":False,"musicGeneration":False,"soundEffectsGeneration":False,
            "referenceImageGeneration":False,"persistentStorageConfigured":persistent,
            "productionProviderConfigured":bool(ENGINE_API_URL and not ENGINE_API_URL.startswith(("hf-space://","gradio-local://"))),
            "providerReachable":provider["reachable"],"providerReady":provider["ready"],"providerModel":provider["model"],
            "readinessBlockers":blockers,
            "note":"4K is an output/upscale target; native 4K depends on the connected GPU provider. Voice/music/SFX synthesis is not implemented. Generated MP4 links are signed and expire after 24 hours; anyone holding an active link can view that video."}

@app.post("/api/generate")
def generate(req:GenerateRequest,request:Request,x_api_key:Optional[str]=Header(default=None)):
    authorize(x_api_key,request)
    blockers,_=production_readiness_blockers()
    if blockers:
        raise HTTPException(503,"Production rendering is blocked: "+"; ".join(blockers))
    job_id=str(uuid.uuid4()); payload=req.model_dump()
    store.create(job_id,payload)
    thread=threading.Thread(target=run_story_job,args=(job_id,payload,store,ENGINE_API_URL,ENGINE_ACCESS_TOKEN,str(OUTPUT_DIR)),daemon=True)
    thread.start()
    scenes=(req.storyDurationMinutes*60+req.sceneSeconds-1)//req.sceneSeconds
    return {"jobId":job_id,"status":"queued","plannedMinutes":req.storyDurationMinutes,"plannedScenes":scenes,"quality":req.quality}

@app.get("/api/status/{job_id}")
def status(job_id:str,request:Request,x_api_key:Optional[str]=Header(default=None)):
    authorize(x_api_key,request); item=store.get(job_id)
    if not item: raise HTTPException(404,"Job not found")
    result=dict(item)
    video_url=result.get("videoUrl")
    if video_url and video_url.startswith("/generated/"):
        relative=video_url[len("/generated/"):]
        result["videoUrl"]=signed_video_url(relative)
    return result

@app.post("/api/resume/{job_id}")
def resume_job(job_id:str,request:Request,x_api_key:Optional[str]=Header(default=None)):
    authorize(x_api_key,request)
    blockers,_=production_readiness_blockers()
    if blockers:
        raise HTTPException(503,"Production rendering is blocked: "+"; ".join(blockers))
    payload=store.resume(job_id)
    if payload is None:
        raise HTTPException(409,"This job is not available to resume. Only failed jobs can be resumed.")
    thread=threading.Thread(target=run_story_job,args=(job_id,payload,store,ENGINE_API_URL,ENGINE_ACCESS_TOKEN,str(OUTPUT_DIR)),daemon=True)
    thread.start()
    return {"jobId":job_id,"status":"queued","message":"Resume started; saved scenes will be reused when persistent storage is available."}

@app.get("/generated/{file_path:path}")
def generated_video(file_path: str, expires: int=Query(...), signature: str=Query(...)):
    # Serve MP4 files inside OUTPUT_DIR only, and only while their HMAC URL is valid.
    if not APP_ACCESS_KEY or len(APP_ACCESS_KEY)<32:
        raise HTTPException(503,"Secure video delivery is not configured")
    now=int(time.time())
    if expires < now or expires > now+86400+60:
        raise HTTPException(403,"Video link expired or has an invalid expiry")
    relative=Path(file_path)
    if relative.is_absolute() or ".." in relative.parts or relative.suffix.lower()!=".mp4":
        raise HTTPException(404,"Video not found")
    message=f"{relative.as_posix()}:{expires}".encode()
    expected=hmac.new(APP_ACCESS_KEY.encode(),message,hashlib.sha256).hexdigest()
    if not isinstance(signature,str) or not secrets.compare_digest(signature,expected):
        raise HTTPException(403,"Invalid video link")
    root=OUTPUT_DIR.resolve()
    target=(root/relative).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        raise HTTPException(404,"Video not found")
    if not target.is_file():
        raise HTTPException(404,"Video not found")
    return FileResponse(target,media_type="video/mp4",filename=target.name,content_disposition_type="inline")

@app.post("/api/test-engine")
def test_engine(payload: dict,request:Request,x_api_key:Optional[str]=Header(default=None)):
    authorize(x_api_key,request)
    if not ENGINE_API_URL.startswith(("hf-space://","gradio-local://")):
        raise HTTPException(503,"ZeroGPU test provider is not configured.")
    prompt=payload.get("prompt") or "A cinematic 3D animated fox walks through a glowing forest at sunrise, smooth camera movement, detailed character animation."
    if not isinstance(prompt,str) or len(prompt.strip())<3 or len(prompt)>4000:
        raise HTTPException(422,"prompt must contain 3 to 4000 characters")
    test_id=str(uuid.uuid4())
    test_dir=OUTPUT_DIR/"engine-tests"
    test_dir.mkdir(parents=True,exist_ok=True)
    target=test_dir/(test_id+".mp4")
    reference_path=None
    image_value=payload.get("image")
    if image_value is not None:
        if not isinstance(image_value,str):
            raise HTTPException(422,"image must be one PNG, JPEG or WEBP data URL")
        match=re.fullmatch(r"data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/=]+)",image_value)
        if not match:
            raise HTTPException(422,"image must be one PNG, JPEG or WEBP base64 data URL")
        try:
            image_bytes=base64.b64decode(match.group(2),validate=True)
        except Exception:
            raise HTTPException(422,"Reference image data is invalid")
        if not image_bytes or len(image_bytes)>10*1024*1024:
            raise HTTPException(413,"Reference image must be smaller than 10 MB")
        ext={"jpeg":"jpg","png":"png","webp":"webp"}[match.group(1)]
        reference_path=test_dir/(test_id+"_reference."+ext)
        reference_path.write_bytes(image_bytes)
    try:
        run_gradio_test(ENGINE_API_URL,ENGINE_ACCESS_TOKEN,prompt,str(target),
                        str(reference_path) if reference_path else None)
    except Exception:
        # Do not return provider internals, tokens, or upstream exception details to public clients.
        raise HTTPException(502,"ZeroGPU test failed. Check the private backend logs.")
    finally:
        if reference_path and reference_path.exists():
            reference_path.unlink()
    return {"ok":True,"status":"completed","testVideoUrl":signed_video_url(f"engine-tests/{test_id}.mp4"),
            "durationSeconds":5,"resolution":"832x480","mode":"proof-of-connection only"}
