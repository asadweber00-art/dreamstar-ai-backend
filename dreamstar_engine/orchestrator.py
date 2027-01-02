import os, time, subprocess, requests
from pathlib import Path
from .planner import make_scene_plan

def call_gpu_engine(base_url, token, payload, timeout=1800, retries=3):
    headers={"Content-Type":"application/json"}
    if token: headers["Authorization"]=f"Bearer {token}"
    last=None
    for attempt in range(retries):
        try:
            r=requests.post(base_url.rstrip("/")+"/generate",headers=headers,json=payload,timeout=timeout)
            r.raise_for_status(); data=r.json()
            if data.get("videoUrl"): return data["videoUrl"]
            provider_job=data.get("jobId")
            if not provider_job: raise RuntimeError("Provider response must contain videoUrl or jobId")
            deadline=time.time()+timeout
            while time.time()<deadline:
                s=requests.get(base_url.rstrip("/")+f"/status/{provider_job}",headers=headers,timeout=60)
                s.raise_for_status(); state=s.json()
                if state.get("status") in ("failed","error"): raise RuntimeError(state.get("error") or "GPU scene failed")
                if state.get("videoUrl") and state.get("status") in ("completed","succeeded","done"): return state["videoUrl"]
                time.sleep(5)
            raise TimeoutError("GPU provider scene timed out")
        except Exception as exc:
            last=exc
            if attempt+1<retries: time.sleep(min(2**attempt*3,15))
    raise RuntimeError(f"GPU provider failed after {retries} attempts: {last}")

def download(url, dest, token=""):
    headers={"Authorization":f"Bearer {token}"} if token else {}
    with requests.get(url,headers=headers,stream=True,timeout=600) as r:
        r.raise_for_status()
        with open(dest,"wb") as f:
            for chunk in r.iter_content(1024*1024):
                if chunk: f.write(chunk)
    if not Path(dest).is_file() or Path(dest).stat().st_size < 1024:
        raise RuntimeError("Provider returned an empty or invalid video file")

def has_video_stream(path):
    """Return True only when an existing scene file contains a readable video stream."""
    try:
        probe=subprocess.run(
            ["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=codec_type",
             "-of","default=noprint_wrappers=1:nokey=1",str(path)],
            check=True,capture_output=True,text=True
        )
        return bool(probe.stdout.strip())
    except Exception:
        return False

def has_audio_stream(path):
    probe=subprocess.run(
        ["ffprobe","-v","error","-select_streams","a:0","-show_entries","stream=codec_type",
         "-of","default=noprint_wrappers=1:nokey=1",str(path)],
        check=True,capture_output=True,text=True
    )
    return bool(probe.stdout.strip())

def stitch(clips, output, quality="4k"):
    sizes={"720p":(1280,720),"1080p":(1920,1080),"4k":(3840,2160)}
    if quality not in sizes: raise ValueError(f"Unsupported output quality: {quality}")
    if not clips: raise ValueError("No scene clips were supplied for assembly")
    width,height=sizes[quality]
    base=Path(output).parent
    normdir=base/"normalized"; normdir.mkdir(parents=True,exist_ok=True)
    normalized=[]
    for i,clip in enumerate(clips):
        norm=normdir/f"{i:05d}.mp4"
        vf=f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,fps=24,format=yuv420p"
        if has_audio_stream(clip):
            inputs=["-i",str(clip)]
            maps=["-map","0:v:0","-map","0:a:0"]
        else:
            inputs=["-i",str(clip),"-f","lavfi","-i","anullsrc=channel_layout=stereo:sample_rate=48000"]
            maps=["-map","0:v:0","-map","1:a:0","-shortest"]
        cmd=["ffmpeg","-y",*inputs,*maps,"-vf",vf,
             "-c:v","libx264","-preset","veryfast","-crf","20",
             "-c:a","aac","-b:a","192k","-ar","48000",str(norm)]
        subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        normalized.append(norm)
    listfile=base/"concat_list.txt"
    with listfile.open("w") as f:
        for p in normalized: f.write("file '"+p.as_posix().replace("'","'\\''")+"'\n")
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(listfile),"-c","copy","-movflags","+faststart",str(output)],
                   check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)

