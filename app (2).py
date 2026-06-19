"""
================================================================================
 DEEPGUARD :: DEEPFAKE FORENSICS & DETECTION SUITE
 Enterprise-grade single-file Streamlit application
--------------------------------------------------------------------------------
 NOTE ON SIMULATION:
 This application demonstrates a full forensic-UX pipeline (metadata
 extraction, frame sampling, multi-stage "model" analysis, visualization,
 and report export) using REAL file I/O (OpenCV / Pillow) for media handling,
 but the actual manipulation-probability SCORES are deterministically
 simulated (seeded from the file's SHA-256 hash) rather than produced by a
 trained deepfake-detection model. This keeps the app dependency-light and
 GPU-free so it runs on Streamlit Community Cloud's free tier. The UI makes
 this explicit to end users via a persistent disclaimer banner.
================================================================================
"""

import io
import os
import random
import tempfile
import time
import hashlib
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from PIL import Image, ImageDraw

try:
    import cv2
    CV2_AVAILABLE = True
except Exception:
    CV2_AVAILABLE = False


# ==============================================================================
# PAGE CONFIG
# ==============================================================================
st.set_page_config(
    page_title="DeepGuard | Deepfake Forensics Suite",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==============================================================================
# CUSTOM CSS — "CYBERSECURITY OPERATIONS CENTER" THEME
# ==============================================================================
CYBER_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Share+Tech+Mono&display=swap');

html, body, [class*="css"] { font-family: 'Share Tech Mono', monospace; }

.stApp {
    background: radial-gradient(circle at 12% -10%, #0d1b27 0%, #070c12 45%, #03050a 100%);
    color: #d6e4ec;
}

#MainMenu {visibility: hidden;}
footer {visibility: hidden;}

/* ---- Banner ---- */
.cyber-banner {
    padding: 1.5rem 1.9rem;
    border: 1px solid rgba(0,255,200,0.35);
    border-radius: 12px;
    background: linear-gradient(135deg, rgba(0,255,200,0.07), rgba(0,40,60,0.45));
    box-shadow: 0 0 28px rgba(0,255,210,0.14), inset 0 0 30px rgba(0,255,200,0.05);
    margin-bottom: 1.1rem;
}
.cyber-banner h1 {
    font-family: 'Orbitron', sans-serif;
    font-weight: 900;
    font-size: 1.9rem;
    letter-spacing: 1.4px;
    color: #54ffe0;
    text-shadow: 0 0 14px rgba(84,255,224,0.65);
    margin: 0;
}
.cyber-banner p {
    color: #7fa8b5;
    margin: 0.35rem 0 0 0;
    font-size: 0.88rem;
    letter-spacing: 0.4px;
}
.status-pill {
    display: inline-block; padding: 3px 14px; border-radius: 20px;
    border: 1px solid #39ff88; color: #39ff88; font-size: 0.72rem;
    letter-spacing: 1.5px; margin-top: 0.7rem;
    animation: pulseGlow 2.2s infinite ease-in-out;
}
@keyframes pulseGlow {
    0%   { box-shadow: 0 0 4px #39ff8855; }
    50%  { box-shadow: 0 0 18px #39ff88aa; }
    100% { box-shadow: 0 0 4px #39ff8855; }
}

/* ---- Disclaimer ---- */
.disclaimer {
    border: 1px dashed rgba(255,185,0,0.55);
    background: rgba(255,185,0,0.05);
    color: #e0c178;
    border-radius: 9px;
    padding: 0.75rem 1.05rem;
    font-size: 0.78rem;
    line-height: 1.4;
    margin-bottom: 1.1rem;
}

/* ---- Section tags ---- */
.section-tag {
    display: inline-block; font-family: 'Orbitron', sans-serif; font-size: 0.78rem;
    letter-spacing: 2px; color: #54ffe0; border-left: 3px solid #54ffe0;
    padding-left: 0.65rem; margin: 1.3rem 0 0.7rem 0; text-transform: uppercase;
}

/* ---- Metric / glowing cards ---- */
.metric-card {
    border-radius: 12px;
    border: 1px solid var(--mc-color, rgba(0,255,210,0.3));
    background: linear-gradient(160deg, rgba(255,255,255,0.035), rgba(0,255,210,0.025));
    padding: 1.0rem 1.15rem;
    margin-bottom: 0.6rem;
    box-shadow: 0 0 16px color-mix(in srgb, var(--mc-color, #54ffe0) 25%, transparent);
}
.metric-card .m-label {
    font-size: 0.66rem; letter-spacing: 1.4px; color: #7fa8b5; text-transform: uppercase;
}
.metric-card .m-value {
    font-family: 'Orbitron', sans-serif; font-size: 1.5rem; font-weight: 700; margin-top: 0.18rem;
    color: var(--mc-color, #54ffe0);
}

/* ---- Verdict box ---- */
.verdict-box {
    border-radius: 16px; padding: 1.6rem 1.8rem; text-align: center;
    border: 1px solid var(--mc-color, #54ffe0);
    background: linear-gradient(160deg, rgba(255,255,255,0.04), color-mix(in srgb, var(--mc-color, #54ffe0) 8%, transparent));
    box-shadow: 0 0 30px color-mix(in srgb, var(--mc-color, #54ffe0) 30%, transparent);
    margin-top: 0.6rem;
}
.verdict-box .v-title { font-size: 0.78rem; letter-spacing: 2px; color: #7fa8b5; text-transform: uppercase; }
.verdict-box .v-value {
    font-family: 'Orbitron', sans-serif; font-size: 2.6rem; font-weight: 900;
    color: var(--mc-color, #54ffe0); text-shadow: 0 0 18px color-mix(in srgb, var(--mc-color, #54ffe0) 60%, transparent);
    margin: 0.25rem 0;
}
.verdict-box .v-sub { font-size: 0.82rem; color: #aebfc6; }

/* ---- Misc ---- */
div[data-testid="stFileUploader"] {
    border: 1px dashed rgba(0,255,210,0.45);
    border-radius: 10px;
    padding: 0.6rem;
    background: rgba(0,255,210,0.02);
}
.stButton > button {
    font-family: 'Orbitron', sans-serif;
    background: linear-gradient(135deg, #0a3b34, #062a3a);
    color: #54ffe0;
    border: 1px solid #39ff88;
    letter-spacing: 1.4px;
    box-shadow: 0 0 10px rgba(57,255,136,0.25);
    width: 100%;
}
.stButton > button:hover {
    box-shadow: 0 0 20px rgba(57,255,136,0.55);
    border-color: #54ffe0;
    color: #ffffff;
}
code, pre { font-family: 'Share Tech Mono', monospace !important; }
hr { border-color: rgba(84,255,224,0.15); }
</style>
"""
st.markdown(CYBER_CSS, unsafe_allow_html=True)


# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================

def sha256_of_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def human_size(num_bytes: float) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if num_bytes < 1024.0:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f} TB"


def metric_card(col, label, value, icon="📊", color="#54ffe0"):
    col.markdown(
        f"""
        <div class="metric-card" style="--mc-color:{color};">
            <div class="m-label">{icon} &nbsp;{label}</div>
            <div class="m-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def extract_video_data(file_bytes: bytes, suffix=".mp4", n_samples=3):
    """Writes the uploaded video to a temp file and uses OpenCV to pull real
    metadata plus N randomly sampled, distinct decoded frames."""
    if not CV2_AVAILABLE:
        raise RuntimeError("OpenCV (cv2) is not available in this environment.")

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name

        cap = cv2.VideoCapture(tmp_path)
        if not cap.isOpened():
            raise RuntimeError("OpenCV could not decode this video container.")

        fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)

        frames = []
        if total_frames > 0:
            k = min(n_samples, total_frames)
            sample_idx = sorted(random.sample(range(total_frames), k))
            for idx in sample_idx:
                cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                ok, frame = cap.read()
                if ok:
                    frames.append((idx, Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))))
        else:
            # Fallback for containers with unreliable frame-count metadata:
            # sequentially buffer up to 300 frames then sample from memory.
            buffer = []
            while len(buffer) < 300:
                ok, frame = cap.read()
                if not ok:
                    break
                buffer.append(frame)
            total_frames = len(buffer)
            if total_frames:
                k = min(n_samples, total_frames)
                sample_idx = sorted(random.sample(range(total_frames), k))
                for idx in sample_idx:
                    frames.append((idx, Image.fromarray(cv2.cvtColor(buffer[idx], cv2.COLOR_BGR2RGB))))

        cap.release()
        duration = (total_frames / fps) if fps else 0.0
        meta = {
            "fps": round(fps, 2),
            "total_frames": total_frames,
            "width": width,
            "height": height,
            "duration_sec": round(duration, 2),
        }
        return meta, frames
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def generate_heatmap_overlay(img_pil: Image.Image, seed: int) -> Image.Image:
    """Synthesizes a localized 'manipulation' heatmap (jet-style colormap)
    blended over the source image, with bounding boxes around hot regions."""
    img = img_pil.convert("RGB")
    w, h = img.size
    arr = np.array(img).astype(np.float32)

    rng = np.random.default_rng(seed)
    n_blobs = int(rng.integers(2, 4))
    min_dim = max(min(w, h), 16)

    yy, xx = np.mgrid[0:h, 0:w]
    heat = np.zeros((h, w), dtype=np.float32)
    boxes = []

    for _ in range(n_blobs):
        cx = int(rng.integers(max(1, int(w * 0.2)), max(2, int(w * 0.8))))
        cy = int(rng.integers(max(1, int(h * 0.2)), max(2, int(h * 0.8))))
        sigma = max(6, int(min_dim * rng.uniform(0.08, 0.18)))
        intensity = float(rng.uniform(0.55, 1.0))
        blob = intensity * np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * sigma ** 2)))
        heat += blob
        boxes.append((cx, cy, sigma, round(intensity, 2)))

    heat = np.clip(heat, 0, 1)
    heat_rgb = np.zeros((h, w, 3), dtype=np.float32)
    heat_rgb[..., 0] = np.clip(1.6 * heat - 0.4, 0, 1) * 255          # Red channel (hot)
    heat_rgb[..., 1] = np.clip(1 - 2 * np.abs(heat - 0.5), 0, 1) * 255  # Green mid-band
    heat_rgb[..., 2] = np.clip(1.6 * (1 - heat) - 0.4, 0, 1) * 255    # Blue (cold)

    alpha = (heat[..., None] * 0.55)
    blended = arr * (1 - alpha) + heat_rgb * alpha
    out = Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8))

    draw = ImageDraw.Draw(out)
    box_w = max(2, int(min_dim * 0.005))
    for (cx, cy, sigma, intensity) in boxes:
        x0, y0, x1, y1 = cx - sigma * 1.5, cy - sigma * 1.5, cx + sigma * 1.5, cy + sigma * 1.5
        draw.rectangle([x0, y0, x1, y1], outline=(255, 50, 90), width=box_w)
        draw.text((x0, max(0, y0 - 14)), f"ANOMALY {int(intensity * 100)}%", fill=(255, 110, 130))

    return out


def generate_timeline(seed: int, n_points: int = 60) -> np.ndarray:
    rng = np.random.default_rng(seed)
    base = np.clip(rng.normal(0.18, 0.06, n_points), 0.02, 1.0)
    n_spikes = int(rng.integers(2, 5))
    for _ in range(n_spikes):
        center = int(rng.integers(0, n_points))
        width = int(rng.integers(2, 6))
        height = float(rng.uniform(0.45, 0.97))
        for j in range(max(0, center - width), min(n_points, center + width)):
            dist = abs(j - center)
            base[j] = max(base[j], height * np.exp(-(dist ** 2) / (2 * (width / 2) ** 2)))
    return np.clip(base, 0, 1)


def generate_component_breakdown(seed: int) -> dict:
    rng = random.Random(seed + 999)
    cats = [
        "Face Blend Consistency",
        "Lighting Inconsistency",
        "Audio-to-Video Sync",
        "Compression Artifacts",
    ]
    return {c: round(rng.uniform(0.08, 0.95), 3) for c in cats}


def plot_timeline(probs: np.ndarray, x_label: str) -> go.Figure:
    x = list(range(len(probs)))
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x, y=probs, mode="lines", name="Manipulation Probability",
        line=dict(color="#39ff88", width=2.3),
        fill="tozeroy", fillcolor="rgba(57,255,136,0.09)",
    ))
    fig.add_hline(y=0.5, line_dash="dash", line_color="#ff5470",
                  annotation_text="Decision Threshold", annotation_font_color="#ff5470")
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#cfd8dc", family="Share Tech Mono"),
        height=340,
        margin=dict(l=10, r=10, t=30, b=10),
        xaxis_title=x_label,
        yaxis_title="Manipulation Probability",
        yaxis=dict(range=[0, 1]),
        showlegend=False,
    )
    return fig


def plot_radar(scores: dict) -> go.Figure:
    cats = list(scores.keys())
    vals = list(scores.values())
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=vals + [vals[0]], theta=cats + [cats[0]],
        fill="toself", line_color="#54ffe0", fillcolor="rgba(84,255,224,0.18)",
        name="Forensic Score",
    ))
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        polar=dict(bgcolor="rgba(0,0,0,0)",
                   radialaxis=dict(visible=True, range=[0, 1], color="#7fa8b5")),
        font=dict(color="#cfd8dc", family="Share Tech Mono"),
        height=380,
        margin=dict(l=40, r=40, t=40, b=20),
        showlegend=False,
    )
    return fig


def plot_bar(scores: dict) -> go.Figure:
    cats = list(scores.keys())
    vals = list(scores.values())
    colors = ["#39ff88" if v < 0.5 else "#ff5470" for v in vals]
    fig = go.Figure(go.Bar(x=cats, y=vals, marker_color=colors, marker_line_width=0))
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#cfd8dc", family="Share Tech Mono"),
        height=380,
        yaxis=dict(range=[0, 1]),
        margin=dict(l=10, r=10, t=30, b=70),
    )
    return fig


PIPELINE_STEPS = [
    {
        "key": "metadata",
        "name": "METADATA VERIFICATION",
        "logs": [
            "[INIT] Mounting evidence file into isolated sandbox...",
            "[SCAN] Parsing container atoms / EXIF tag table...",
            "[SCAN] Cross-referencing encoder signature against known GAN export profiles...",
            "[HASH] Verifying SHA-256 chain-of-custody integrity...",
            "[DONE] Metadata layer verification complete.",
        ],
    },
    {
        "key": "face_mesh",
        "name": "BIOMETRIC FACE MESH ALIGNMENT",
        "logs": [
            "[INIT] Loading 468-point facial landmark topology...",
            "[SCAN] Detecting primary facial bounding region(s)...",
            "[SCAN] Aligning mesh to canonical frontal orientation...",
            "[CALC] Computing inter-frame landmark deformation delta...",
            "[DONE] Biometric alignment pass complete.",
        ],
    },
    {
        "key": "frequency",
        "name": "FREQUENCY DOMAIN ANALYSIS",
        "logs": [
            "[INIT] Applying 2D Fast Fourier Transform to luminance channel...",
            "[SCAN] Isolating high-frequency sub-bands...",
            "[SCAN] Searching for periodic GAN up-sampling fingerprints...",
            "[CALC] Computing spectral anomaly index...",
            "[DONE] Frequency-domain scan complete.",
        ],
    },
    {
        "key": "temporal",
        "name": "RNN TEMPORAL CONSISTENCY",
        "logs": [
            "[INIT] Loading sequential frame embedding buffer...",
            "[SCAN] Running Bi-LSTM temporal coherence check...",
            "[SCAN] Evaluating blink-rate & micro-expression continuity...",
            "[CALC] Aggregating temporal drift score...",
            "[DONE] Temporal consistency analysis complete.",
        ],
    },
]


def run_pipeline(seed: int) -> dict:
    rng = random.Random(seed)
    progress = st.progress(0)
    scores = {}
    for i, step in enumerate(PIPELINE_STEPS):
        with st.status(f"STEP {i + 1}/4 — {step['name']}", expanded=True) as status:
            log_box = st.empty()
            shown = []
            for line in step["logs"]:
                shown.append(line)
                log_box.code("\n".join(shown), language="bash")
                time.sleep(rng.uniform(0.16, 0.35))
            score = round(rng.uniform(0.12, 0.93), 3)
            scores[step["key"]] = score
            shown.append(f"[SCORE] anomaly_index = {score}")
            log_box.code("\n".join(shown), language="bash")
            status.update(label=f"STEP {i + 1}/4 — {step['name']}  ✅ COMPLETE", state="complete")
        progress.progress((i + 1) / len(PIPELINE_STEPS))
    return scores


def build_report(filename, file_hash, media_type, meta_info, pipeline_scores,
                  breakdown_scores, overall, verdict) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = []
    lines.append("=" * 72)
    lines.append("DEEPGUARD CRYPTOGRAPHIC FORENSIC AUDIT REPORT  [SIMULATION MODE]")
    lines.append("=" * 72)
    lines.append(f"Report Generated   : {ts}")
    lines.append(f"Evidence File      : {filename}")
    lines.append(f"SHA-256 Hash       : {file_hash}")
    lines.append(f"Media Type         : {media_type}")
    if meta_info:
        lines.append("Extracted Metadata :")
        for k, v in meta_info.items():
            lines.append(f"    - {k}: {v}")
    lines.append("")
    lines.append("-" * 72)
    lines.append("PIPELINE STAGE RESULTS")
    lines.append("-" * 72)
    for k, v in pipeline_scores.items():
        lines.append(f"  {k.upper():<22} anomaly_index = {v}")
    lines.append("")
    lines.append("-" * 72)
    lines.append("COMPONENT FORENSIC BREAKDOWN")
    lines.append("-" * 72)
    for k, v in breakdown_scores.items():
        lines.append(f"  {k:<28} confidence = {v}")
    lines.append("")
    lines.append("-" * 72)
    lines.append("FINAL VERDICT")
    lines.append("-" * 72)
    lines.append(f"  Aggregate Manipulation Probability : {overall * 100:.1f}%")
    lines.append(f"  Classification                     : {verdict}")
    lines.append("")
    lines.append("=" * 72)
    lines.append("DISCLAIMER: This report was produced by a deterministic, seeded")
    lines.append("simulation of a forensic pipeline for demonstration / educational")
    lines.append("purposes. It does NOT reflect the output of a trained deepfake")
    lines.append("detection model and must not be used as evidence in legal,")
    lines.append("journalistic, or accusatory contexts.")
    lines.append("=" * 72)
    return "\n".join(lines)


# ==============================================================================
# HEADER
# ==============================================================================
st.markdown(
    """
    <div class="cyber-banner">
      <h1>🛡️ DEEPGUARD // DEEPFAKE FORENSICS &amp; DETECTION SUITE</h1>
      <p>Multi-Modal Media Authentication &middot; Biometric &amp; Frequency-Domain Forensics &middot; Build v3.2.1-ENT</p>
      <span class="status-pill">● SYSTEM OPERATIONAL</span>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="disclaimer">
    ⚠️ <b>SIMULATION NOTICE:</b> File handling, metadata extraction, frame sampling, and the heatmap
    overlay below are computed from your <i>real</i> uploaded file using OpenCV / Pillow. The model
    pipeline, probability scores, and verdict are an illustrative, deterministically-seeded simulation
    built for UI/UX demonstration — they are <b>not</b> produced by a trained deepfake-detection model
    and should not be relied on for real authentication decisions.
    </div>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# SIDEBAR
# ==============================================================================
with st.sidebar:
    st.markdown("### ⚙️ ANALYSIS CONFIGURATION")
    sensitivity = st.slider("Detection Sensitivity Threshold", 0.10, 0.90, 0.50, 0.05)
    n_frames_to_sample = st.slider("Video Frames to Sample", 3, 6, 3)
    st.markdown("---")
    st.markdown("**Active Model Stack**")
    st.code(
        "MetaVerify-X     v1.2  (Container/EXIF)\n"
        "FaceMesh-468     v2.0  (Biometric Align)\n"
        "SpectralNet-FFT  v1.4  (Freq. Domain)\n"
        "TemporalRNN-LSTM v3.1  (Sequence)",
        language=None,
    )
    st.markdown("---")
    st.caption("DeepGuard Forensics Suite — simulated engine.\nFor demonstration purposes only.")


# ==============================================================================
# FILE UPLOAD & MAIN PIPELINE
# ==============================================================================
uploaded_file = st.file_uploader(
    "📤 UPLOAD EVIDENCE FILE", type=["jpg", "jpeg", "png", "mp4"]
)

if uploaded_file is not None:
    file_bytes = uploaded_file.getvalue()
    file_hash = sha256_of_bytes(file_bytes)
    seed = int(file_hash[:8], 16)
    random.seed(seed)  # makes the per-file random.sample() of video frames stable
    is_video = (uploaded_file.type or "").startswith("video") or uploaded_file.name.lower().endswith(".mp4")

    st.markdown('<div class="section-tag">01 // EVIDENCE INTAKE &amp; METADATA EXTRACTION</div>', unsafe_allow_html=True)

    preview_images = []
    meta_info = {}
    media_type_label = "Video (MP4)" if is_video else "Still Image"

    try:
        if is_video:
            with st.spinner("Decoding container & extracting real metadata via OpenCV..."):
                meta, sampled_frames = extract_video_data(file_bytes, n_samples=n_frames_to_sample)

            meta_info = {
                "Resolution": f"{meta['width']}×{meta['height']}",
                "FPS": meta["fps"],
                "Total Frames": meta["total_frames"],
                "Duration (s)": meta["duration_sec"],
            }

            cols = st.columns(4)
            metric_card(cols[0], "FILE SIZE", human_size(len(file_bytes)), "💾")
            metric_card(cols[1], "RESOLUTION", f"{meta['width']}×{meta['height']}", "🖥️")
            metric_card(cols[2], "DURATION", f"{meta['duration_sec']}s @ {meta['fps']}fps", "⏱️")
            metric_card(cols[3], "SHA-256", file_hash[:12] + "…", "🔑", color="#ff5470")

            if sampled_frames:
                st.markdown('<div class="section-tag">02 // FRAME BREAKDOWN EXTRACTION</div>', unsafe_allow_html=True)
                fcols = st.columns(len(sampled_frames))
                for c, (idx, frame_img) in zip(fcols, sampled_frames):
                    c.image(frame_img, caption=f"Sampled Frame #{idx}", use_container_width=True)
                preview_images = sampled_frames
            else:
                st.error("Frame extraction returned no usable frames for this video container.")

        else:
            pil_img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
            meta_info = {
                "Dimensions": f"{pil_img.width}×{pil_img.height}",
                "Format": uploaded_file.type or "image",
            }

            cols = st.columns(4)
            metric_card(cols[0], "FILE SIZE", human_size(len(file_bytes)), "💾")
            metric_card(cols[1], "DIMENSIONS", f"{pil_img.width}×{pil_img.height}", "🖥️")
            metric_card(cols[2], "FORMAT", uploaded_file.type or "image", "🧾")
            metric_card(cols[3], "SHA-256", file_hash[:12] + "…", "🔑", color="#ff5470")

            st.markdown('<div class="section-tag">02 // SOURCE PREVIEW</div>', unsafe_allow_html=True)
            st.image(pil_img, caption=uploaded_file.name, width=420)
            preview_images = [(0, pil_img)]

    except Exception as exc:
        st.error(f"⚠️ File processing failed: {exc}")
        st.stop()

    # --------------------------------------------------------------------
    # PIPELINE TRIGGER
    # --------------------------------------------------------------------
    st.markdown('<div class="section-tag">03 // MULTI-MODEL ANALYSIS PIPELINE</div>', unsafe_allow_html=True)
    run_clicked = st.button("🚀 INITIATE FORENSIC SCAN", use_container_width=True)

    state_key = f"pipeline_{file_hash}"
    if run_clicked:
        st.session_state[state_key] = run_pipeline(seed)

    if state_key in st.session_state:
        pipeline_scores = st.session_state[state_key]
        breakdown_scores = generate_component_breakdown(seed)
        timeline = generate_timeline(seed, n_points=60)

        overall = round(
            0.5 * float(np.mean(list(pipeline_scores.values())))
            + 0.5 * float(np.mean(list(breakdown_scores.values()))),
            3,
        )
        is_fake = overall >= sensitivity
        verdict = "LIKELY MANIPULATED" if is_fake else "LIKELY AUTHENTIC"
        verdict_color = "#ff5470" if is_fake else "#39ff88"

        # ------------------------------------------------------------
        # VISUALIZATIONS
        # ------------------------------------------------------------
        st.markdown('<div class="section-tag">04 // FORENSIC PROBABILITY TIMELINE</div>', unsafe_allow_html=True)
        x_label = "Frame Index (sampled across clip)" if is_video else "Analysis Window (sliding patch index)"
        st.plotly_chart(plot_timeline(timeline, x_label), use_container_width=True)

        st.markdown('<div class="section-tag">05 // COMPONENT FORENSIC BREAKDOWN</div>', unsafe_allow_html=True)
        rc1, rc2 = st.columns(2)
        with rc1:
            st.plotly_chart(plot_radar(breakdown_scores), use_container_width=True)
        with rc2:
            st.plotly_chart(plot_bar(breakdown_scores), use_container_width=True)

        # ------------------------------------------------------------
        # HEATMAP
        # ------------------------------------------------------------
        st.markdown('<div class="section-tag">06 // INTERACTIVE MANIPULATION HEATMAP</div>', unsafe_allow_html=True)
        if preview_images:
            frame_labels = [f"Frame #{idx}" for idx, _ in preview_images]
            chosen = st.selectbox("Select extracted frame to inspect", frame_labels, index=0)
            chosen_img = preview_images[frame_labels.index(chosen)][1]

            hc1, hc2 = st.columns(2)
            with hc1:
                st.image(chosen_img, caption="Original Frame", use_container_width=True)
            with hc2:
                heat_seed = seed + frame_labels.index(chosen)
                st.image(
                    generate_heatmap_overlay(chosen_img, heat_seed),
                    caption="Localized Anomaly Heatmap Overlay",
                    use_container_width=True,
                )

        # ------------------------------------------------------------
        # VERDICT
        # ------------------------------------------------------------
        st.markdown('<div class="section-tag">07 // AGGREGATE VERDICT</div>', unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="verdict-box" style="--mc-color:{verdict_color};">
                <div class="v-title">Aggregate Manipulation Probability</div>
                <div class="v-value">{overall * 100:.1f}%</div>
                <div class="v-sub">Classification: <b>{verdict}</b> &nbsp;|&nbsp; Threshold: {sensitivity * 100:.0f}%</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander("📋 View raw pipeline & component scores"):
            score_df = pd.DataFrame(
                {
                    "Stage": list(pipeline_scores.keys()) + list(breakdown_scores.keys()),
                    "Score": list(pipeline_scores.values()) + list(breakdown_scores.values()),
                    "Group": ["Pipeline"] * len(pipeline_scores) + ["Component"] * len(breakdown_scores),
                }
            )
            st.dataframe(score_df, use_container_width=True, hide_index=True)

        # ------------------------------------------------------------
        # EXPORT / REPORTING
        # ------------------------------------------------------------
        st.markdown('<div class="section-tag">08 // CRYPTOGRAPHIC FORENSIC AUDIT REPORT</div>', unsafe_allow_html=True)
        report_text = build_report(
            filename=uploaded_file.name,
            file_hash=file_hash,
            media_type=media_type_label,
            meta_info=meta_info,
            pipeline_scores=pipeline_scores,
            breakdown_scores=breakdown_scores,
            overall=overall,
            verdict=verdict,
        )
        with st.expander("Preview full report", expanded=False):
            st.code(report_text, language=None)

        st.download_button(
            label="⬇️ DOWNLOAD FORENSIC AUDIT REPORT (.txt)",
            data=report_text,
            file_name=f"deepguard_report_{file_hash[:10]}.txt",
            mime="text/plain",
            use_container_width=True,
        )

else:
    st.info("Upload a JPG/PNG image or an MP4 video above to begin a forensic scan.")

st.markdown("---")
st.caption(
    "DeepGuard Forensics Suite · Simulated analysis engine for demonstration purposes only · "
    "Built with Streamlit, OpenCV, Pillow & Plotly."
)
