import { useEffect, useRef, useState } from "react";
import { detectImage, detectVideo } from "../api.js";
import Counts from "./Counts.jsx";

export default function Detector({ mode }) {
  const isImage = mode === "image";
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [drag, setDrag] = useState(false);

  useEffect(() => {
    if (!file) return setPreview(null);
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function pick(f) {
    if (!f) return;
    if (!f.type.startsWith(isImage ? "image/" : "video/")) {
      setError(`Please choose a ${mode} file.`);
      return;
    }
    setError("");
    setResult(null);
    setFile(f);
  }

  async function run() {
    setLoading(true);
    setError("");
    setResult(null);
    try {
      setResult(await (isImage ? detectImage(file) : detectVideo(file)));
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section>
      <div
        className={`drop ${drag ? "drag" : ""}`}
        onClick={() => inputRef.current.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          pick(e.dataTransfer.files[0]);
        }}
      >
        <input
          ref={inputRef}
          type="file"
          hidden
          accept={isImage ? "image/*" : "video/*"}
          onChange={(e) => pick(e.target.files[0])}
        />
        {file ? (
          <p>
            <strong>{file.name}</strong> ({(file.size / 1024 / 1024).toFixed(1)} MB) — click to
            change
          </p>
        ) : (
          <p>
            Drop {isImage ? "an image" : "a video"} here, or <u>browse</u>
          </p>
        )}
      </div>

      {error && <div className="error">{error}</div>}

      <button className="primary" disabled={!file || loading} onClick={run}>
        {loading
          ? isImage
            ? "Detecting…"
            : "Processing video (this can take a while)…"
          : "Detect vehicles"}
      </button>

      <div className="grid">
        <div className="panel">
          <h3>Original</h3>
          {preview ? (
            isImage ? (
              <img src={preview} alt="original" />
            ) : (
              <video src={preview} controls />
            )
          ) : (
            <div className="placeholder">Nothing selected</div>
          )}
        </div>

        <div className="panel">
          <h3>Result</h3>
          {loading && <div className="placeholder">Running model…</div>}
          {!loading && !result && <div className="placeholder">No result yet</div>}
          {result && isImage && <img src={result.image} alt="annotated" />}
          {result && !isImage && (
            <>
              <video src={result.video_url} controls />
              <a className="link" href={result.video_url} download>
                Download annotated video
              </a>
              {!result.playable && (
                <p className="hint">
                  Install ffmpeg on the server for in-browser playback; the file is still
                  downloadable.
                </p>
              )}
            </>
          )}
        </div>
      </div>

      {result && (
        <>
          <Counts
            total={result.total}
            counts={result.counts}
            label={isImage ? "detected" : "unique vehicles"}
          />
          {!isImage && <p className="hint">{result.frames} frames processed.</p>}
          {isImage && result.detections.length > 0 && (
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Type</th>
                  <th>Confidence</th>
                  <th>Box (x1, y1, x2, y2)</th>
                </tr>
              </thead>
              <tbody>
                {result.detections.map((d, i) => (
                  <tr key={i}>
                    <td>{i + 1}</td>
                    <td>{d.label}</td>
                    <td>{(d.confidence * 100).toFixed(1)}%</td>
                    <td>{d.box.join(", ")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      )}
    </section>
  );
}