def run_story_job(job_id, req, store, base_url, token, output_dir):
    work=Path(output_dir)/job_id; work.mkdir(parents=True,exist_ok=True)
    try:
        scenes=make_scene_plan(req["prompt"],req["storyDurationMinutes"],req["sceneSeconds"],req.get("characterBible") or "")
        total=len(scenes)
        store.update(job_id,status="running",totalScenes=total,message=f"Story planned: {total} scenes")
        clips=[]
        output=work/"dreamstar_final.mp4"
        if output.is_file() and output.stat().st_size >= 1024 and has_video_stream(output):
            store.update(job_id,status="completed",progress=100,completedScenes=total,
                         message="Recovered completed feature film",videoUrl=f"/generated/{job_id}/dreamstar_final.mp4")
            return
        if output.exists():
            output.unlink()
        for idx,scene in enumerate(scenes):
            clip=work/f"scene_{idx+1:04d}.mp4"
            if clip.is_file() and clip.stat().st_size >= 1024 and has_video_stream(clip):
                clips.append(clip)
                done=len(clips)
                store.update(job_id,status="running",completedScenes=done,totalScenes=total,
                             progress=round(done/total*90,1),message=f"Resumed saved scene {done}/{total}")
                continue
            if clip.exists():
                clip.unlink()
            payload={"prompt":scene["prompt"],"image":req.get("image"),"ratio":req["ratio"],
                     "duration":scene["durationSeconds"],"quality":("1080p" if req["quality"]=="4k" else req["quality"]),
                     "sceneNumber":scene["sceneNumber"],"totalScenes":total,
                     "storyDurationMinutes":req["storyDurationMinutes"],"storyBeat":scene["storyBeat"],
                     "characterBible":req.get("characterBible"),"voiceProfiles":req.get("voiceProfiles") or {}}
            url=call_gpu_engine(base_url,token,payload)
            download(url,clip,token); clips.append(clip)
            done=idx+1
            store.update(job_id,completedScenes=done,progress=round(done/total*90,1),message=f"Rendered scene {done}/{total}")
        store.update(job_id,message="Assembling final feature-length MP4",progress=92)
        output=work/"dreamstar_final.mp4"; stitch(clips,output,req["quality"])
        store.update(job_id,status="completed",progress=100,message="Final MP4 assembled",videoUrl=f"/generated/{job_id}/dreamstar_final.mp4")
    except Exception as exc:
        store.update(job_id,status="failed",error=str(exc),message="Generation stopped; see error")


def run_gradio_test(base_url, token, prompt, output_path, image_path=None):
    """Run one short ZeroGPU proof clip; this is not the feature-film renderer."""
    if base_url.startswith("gradio-local://"):
        space_id="http://127.0.0.1:7860/studio"
    elif base_url.startswith("hf-space://"):
        space_id=base_url[len("hf-space://"):].strip("/")
        if not space_id or "/" not in space_id:
            raise ValueError("Invalid Hugging Face Space ID; expected owner/space")
    else:
        raise ValueError("GPU test provider must use gradio-local://studio or hf-space://owner/space")
    try:
        from gradio_client import Client
    except ImportError as exc:
        raise RuntimeError("gradio_client is missing; rebuild the backend after updating requirements") from exc
    client=Client(space_id, token=(token or None), verbose=False)
    # Preserve compatibility with the existing prompt-only test Space. A reference
    # image is sent only when the Space has been upgraded to expose its second input.
    if image_path:
        result=client.predict(prompt, image_path, api_name="/generate")
    else:
        result=client.predict(prompt, api_name="/generate")
    if isinstance(result, (tuple, list)):
        result=result[0] if result else None
    if isinstance(result, dict):
        source=result.get("path") or result.get("url")
    else:
        source=getattr(result, "path", None) or result
    if not isinstance(source, str) or not source:
        raise RuntimeError(f"Gradio provider returned an unsupported file result: {type(result).__name__}")
    target=Path(output_path)
    target.parent.mkdir(parents=True,exist_ok=True)
    if Path(source).is_file():
        import shutil
        shutil.copy2(source,target)
    elif source.startswith("https://"):
        download(source,target,token)
    else:
        raise RuntimeError("Gradio provider did not return a downloadable video file")
    if target.stat().st_size < 1024:
        raise RuntimeError("GPU provider returned an empty or invalid MP4")
    return target
