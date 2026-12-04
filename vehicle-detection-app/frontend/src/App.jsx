import { useState } from "react";
import Detector from "./components/Detector.jsx";

export default function App() {
  const [mode, setMode] = useState("image");
  return (
    <div className="app">
      <header>
        <h1>🚗 Vehicle Detection</h1>
        <p>Detect and count cars, motorcycles, buses and trucks with YOLOv8.</p>
      </header>
      <nav className="tabs">
        {["image", "video"].map((m) => (
          <button key={m} className={mode === m ? "active" : ""} onClick={() => setMode(m)}>
            {m === "image" ? "Image" : "Video"}
          </button>
        ))}
      </nav>
      {/* key forces a fresh state when switching tabs */}
      <Detector key={mode} mode={mode} />
    </div>
  );
}
