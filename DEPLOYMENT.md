# Free Deployment Guide

## Recommended Free Platform

Use Streamlit Community Cloud for the free demo deployment because this project
is already a Streamlit app.

## App Entrypoint

Use this file as the Streamlit app path:

```text
streamlit_app.py
```

## Steps

1. Push this project to GitHub.
2. Open Streamlit Community Cloud.
3. Create a new app from your GitHub repository.
4. Set the main file path to `streamlit_app.py`.
5. Open Advanced settings and paste the secrets from `.streamlit/secrets.example.toml`.
6. Deploy the app.

## Important Cloud Notes

The local app records microphone audio with `sounddevice`. On cloud hosting,
that records from the server machine, not the visitor browser. For a public
cloud demo, typed input, RAG, Firebase login, LLM responses, and most UI parts
will work. For real browser microphone support, the next upgrade should be a
browser audio recorder or audio upload component.

YAMNet is downloaded from TensorFlow Hub. If the cloud server cannot reach
TensorFlow Hub, the app now falls back to rule-based audio detection instead of
crashing.

Vector RAG packages are optional. Install `requirements-vector.txt` only on a
server with enough RAM and normal PyPI access.

Groq model note: `llama-3.1-8b-instant` is deprecated for free/developer usage,
so the app now defaults to `openai/gpt-oss-20b`. If you set a custom model in
secrets or environment variables, make sure it is still supported in Groq.

## GCP Cloud Run Deployment

Use Cloud Run when you want a production-style GCP deployment. This project is
containerized with `Dockerfile`, and Cloud Build can deploy it using
`cloudbuild.yaml`.

### Files Added For GCP

```text
Dockerfile
.dockerignore
cloudbuild.yaml
gcp-env.example.yaml
```

### One-Time GCP Setup

Install and login to Google Cloud CLI, then run:

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
gcloud artifacts repositories create alm-deploy --repository-format=docker --location=us-central1
```

### Deploy From Local Source

Use this command for the simplest GCP deploy:

```bash
gcloud run deploy alm-audio-assistant --source . --region us-central1 --allow-unauthenticated --memory 4Gi --cpu 2 --timeout 900
```

After deployment, add the required environment variables in Cloud Run:

```bash
gcloud run services update alm-audio-assistant --region us-central1 --env-vars-file gcp-env.example.yaml
```

Before using that command, replace placeholder secrets inside
`gcp-env.example.yaml`.

### Deploy With Cloud Build

You can also use:

```bash
gcloud builds submit --config cloudbuild.yaml
```

### Free Tier Note

Cloud Run has a free tier, but this app uses heavy ML packages like TensorFlow,
Torch, Whisper, Librosa, and YAMNet. Keep the service scaled down when not in
use, watch billing, and use typed input for cloud demos unless you add browser
microphone recording.
