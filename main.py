import logging, warnings, json, asyncio, zipfile, io, requests
warnings.filterwarnings('ignore')
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import AsyncGenerator
import config
from infinitum_agent import InfinitumAgent
from storage_manager import StorageManager

logging.basicConfig(level=config.LOG_LEVEL, format='%(levelname)s | %(message)s')
log = logging.getLogger('infinitum.api')
app = FastAPI(title=config.API_TITLE, version=config.API_VERSION)
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])
agent = InfinitumAgent()
storage = StorageManager()

class BriefRequest(BaseModel):
    brief: str
    tone: str = ""

class DownloadRequest(BaseModel):
    brief: str
    tone: str = ""
    sections: dict
    video_url: str = ""
    audio_url: str = ""
    campaign_id: str = ""
    images: list = []

@app.get('/', response_class=HTMLResponse)
async def serve_ui():
    with open('index.html') as f:
        return f.read()

@app.get('/health')
async def health():
    return {'status': 'ok', 'agent': 'INFINITUM', 'model': config.VERTEX_MODEL_ID}

@app.post('/download')
async def download_campaign(req: DownloadRequest):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Image as RLImage
        import base64
        from reportlab.lib.enums import TA_CENTER, TA_LEFT

        pdf_buffer = io.BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=A4,
            rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('Title', parent=styles['Title'],
            fontSize=28, textColor=colors.HexColor('#34d399'), spaceAfter=6, alignment=TA_CENTER)
        subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'],
            fontSize=11, textColor=colors.HexColor('#888888'), spaceAfter=20, alignment=TA_CENTER)
        section_style = ParagraphStyle('Section', parent=styles['Heading1'],
            fontSize=14, textColor=colors.HexColor('#34d399'), spaceBefore=16, spaceAfter=8)
        body_style = ParagraphStyle('Body', parent=styles['Normal'],
            fontSize=10, textColor=colors.HexColor('#333333'), spaceAfter=8, leading=16)
        footer_style = ParagraphStyle('Footer', parent=styles['Normal'],
            fontSize=8, textColor=colors.HexColor('#aaaaaa'), alignment=TA_CENTER)

        story = []
        story.append(Paragraph("∞ INFINITUM", title_style))
        story.append(Paragraph("AI Creative Director — Brand Campaign", subtitle_style))
        story.append(Paragraph(f"Campaign ID: {req.campaign_id}", subtitle_style))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#34d399')))
        story.append(Spacer(1, 0.5*cm))

        section_icons = {
            'STRATEGY': '⚡ STRATEGY',
            'HEADLINE': '✦ HEADLINE',
            'VISUAL': '◈ VISUAL',
            'SOCIAL': '◎ SOCIAL',
            'VIDEO': '▶ VIDEO',
            'AUDIO': '♫ AUDIO'
        }

        for section_name, text in req.sections.items():
            if not text.strip():
                continue
            label = section_icons.get(section_name, section_name)
            story.append(Paragraph(label, section_style))
            clean = text.replace('<', '&lt;').replace('>', '&gt;')
            for line in clean.split('\n'):
                line = line.strip()
                if line:
                    story.append(Paragraph(line, body_style))
            story.append(Spacer(1, 0.3*cm))
            # Add image if available
            if hasattr(req, "images") and req.images:
                img_index = list(req.sections.keys()).index(section_name) if section_name in req.sections else -1
                if 0 <= img_index < len(req.images):
                    try:
                        img_data = req.images[img_index].split(",")[1]
                        img_bytes = base64.b64decode(img_data)
                        img_buf = io.BytesIO(img_bytes)
                        rl_img = RLImage(img_buf, width=14*cm, height=7*cm)
                        rl_img.hAlign = "CENTER"
                        story.append(rl_img)
                        story.append(Spacer(1, 0.2*cm))
                    except Exception as e:
                        logger.warning(f"Image embed failed: {e}")
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#eeeeee')))

        if req.video_url:
            story.append(Spacer(1, 0.5*cm))
            story.append(Paragraph("▶ VIDEO", section_style))
            story.append(Paragraph(f'Video URL: {req.video_url}', body_style))

        if req.audio_url:
            story.append(Spacer(1, 0.3*cm))
            story.append(Paragraph("♫ AUDIO", section_style))
            story.append(Paragraph(f'Audio URL: {req.audio_url}', body_style))

        story.append(Spacer(1, 1*cm))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#34d399')))
        story.append(Paragraph("© 2026 INFINITUM — Built with Gemini · Veo 2 · Google Cloud", footer_style))

        doc.build(story)
        pdf_bytes = pdf_buffer.getvalue()

        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f'infinitum-campaign-{req.campaign_id}.pdf', pdf_bytes)

            if req.video_url:
                try:
                    video_resp = requests.get(req.video_url, timeout=30)
                    if video_resp.status_code == 200:
                        zf.writestr('campaign-video.mp4', video_resp.content)
                except Exception as e:
                    log.warning(f'Could not fetch video: {e}')

            if req.audio_url:
                try:
                    audio_resp = requests.get(req.audio_url, timeout=15)
                    if audio_resp.status_code == 200:
                        zf.writestr('campaign-audio.mp3', audio_resp.content)
                except Exception as e:
                    log.warning(f'Could not fetch audio: {e}')

            zf.writestr(f'campaign-{req.campaign_id}.json',
                json.dumps({'campaign_id': req.campaign_id, 'sections': req.sections,
                    'video_url': req.video_url, 'audio_url': req.audio_url}, indent=2))

        zip_buffer.seek(0)
        return StreamingResponse(zip_buffer,
            media_type='application/zip',
            headers={'Content-Disposition': f'attachment; filename=infinitum-campaign-{req.campaign_id}.zip'})

    except Exception as e:
        log.error(f'Download failed: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@app.post('/stream')
async def stream(req: BriefRequest):
    if not req.brief.strip():
        raise HTTPException(status_code=400, detail='Brief cannot be empty.')

    async def event_generator() -> AsyncGenerator[str, None]:
        import uuid, time, queue, threading
        q = queue.Queue()
        campaign_id = str(uuid.uuid4())[:8]
        start_time = time.time()

        def run_generation():
            try:
                for part in agent.stream_generate(req.brief):
                    q.put(part)
            except Exception as e:
                q.put(e)
            finally:
                q.put(None)

        thread = threading.Thread(target=run_generation, daemon=True)
        thread.start()

        try:
            while True:
                try:
                    part = q.get(timeout=0.1)
                except queue.Empty:
                    yield ': keep-alive' + chr(10) + chr(10)
                    await asyncio.sleep(0.1)
                    continue

                if part is None:
                    break
                if isinstance(part, Exception):
                    yield 'data: ' + json.dumps({'section': 'ERROR', 'content': str(part), 'part_index': -1}) + chr(10) + chr(10)
                    break

                payload = json.dumps({
                    'section': part.section,
                    'content': part.content,
                    'part_index': part.part_index,
                    'type': part.type,
                    'image_b64': getattr(part, 'image_b64', None),
                    'mime_type': getattr(part, 'mime_type', None),
                    'media_url': getattr(part, 'media_url', None),
                })
                yield 'data: ' + payload + chr(10) + chr(10)
                await asyncio.sleep(0)

        except asyncio.CancelledError:
            pass

        elapsed = round(time.time() - start_time)
        yield 'data: ' + json.dumps({'section': 'DONE', 'content': '', 'part_index': -1, 'campaign_id': campaign_id, 'elapsed': elapsed}) + chr(10) + chr(10)

    return StreamingResponse(event_generator(), media_type='text/event-stream')

@app.post('/generate')
async def generate(req: BriefRequest):
    if not req.brief.strip():
        raise HTTPException(status_code=400, detail='Brief cannot be empty.')
    try:
        result = agent.generate(req.brief)
        manifest = storage.upload_campaign(result)
        return {'campaign_id': result.campaign_id, 'sections': result.as_dict(),
                'manifest_uri': manifest['manifest_uri'], 'model': config.VERTEX_MODEL_ID}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/campaigns')
async def list_campaigns():
    return storage.list_campaigns()

@app.get('/campaigns/{campaign_id}')
async def get_campaign(campaign_id: str):
    manifest = storage.get_campaign_manifest(campaign_id)
    if not manifest:
        raise HTTPException(status_code=404, detail='Campaign not found.')
    return manifest
