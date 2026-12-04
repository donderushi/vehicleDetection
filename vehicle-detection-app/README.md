# Vehicle Detection App

React (Vite) frontend + FastAPI backend running YOLOv8.
Detects **cars, motorcycles, buses, trucks** in images and videos.
Images: boxes, confidence, per-type counts. Videos: tracking (ByteTrack) -> unique vehicle counts + annotated video.

```
vehicle-detection-app/
├── backend/    FastAPI + ultralytics YOLOv8
└── frontend/   React + Vite
```

## Prerequisites
- Python 3.9+ and Node.js 18+
- (Optional, for in-browser video playback) `ffmpeg` on PATH

## 1. Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
First run downloads `yolov8n.pt` automatically (needs internet once).

Optional env vars: `YOLO_MODEL` (e.g. `yolov8s.pt`), `CONF_THRESHOLD` (default 0.35), `MAX_UPLOAD_MB` (default 200).

## 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173 - the dev server proxies `/api` and `/outputs` to port 8000.

## API
- `GET  /api/health`
- `POST /api/detect/image` - multipart `file` -> `{total, counts, detections[], image(base64)}`
- `POST /api/detect/video` - multipart `file` -> `{total, counts, frames, video_url, playable}`

## Notes
- Video processing runs on CPU by default and can be slow; a CUDA GPU with PyTorch makes it much faster.
- For production: `npm run build`, serve `frontend/dist` with any static host, and set the API URL / CORS accordingly.
