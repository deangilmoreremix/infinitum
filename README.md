# ∞ INFINITUM — AI Creative Director

> Generate a complete brand campaign in seconds. Strategy · Headlines · Visual · Social · Video · Audio — all at once.

## 🚀 Try it now — no setup required

**Live Demo:** https://infinitum-55416250757.europe-west1.run.app/

> ✅ The app is already deployed and running on Google Cloud Run.
> Just open the link, type a brand brief or click a sample prompt, and hit **Generate ∞**.
> No API key needed. No installation. No account.

> ⚠️ **If the live demo is unavailable** — please refer to the Demo Video which shows the full app running live in real time.

---

## What is INFINITUM?

INFINITUM is an autonomous AI Creative Storyteller Agent that breaks the text box paradigm. You give it one brand brief — and it builds a complete brand narrative in real time. Strategy, visuals, video, and audio — all at once, all streamed live, all context-aware.

Built with **Gemini 2.0 Flash**, **Gemini Interleaved Output**, **Veo 2**, **Google TTS**, **Google ADK**, and **Google Cloud Run**.

---

## Key Features

- **Google ADK Agent** — infinitum_creative_director orchestrates the full pipeline
- **Real-time SSE streaming** — content appears section by section as it generates
- **Context-aware prompts** — every image and video reflects the specific brand brief
- **Brief Builder chatbot** — AI assistant guides users through 5 questions
- **Tone of Voice** — 4 modes: Luxury, Bold, Minimal, Direct
- **Campaign Score Card** — 3 animated gauges: Creativity, Brand Coherence, Market Impact
- **ZIP export** — one click downloads PDF (with images) + MP4 + MP3 + JSON
- **5 sample briefs** — VERDANT, AURUM, NOVA, ASTRA, LUMIS
- **Mobile responsive** — works on all screen sizes

---

## Tech Stack

| Layer | Technology |
|---|---|
| Text Generation | Gemini 2.0 Flash (gemini-2.0-flash-001) |
| Image Generation | Gemini Interleaved Output (gemini-2.0-flash-preview-image-generation) |
| Video Generation | Veo 2 (veo-2.0-generate-001) |
| Audio Generation | Google Cloud Text-to-Speech (en-US-Journey-F) |
| Agent Orchestration | Google ADK (google-adk 1.26.0) |
| Backend | Python · FastAPI · SSE Streaming |
| Hosting | Google Cloud Run (europe-west1) |
| Storage | Google Cloud Storage |
| Container | Docker |

---

## Project Structure

infinitum/
├── main.py              # FastAPI server + SSE streaming + /download endpoint
├── infinitum_agent.py   # ADK agent — text, image, video, audio generation
├── storage_manager.py   # GCS upload/download helpers
├── config.py            # Environment variables (no secrets hardcoded)
├── index.html           # Full frontend UI — vanilla JS + Tailwind
└── Dockerfile           # Container definition

---

## ⚡ Quickest Way to Run (Judges — Start Here)

1. Open: https://infinitum-55416250757.europe-west1.run.app/
2. Click any sample brief — VERDANT, AURUM, NOVA, ASTRA, or LUMIS
3. Optionally select a Tone of Voice — Luxury · Bold · Minimal · Direct
4. Click Generate
5. Watch the full campaign stream in real time
6. Click Download to get the ZIP

Total time to see INFINITUM in action: under 2 minutes.

---

## Deploy Your Own Instance

### Step 1 — Clone the repository
git clone https://github.com/rayhana2024/infinitum.git
cd infinitum

### Step 2 — Enable required APIs
gcloud services enable aiplatform.googleapis.com run.googleapis.com storage.googleapis.com texttospeech.googleapis.com cloudbuild.googleapis.com --project YOUR_PROJECT_ID

### Step 3 — Create a GCS bucket
gsutil mb -l us-central1 gs://YOUR_BUCKET_NAME

### Step 4 — Grant permissions
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:YOUR_PROJECT_NUMBER-compute@developer.gserviceaccount.com" --role="roles/aiplatform.user"
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:YOUR_PROJECT_NUMBER-compute@developer.gserviceaccount.com" --role="roles/storage.admin"
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID --member="serviceAccount:YOUR_PROJECT_NUMBER-compute@developer.gserviceaccount.com" --role="roles/cloudspeech.client"

### Step 5 — Update config.py
GCP_PROJECT_ID = "your-project-id"
GCP_LOCATION   = "us-central1"
GCS_BUCKET_NAME = "your-bucket-name"

### Step 6 — Deploy to Cloud Run
gcloud run deploy infinitum --source . --region europe-west1 --project YOUR_PROJECT_ID --set-env-vars GCP_LOCATION=us-central1,GCP_PROJECT_ID=YOUR_PROJECT_ID,GCS_BUCKET_NAME=YOUR_BUCKET_NAME

---

## How It Works

User types brief or uses Brief Builder chatbot
        |
        |- Tone of Voice selected (optional)
        |
        v
Google ADK Agent — infinitum_creative_director
        |
        |- analyze_brief() -> Extract brand keywords + context
        |- get_section_strategy() -> Creative approach per section
        |
        |- gemini-2.0-flash-001 -> Full campaign text (~9s)
        |- gemini-2.0-flash-preview -> 6 context-aware images (~5s each)
        |- veo-2.0-generate-001 -> 5s cinematic brand video (~40s)
        |- Google Cloud TTS -> Professional voiceover MP3 (~2s)
                |
                v
        SSE stream -> Browser renders each part live
                |
                v
        Campaign Score Card — Creativity · Coherence · Impact
                |
                v
        ZIP export -> PDF + MP4 + MP3 + JSON

---

## Monitor Live Logs

sudo apt-get install google-cloud-cli-log-streaming -y
gcloud beta run services logs tail infinitum --region europe-west1

---

## Known Limitations

- Veo 2 requires allowlist access from Google
- Veo 2 only available in us-central1
- Video generation takes 30-60 seconds
- Generated asset URLs are public

---

## License

Copyright (c) 2026 Rayhana Khammouri. All rights reserved.
This code is made public solely for evaluation purposes as part of the Google Cloud AI Challenge — March 2026.
For licensing inquiries: ra.khammouri@gmail.com

---

Built for the Google Cloud AI Challenge — March 2026
#GeminiLiveAgentChallenge
