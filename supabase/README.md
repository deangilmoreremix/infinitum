# ∞ INFINITUM — Supabase Edition

AI Creative Director remade using Supabase, OpenAI Responses API, and MuAPI.

## Stack Migration Summary

| Original | New |
|----------|-----|
| FastAPI on Cloud Run | Supabase Edge Functions (serverless) |
| Google Cloud Storage | Supabase Storage |
| Gemini 2.0 Flash | OpenAI GPT-4o via Responses API |
| Gemini Interleaved | OpenAI GPT-Image via Responses API |
| Veo 2 | Wan 2.1 via MuAPI |
| Google TTS | MuAPI MUBI-TTS |
| Google ADK | Internal orchestration |

## Project Structure

```
supabase/
├── config.toml              # Edge Functions configuration
├── import_map.json          # Deno package imports
├── migrations/
│   └── 20260530_create_campaigns_table.sql
├── functions/
│   ├── generate-text/       # Text generation
│   ├── generate-image/      # Image generation
│   ├── generate-video/      # Video via MuAPI
│   ├── generate-audio/      # Audio via MuAPI
│   ├── stream-campaign/     # SSE orchestration
│   ├── download-campaign/   # Export endpoint
│   └── health/              # Health check
├── deploy.sh                # Deployment script
└── README.md                # Full documentation
```

## Setup & Deployment

### 1. Create Supabase Project
```bash
supabase projects create infinitum-campaigns
```

### 2. Set Environment Variables
In Supabase Dashboard → Project Settings → Environment Variables:
- `OPENAI_API_KEY` - From platform.openai.com
- `MUAPI_API_KEY` - From muapi.ai
- `SUPABASE_URL` - Auto-injected
- `SUPABASE_ANON_KEY` - Public anon key

### 3. Create Storage Buckets
```sql
insert into storage.buckets (id, name, public) 
values 
  ('campaign-images', 'campaign-images', true),
  ('campaign-videos', 'campaign-videos', true),
  ('campaign-audio', 'campaign-audio', true);
```

### 4. Deploy
```bash
supabase link --project-ref YOUR_PROJECT_REF
supabase db push supabase/migrations/20260530_create_campaigns_table.sql
./supabase/deploy.sh
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/functions/v1/stream-campaign` | POST | SSE stream for campaign generation |
| `/functions/v1/generate-text` | POST | Text generation via OpenAI |
| `/functions/v1/generate-image` | POST | Image generation via OpenAI |
| `/functions/v1/generate-video` | POST | Video generation via MuAPI |
| `/functions/v1/generate-audio` | POST | Audio generation via MuAPI |
| `/functions/v1/download-campaign` | POST | Campaign export |
| `/functions/v1/health` | GET | Health check |

## MuAPI Models

### Video Options
- `wan2.1`, `wan2.2` - Fast, high-quality
- `kling-master` - Cinematic
- `veo3-fast` - Google Veo via MuAPI
- `runway` - Gen-3

### Audio Options
- `mubi-tts` - Text-to-speech
- `audiogen` - Audio generation
- `musicgen` - Music generation

### Image Options
- `flux-schnell` - Fast iteration
- `flux-dev` - High quality
- `seedream-v3` - Photorealistic
- `gptimage` - OpenAI native