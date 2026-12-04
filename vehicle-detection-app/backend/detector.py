"""Vehicle detection + tracking with YOLOv8 (COCO-pretrained)."""
import base64
import os
import shutil
import subprocess
from collections import defaultdict

import cv2
import numpy as np
from ultralytics import YOLO

# COCO class ids -> label
VEHICLE_CLASSES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
MODEL_NAME = os.getenv("YOLO_MODEL", "yolov8n.pt")  # try yolov8s.pt / yolov8m.pt for accuracy
CONF = float(os.getenv("CONF_THRESHOLD", "0.35"))

# BGR colours per class
COLORS = {
    "car": (60, 200, 60),
    "motorcycle": (0, 140, 255),
    "bus": (255, 140, 0),
    "truck": (200, 60, 200),
}

_model = None


def get_model() -> YOLO:
    global _model
    if _model is None:
        _model = YOLO(MODEL_NAME)  # downloads weights on first run
    return _model


def _draw(frame, x1, y1, x2, y2, label, text):
    color = COLORS.get(label, (255, 255, 255))
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
    top = max(y1 - th - 8, 0)
    cv2.rectangle(frame, (x1, top), (x1 + tw + 8, top + th + 8), color, -1)
    cv2.putText(frame, text, (x1 + 4, top + th + 2),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)


def detect_image(image_bytes: bytes) -> dict:
    img = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not decode image. Upload a valid JPG/PNG/WEBP file.")

    result = get_model().predict(
        img, classes=list(VEHICLE_CLASSES), conf=CONF, verbose=False
    )[0]

    detections, counts = [], defaultdict(int)
    for box in result.boxes:
        label = VEHICLE_CLASSES[int(box.cls[0])]
        conf = float(box.conf[0])
        x1, y1, x2, y2 = (int(v) for v in box.xyxy[0].tolist())
        counts[label] += 1
        detections.append({"label": label, "confidence": round(conf, 3),
                           "box": [x1, y1, x2, y2]})
        _draw(img, x1, y1, x2, y2, label, f"{label} {conf:.0%}")

    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if not ok:
        raise RuntimeError("Failed to encode annotated image.")
    return {
        "total": len(detections),
        "counts": dict(counts),
        "detections": detections,
        "image": "data:image/jpeg;base64," + base64.b64encode(buf).decode(),
    }


def detect_video(in_path: str, out_path: str) -> dict:
    cap = cv2.VideoCapture(in_path)
    if not cap.isOpened():
        raise ValueError("Could not open video file.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    raw_path = out_path + ".raw.mp4"
    writer = cv2.VideoWriter(raw_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))

    model = get_model()
    seen = defaultdict(set)  # label -> set of track ids (unique vehicles)
    frames = 0

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frames += 1
            res = model.track(frame, persist=True, classes=list(VEHICLE_CLASSES),
                              conf=CONF, tracker="bytetrack.yaml", verbose=False)[0]
            if res.boxes is not None:
                for box in res.boxes:
                    label = VEHICLE_CLASSES[int(box.cls[0])]
                    tid = int(box.id[0]) if box.id is not None else None
                    if tid is not None:
                        seen[label].add(tid)
                    x1, y1, x2, y2 = (int(v) for v in box.xyxy[0].tolist())
                    text = f"{label} #{tid}" if tid is not None else label
                    _draw(frame, x1, y1, x2, y2, label, text)
            writer.write(frame)
    finally:
        cap.release()
        writer.release()

    # Re-encode to H.264 so browsers can play it (needs ffmpeg installed).
    playable = False
    if shutil.which("ffmpeg"):
        proc = subprocess.run(
            ["ffmpeg", "-y", "-i", raw_path, "-vcodec", "libx264",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", out_path],
            capture_output=True,
        )
        playable = proc.returncode == 0
    if playable:
        os.remove(raw_path)
    else:
        os.replace(raw_path, out_path)  # still downloadable, may not play inline

    counts = {k: len(v) for k, v in seen.items()}
    return {"frames": frames, "total": sum(counts.values()),
            "counts": counts, "playable": playable}
