<p align="center">
  <img src="https://img.shields.io/badge/Angular-20-DD0031?logo=angular&logoColor=white" alt="Angular 20" />
  <img src="https://img.shields.io/badge/FastAPI-0.104-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/PyTorch-1D--CNN-EE4C2C?logo=pytorch&logoColor=white" alt="PyTorch" />
  <img src="https://img.shields.io/badge/ONNX_Runtime-inference-005CED?logo=onnx&logoColor=white" alt="ONNX Runtime" />
  <img src="https://img.shields.io/badge/MongoDB-Atlas-47A248?logo=mongodb&logoColor=white" alt="MongoDB Atlas" />
  <img src="https://img.shields.io/badge/WebGazer.js-Eye_Tracking-FF6F00" alt="WebGazer.js" />
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License: MIT" />
</p>

<p align="center"><b>English</b> · <a href="README.tr.md">Türkçe</a></p>

# Gaze-Driven Ad Effectiveness Dashboard

**Measuring where people look at advertisements using only a standard webcam, and turning that gaze data into attention metrics, heatmaps and automated reports.**

The system records gaze with WebGazer.js in the browser, separates fixations from saccades with either a velocity threshold (I-VT) or a 1D convolutional neural network trained on lab-grade eye-tracking data, and computes attention metrics per ad and per region of interest. Aggregated results are summarised by a large language model (Gemini) into a written ad-effectiveness report.

This project was developed as an undergraduate graduation project.

---

## Contents

