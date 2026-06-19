# 🛡️ DeepGuard — Deepfake Forensics & Detection Suite

An enterprise-styled, single-file Streamlit application that demonstrates a full
deepfake-forensics UX: file intake, real metadata/frame extraction, a simulated
multi-stage analysis pipeline, forensic visualizations, an anomaly heatmap, and
a downloadable audit report.

> ⚠️ **Important — Simulation Disclaimer**
> File handling, metadata extraction, frame sampling, and the heatmap overlay
> are computed from your **real** uploaded file using OpenCV / Pillow. The
> detection **scores and verdict are a deterministic, seeded simulation** built
> for UI/UX demonstration — they are **not** produced by a trained deepfake
> detection model. Do not use this tool to make real authentication,
> journalistic, or legal decisions. See [Replacing the Simulated Model](#replacing-the-simulated-model)
> below if you want to wire in a real classifier.

---

## Features

- **Cyber Ops Center UI** — dark theme, glowing metric cards, Orbitron/Share
  Tech Mono typography, animated status indicators (custom CSS via `st.markdown`)
- **Real file processing** — SHA-256 hashing, OpenCV video decoding, Pillow
  image handling; actual resolution, fps, duration, and file size are extracted
- **Frame Breakdown Extraction** — 3–6 distinct frames randomly sampled from
  uploaded video and displayed side-by-side
- **4-Stage Simulated Pipeline** — Metadata Verification → Biometric Face Mesh
  Alignment → Frequency Domain Analysis → RNN Temporal Consistency, each with
  live streaming terminal-style logs (`st.status` + `st.code`)
- **Forensic visualizations (Plotly)** — frame-by-frame probability timeline,
  radar chart and bar chart for Face Blend / Lighting / Audio-Video Sync /
  Compression Artifacts
- **Interactive heatmap overlay** — Gaussian "anomaly" regions with bounding
  boxes rendered over a selected extracted frame
- **Cryptographic Forensic Audit Report** — downloadable `.txt` report with
  file hash, timestamps, all stage/component scores, and final verdict

---

## Project Structure

```
.
├── app.py              # The full Streamlit application
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

---

## Quick Start (Local)

**Requirements:** Python 3.9+

```bash
# 1. Clone / download the project files into one folder
cd deepguard

# 2. (Recommended) create a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
streamlit run app.py
```

The app will open automatically at `http://localhost:8501`.

---

## Deploying to Streamlit Community Cloud

1. Push `app.py`, `requirements.txt`, and `README.md` to a GitHub repository.
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in, and click
   **New app**.
3. Select your repo/branch and set the main file path to `app.py`.
4. Deploy. No GPU or external API keys are required — everything runs on
   free-tier CPU resources.

> The app deliberately avoids any large local model weights or GPU
> dependencies so it stays compatible with Streamlit's free hosting tier.

---

## Usage

1. Open the app and (optionally) adjust **Detection Sensitivity Threshold**
   and **Video Frames to Sample** in the sidebar.
2. Upload a `.jpg`, `.png`, or `.mp4` file.
3. Review the auto-extracted **metadata** and **sampled frames**.
4. Click **🚀 INITIATE FORENSIC SCAN** to run the simulated pipeline and watch
   the live terminal logs.
5. Explore the **probability timeline**, **radar/bar breakdown**, and
   **heatmap overlay** (selectable per extracted frame).
6. Review the **aggregate verdict**, then expand and **download the audit
   report**.

---

## How the Simulation Works

To keep the app fast, dependency-light, and reproducible without a trained
model, all "model" scores are derived deterministically from the uploaded
file's SHA-256 hash (`int(sha256[:8], 16)` is used to seed Python's and
NumPy's RNGs). This means:

- The **same file** will always produce the **same scores, timeline shape,
  and heatmap regions** across runs.
- Different files produce different, file-specific-looking results, without
  needing any actual inference.

This is intentional for demo stability — but it also means scores carry **no
real forensic signal**.

---

## Replacing the Simulated Model

To turn this into a real detector, the main integration points in `app.py` are:

| Function | Purpose | What to replace it with |
|---|---|---|
| `run_pipeline()` | Produces the 4 stage scores | Call your real models (face-mesh aligner, FFT/CNN classifier, temporal RNN) and replace `rng.uniform(...)` with actual inference output |
| `generate_component_breakdown()` | Face Blend / Lighting / A-V Sync / Compression scores | Replace with real sub-model or heuristic outputs |
| `generate_timeline()` | Frame-by-frame probability curve | Replace with your per-frame/per-window model probabilities |
| `generate_heatmap_overlay()` | Localized anomaly heatmap | Replace synthetic Gaussian blobs with a real Grad-CAM / attention map |

Keep the rest of the UI (CSS, layout, report builder) as-is — it's
model-agnostic.

---

## Tech Stack

- [Streamlit](https://streamlit.io/) — UI framework
- [OpenCV (headless)](https://pypi.org/project/opencv-python-headless/) — video decoding & frame extraction
- [Pillow](https://python-pillow.org/) — image handling & heatmap drawing
- [Plotly](https://plotly.com/python/) — interactive charts
- [NumPy](https://numpy.org/) / [Pandas](https://pandas.pydata.org/) — numerical & tabular data

---

## License & Disclaimer

This project is provided for educational and UI/UX demonstration purposes
only. It does not contain or claim to contain a validated deepfake detection
model. Do not represent its output as forensic evidence.
