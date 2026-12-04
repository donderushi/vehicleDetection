import os
import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import detector

BASE = Path(__file__).parent
OUT_DIR = BASE / "outputs"
TMP_DIR = BASE / "tmp"
OUT_DIR.mkdir(exist_ok=True)
TMP_DIR.mkdir(exist_ok=True)

MAX_MB = int(os.getenv("MAX_UPLOAD_MB", "200"))

app = FastAPI(title="Vehicle Detection API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/outputs", StaticFiles(directory=OUT_DIR), name="outputs")


def _check_type(file: UploadFile, prefix: str):
    if not (file.content_type or "").startswith(prefix):
        raise HTTPException(400, f"Expected a {prefix.rstrip('/')} file.")


@app.get("/api/health")
def health():
    return {"status": "ok", "model": detector.MODEL_NAME}


@app.post("/api/detect/image")
def detect_image(file: UploadFile = File(...)):
    _check_type(file, "image/")
    data = file.file.read()
    if len(data) > MAX_MB * 1024 * 1024:
        raise HTTPException(413, f"File too large (max {MAX_MB} MB).")
    try:
        return detector.detect_image(data)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/detect/video")
def detect_video(file: UploadFile = File(...)):
    _check_type(file, "video/")
    suffix = Path(file.filename or "video.mp4").suffix or ".mp4"
    tmp_in = TMP_DIR / f"{uuid.uuid4().hex}{suffix}"
    out_name = f"{uuid.uuid4().hex}.mp4"
    try:
        with open(tmp_in, "wb") as f:
            shutil.copyfileobj(file.file, f)
        if tmp_in.stat().st_size > MAX_MB * 1024 * 1024:
            raise HTTPException(413, f"File too large (max {MAX_MB} MB).")
        summary = detector.detect_video(str(tmp_in), str(OUT_DIR / out_name))
    except ValueError as e:
        raise HTTPException(400, str(e))
    finally:
        tmp_in.unlink(missing_ok=True)
    return {**summary, "video_url": f"/outputs/{out_name}"}