- [How it works](#how-it-works)
- [Fixation / saccade classification](#fixation--saccade-classification)
- [Attention metrics](#attention-metrics)
- [Limitations and research directions](#limitations-and-research-directions)
- [Architecture](#architecture)
- [Getting started](#getting-started)
- [API overview](#api-overview)
- [License](#license)

---

## How it works

```mermaid
graph LR
    A[Webcam] --> B[WebGazer.js<br/>gaze estimation]
    B --> C[9-point calibration]
    C --> D[Raw gaze points<br/>x, y, t]
    D --> E{Event detection}
    E -->|I-VT| F[Fixations / saccades]
    E -->|1D-CNN| F
    F --> G[Metrics: fixation time,<br/>ROI scores, entropy]
    G --> H[Heatmap & admin dashboard]
    G --> I[LLM report<br/>Gemini]
```

1. A participant picks an ad and completes a 9-point calibration.
2. While they view the ad, WebGazer.js streams gaze estimates from the webcam to the backend.
3. The backend classifies each gaze point as part of a fixation or a saccade and computes metrics.
4. Admins inspect heatmaps and metrics, define custom regions of interest (ROIs) on each ad, and generate a written report once enough sessions (31+) have been collected.

---

## Fixation / saccade classification

Two methods are available and can be compared on the same session.

### I-VT (baseline)

Velocity-threshold identification: a gaze point is a saccade if the velocity from the previous point exceeds 0.5 px/ms, otherwise it is part of a fixation.

### 1D-CNN (learned)

A compact 1D convolutional network trained on [GazeBase](https://doi.org/10.1038/s41597-021-00959-y) (Griffith et al., *Scientific Data*, 2021), a large public dataset of 322 participants recorded with an EyeLink 1000 eye tracker at 1000 Hz. Fixation and saccade labels come from the EyeLink event parser.

| | |
| --- | --- |
| Input | Sliding window of 50 samples (50 ms at 1000 Hz), stride 25 |
| Features | x, y, dx, dy, velocity, acceleration (z-scored per window) |
| Label | Event label of the window's centre sample (fixation = 0, saccade = 1) |
| Architecture | 3 × [Conv1D → BatchNorm → ReLU] (32, 64, 128 channels) → global average pooling → dropout 0.3 → FC 64 → FC 2 (~45k parameters) |
| Training data | GazeBase Rounds 1–2; reading, random saccade, horizontal saccade and fixation tasks |
| Split | By subject, 70 / 15 / 15 (no participant appears in more than one split) |
| Training | Class-weighted cross-entropy, Adam (lr 1e-3, weight decay 1e-4), batch 256, early stopping |
| Deployment | Exported to ONNX and served with ONNX Runtime on CPU inside the FastAPI backend |

A bidirectional LSTM variant is also implemented for comparison (`CNN_model/model.py`).

**Results on the held-out test subjects (GazeBase):**

| Class | Precision | Recall |
| --- | --- | --- |
| Fixation | 0.992 | 0.981 |
| Saccade | 0.945 | 0.976 |

Overall accuracy 97.98 %, macro F1 0.973.

> [!NOTE]
> Saccade windows are oversampled to a 1:3 ratio inside each recording before the subject split, so the test set also contains duplicated saccade windows. The figures above should therefore be read as optimistic; re-evaluation on the original, non-oversampled test distribution is planned.

**Applying the model to webcam data.** WebGazer produces roughly 30 samples per second. At inference time the backend takes windows of 15 webcam samples (about 500 ms) and linearly interpolates them to the 50-sample input the network expects (`gaze-backend/utils/cnn_classifier.py`). See [Limitations](#limitations-and-research-directions) for why this matters.

Training, evaluation and export scripts are in [`CNN_model/`](CNN_model); a Colab notebook is included for GPU training.

---

## Attention metrics

| Metric | Definition |
| --- | --- |
| Fixation count / duration | Number of fixation points and total time spent in fixations |
| ROI interest score | Number of fixations inside each region of interest. ROIs are either drawn by an admin in the ROI editor (stored in normalised 0–1 ad coordinates) or a default 3 × 3 grid |
| Gaze entropy | Shannon entropy of gaze points over a 10 × 10 grid on the ad: low values mean focused attention, high values mean scattered attention |
| Heatmap | Gaze density rendered with heatmap.js |

---

## Limitations and research directions

- **Domain shift between lab and webcam data.** The CNN is trained on clean 1000 Hz lab recordings but deployed on noisy, roughly 30 Hz webcam estimates. Window length, temporal scale and noise level all differ, so its accuracy on webcam data has not yet been measured. Quantifying this gap and closing it (webcam-like data augmentation, domain adaptation with unlabelled webcam data, learned temporal upsampling instead of linear interpolation) is the planned next step of this work.
- **No webcam ground truth yet.** Evaluating event detection on webcam data requires recordings with known gaze behaviour, for example target-jump paradigms where saccade timing is known.
- **Metric validity.** ROI scores and entropy have not yet been validated against external outcomes such as ad recall or preference.
- **Gaze data is personal data.** Any data collection with participants requires informed consent and ethics approval.

---

## Architecture

```
GazeDrivenAdEffectivenessDashboard/
├── CNN_model/            # PyTorch training, evaluation, ONNX export, Colab notebook
│   └── checkpoints/      # Trained weights, ONNX model, training_results.json
├── gaze-backend/         # FastAPI REST API (Python)
│   ├── routes/           # auth, sessions, ROIs, reports, settings
│   ├── services/         # Gemini report generation, SMTP e-mail
│   └── utils/            # I-VT, entropy, ROI scoring, ONNX CNN inference, JWT
└── gaze-hmi/             # Angular 20 frontend (SSR)
    ├── src/app/pages/    # login, ad selection, calibration, heatmap, admin, ROI editor, reports
    └── public/           # WebGazer.js, heatmap.js, sample ads
```

| Layer | Technology |
| --- | --- |
| Frontend | Angular 20, TypeScript, SSR, heatmap.js, SweetAlert2, html2canvas |
| Gaze estimation | WebGazer.js (in-browser, webcam) |
| Backend | FastAPI, Uvicorn, Python 3.10+ |
| ML | PyTorch (training), ONNX Runtime (inference), NumPy, scikit-learn |
| Database | MongoDB Atlas |
| Auth | JWT, bcrypt, role-based access (admin / user) |
| Reports | Google Gemini 2.5 Flash, Gmail SMTP |

---

## Getting started

**Requirements:** Python 3.10+, Node.js 18+, npm 9+, a MongoDB Atlas cluster (free tier is enough).

```bash
git clone https://github.com/sevvallb/GazeDrivenAdEffectivenessDashboard.git
cd GazeDrivenAdEffectivenessDashboard
```

Quick setup scripts are provided (`setup.sh` / `setup.bat`, then `start.sh` / `start.bat`). To run the parts manually:

**Backend**

```bash
cd gaze-backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env_exp .env                                   # then fill in the values below
uvicorn main:app --reload                          # http://localhost:8000, docs at /docs
```

| Variable | Purpose | Required |
| --- | --- | --- |
| `MONGODB_URL` | MongoDB Atlas connection string | Yes |
| `SECRET_KEY` | JWT signing key | Yes |
| `DATABASE_NAME` | Database name (default `gaze_dashboard`) | No |
| `FRONTEND_URL` | Allowed CORS origin | No |
| `GEMINI_API_KEY` | Report generation | For reports |
| `SMTP_EMAIL`, `SMTP_PASSWORD` | Sending reports by e-mail (Gmail app password) | For e-mail |

**Frontend**

```bash
cd gaze-hmi
npm install
npm start                                          # http://localhost:4200
```

**Training the CNN (optional)**

Download GazeBase v2.0 into `CNN_model/GazeBase_v2_0/`, then:

```bash
cd CNN_model
pip install -r requirements.txt
python train.py
python evaluate.py
python export_onnx.py
```

> [!CAUTION]
> A default admin account is created on first start. Set `DEFAULT_ADMIN_PASSWORD` in `.env` before deploying anywhere public.

---

## API overview

Interactive documentation is served by FastAPI at `/docs` (Swagger) and `/redoc`.

| Area | Main endpoints |
| --- | --- |
| Auth | `POST /api/auth/login`, `POST /api/auth/verify`, `GET /api/auth/user-role` |
| Sessions | `POST /api/sessions/`, `POST /api/sessions/{id}/process`, `GET /api/sessions/{id}/metrics`, `GET /api/sessions/` |
| ROIs | `GET` / `PUT` / `DELETE /api/rois/{ad_id}` |
| Reports | `GET /api/reports/eligible-ads`, `POST /api/reports/generate`, `GET /api/reports/latest?ad_id=` |

---

## License

Released under the [MIT License](LICENSE).

© 2026 Şevval Kolsuz
