import os

GCP_PROJECT_ID = os.environ.get("GCP_PROJECT_ID", "YOUR_PROJECT_ID")
GCP_LOCATION   = os.environ.get("GCP_LOCATION",   "us-central1")
VERTEX_MODEL_ID = "gemini-2.0-flash-preview-image-generation"
GENERATION_CONFIG = {
    "temperature": 0.9,
    "top_p": 0.95,
    "top_k": 40,
    "max_output_tokens": 8192,
    "candidate_count": 1,
}
GCS_BUCKET_NAME       = os.environ.get("GCS_BUCKET_NAME", "infinitum-assets")
GCS_OUTPUT_PREFIX     = "campaigns"
GCS_SIGNED_URL_EXPIRY = 3600
API_HOST    = "0.0.0.0"
API_PORT    = int(os.environ.get("PORT", 8080))
API_TITLE   = "INFINITUM — AI Marketing Asset Generator"
API_VERSION = "1.0.0"
AGENT_SYSTEM_PROMPT = """
You are INFINITUM — a world-class AI Creative Director and Marketing Strategist.
Your mission: produce complete, cohesive brand campaigns in a single, fluid, multimodal stream.
For every campaign brief you receive, generate an INTERLEAVED response with these sections:
  1. [STRATEGY]  — Brand positioning, target audience, campaign narrative
  2. [HEADLINE]  — Primary headline + 3 copy variants
  3. [VISUAL]    — Detailed image generation prompt (scene, style, palette, mood)
  4. [SOCIAL]    — Platform-specific posts (Instagram, LinkedIn, X/Twitter)
  5. [VIDEO]     — 30-second video script with shot-by-shot direction
  6. [AUDIO]     — Voice-over script + sonic branding direction
Delimit every section with its exact tag. Be bold. Be iconic. Be INFINITUM.
"""
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
