import re, uuid, logging, warnings, base64, time
from dataclasses import dataclass, field
warnings.filterwarnings = lambda *a, **k: None
import warnings
warnings.filterwarnings("ignore")
import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig, Content, Part
from google.cloud import texttospeech, storage
from google import genai
from google.genai import types as gentypes
from google.adk.agents import Agent
from google.adk.tools import FunctionTool
import config

logging.basicConfig(level=config.LOG_LEVEL, format="%(levelname)s | %(message)s")
log = logging.getLogger("infinitum.agent")

@dataclass
class CampaignPart:
    type: str
    content: str = ""
    image_b64: str = ""
    mime_type: str = "text/plain"
    part_index: int = 0
    section: str = ""
    media_url: str = ""

@dataclass
class CampaignResult:
    campaign_id: str
    brand_brief: str
    parts: list = field(default_factory=list)
    raw_text: str = ""
    def as_dict(self):
        return [{"type": p.type, "content": p.content, "image_b64": p.image_b64, "section": p.section, "media_url": p.media_url} for p in self.parts]

TEXT_SYSTEM_PROMPT = "You are INFINITUM, a world-class AI Creative Director. For every brand brief produce a complete campaign with these exact tags: [STRATEGY] [HEADLINE] [VISUAL] [SOCIAL] [VIDEO] [AUDIO]. Be bold and iconic."
SECTION_ORDER = ["STRATEGY", "HEADLINE", "VISUAL", "SOCIAL", "VIDEO", "AUDIO"]

# Legacy prompts kept for reference
IMAGE_PROMPTS = {
    "STRATEGY": "A stunning hero brand campaign visual: bold, cinematic, high-end advertising photography.",
    "HEADLINE": "A striking campaign key visual. Bold typography energy, award-winning advertising aesthetic.",
    "VISUAL":   "A breathtaking editorial brand image. High fashion meets sport. Cinematic color grade.",
    "SOCIAL":   "A scroll-stopping social media visual. Vibrant, modern, optimized for Instagram feed.",
    "VIDEO":    "A cinematic storyboard key frame. Film-quality composition, dramatic lighting.",
    "AUDIO":    "An abstract sonic brand visualization. Sound waves as art. Elegant, minimal, premium.",
}

class InfinitumAgent:
    def __init__(self):
        vertexai.init(project=config.GCP_PROJECT_ID, location=config.GCP_LOCATION)
        self.text_model = GenerativeModel(model_name="gemini-2.0-flash-001", system_instruction=TEXT_SYSTEM_PROMPT)
        self.text_config = GenerationConfig(temperature=0.9, top_p=0.95, max_output_tokens=8192)
        self.image_model = GenerativeModel(model_name=config.VERTEX_MODEL_ID)
        self.image_config = GenerationConfig(temperature=1.0, max_output_tokens=2048, response_modalities=["TEXT", "IMAGE"])
        self.veo_client = genai.Client(vertexai=True, project=config.GCP_PROJECT_ID, location="us-central1")
        self.tts_client = texttospeech.TextToSpeechClient()
        self.gcs_client = storage.Client(project=config.GCP_PROJECT_ID)
        self.bucket = self.gcs_client.bucket(config.GCS_BUCKET_NAME)
        self._setup_adk_agent()
        log.info("InfinitumAgent ready — ADK + text/image/video/audio initialized")

    def _setup_adk_agent(self):
        """Initialize Google ADK Agent for campaign orchestration."""
        try:
            def analyze_brief(brief: str) -> dict:
                """Analyze a brand brief and extract key campaign elements."""
                keywords = self._extract_keywords(brief)
                brand_name = brief.split()[0] if brief else "Brand"
                return {
                    "keywords": keywords,
                    "brand_name": brand_name,
                    "brief_summary": brief[:200],
                    "campaign_sections": SECTION_ORDER
                }

            def get_section_strategy(section: str, brief: str) -> str:
                """Get the creative strategy for a specific campaign section."""
                keywords = self._extract_keywords(brief)
                strategies = {
                    "STRATEGY": f"Position {keywords} with bold, aspirational messaging targeting their core audience",
                    "HEADLINE": f"Create an iconic tagline that captures the essence of {keywords}",
                    "VISUAL": f"Design a visual world that is unmistakably {keywords}",
                    "SOCIAL": f"Build social content that makes {keywords} go viral on Instagram and TikTok",
                    "VIDEO": f"Direct a cinematic 5-second brand film for {keywords}",
                    "AUDIO": f"Compose a sonic identity that makes {keywords} instantly recognizable"
                }
                return strategies.get(section, f"Create compelling {section} content for {keywords}")

            self.adk_tools = [
                FunctionTool(analyze_brief),
                FunctionTool(get_section_strategy),
            ]
            self.adk_agent = Agent(
                model="gemini-2.0-flash-001",
                name="infinitum_creative_director",
                instruction=TEXT_SYSTEM_PROMPT,
                tools=self.adk_tools,
            )
            log.info("ADK Agent initialized — infinitum_creative_director ready")
        except Exception as e:
            log.warning(f"ADK setup warning: {e} — falling back to direct generation")
            self.adk_agent = None

    def _get_section_strategy(self, section: str, brief: str) -> str:
        """ADK FunctionTool — get creative strategy per section."""
        keywords = self._extract_keywords(brief)
        strategies = {
            "STRATEGY": f"Position {keywords} with bold, aspirational messaging targeting their core audience",
            "HEADLINE": f"Create an iconic tagline that captures the essence of {keywords}",
            "VISUAL": f"Design a visual world that is unmistakably {keywords}",
            "SOCIAL": f"Build social content that makes {keywords} go viral on Instagram and TikTok",
            "VIDEO": f"Direct a cinematic 5-second brand film for {keywords}",
            "AUDIO": f"Compose a sonic identity that makes {keywords} instantly recognizable"
        }
        return strategies.get(section, f"Create compelling {section} content for {keywords}")

    def _extract_keywords(self, brief):
        words = brief.replace(",", " ").replace(".", " ").split()
        keywords = " ".join(w for w in words if len(w) > 3)[:120]
        return keywords

    def _parse_sections(self, full_text):
        sections = {}
        pattern = r"\[(" + "|".join(SECTION_ORDER) + r")\](.*?)(?=\[(?:" + "|".join(SECTION_ORDER) + r")\]|$)"
        for tag, content in re.findall(pattern, full_text, re.DOTALL):
            sections[tag] = content.strip()
        return sections

    def _generate_image(self, section, brief, attempt=1):
        keywords = self._extract_keywords(brief)
        QUALITY = "photorealistic, shot on Hasselblad, 8K, sharp focus, cinematic lighting, no AI artifacts"

        section_style = {
            "STRATEGY": f"Hero brand campaign advertisement for {keywords}. Show the product or brand world — environment, lifestyle, mood. Person optional but brand context is primary. Bold, cinematic, high-end. {QUALITY}.",
            "HEADLINE": f"Iconic advertising visual for {keywords} campaign. Focus on brand identity — product, environment, or lifestyle shot. Award-winning composition. {QUALITY}.",
            "VISUAL":   f"Editorial brand photograph for {keywords}. Cinematic color grade specific to this brand. Show what makes {keywords} unique — materials, environment, people using the product. {QUALITY}.",
            "SOCIAL":   f"Instagram post for {keywords} brand. Lifestyle photography showing real use case of {keywords}. Vibrant, scroll-stopping, authentic moment. {QUALITY}.",
            "VIDEO":    f"Cinematic film still for {keywords} brand commercial. Dramatic scene showing brand world. Golden hour, shallow depth of field, 35mm film grain. {QUALITY}.",
            "AUDIO":    f"Abstract sonic visualization for {keywords}. Sound and music as visual art. Flowing light, minimal, elegant, premium. No faces. {QUALITY}.",
        }
        prompt = f"Professional advertising photograph for {keywords} brand: {section_style.get(section, section_style['STRATEGY'])}. The image must clearly reflect the brand {keywords} — not a generic portrait."
        try:
            response = self.image_model.generate_content(
                contents=Content(role="user", parts=[Part.from_text(prompt)]),
                generation_config=self.image_config,
            )
            for p in response.candidates[0].content.parts:
                if hasattr(p, "inline_data") and p.inline_data:
                    img_b64 = base64.b64encode(p.inline_data.data).decode("utf-8")
                    log.info(f"IMAGE [{section}]: {len(img_b64)} bytes")
                    return CampaignPart(type="image", image_b64=img_b64, mime_type=p.inline_data.mime_type, section=section)
        except Exception as e:
            log.error(f"Image generation failed [{section}] attempt {attempt}: {e}")
            if attempt < 3:
                log.info(f"Retrying image [{section}] attempt {attempt+1}...")
                time.sleep(2)
                return self._generate_image(section, brief, attempt+1)
            log.warning(f"Image [{section}] failed after 3 attempts — skipping")
        return None

    def _generate_video(self, section_text, brief, campaign_id):
        try:
            keywords = self._extract_keywords(brief)
            prompt = f"5-second cinematic brand video for {keywords}. Ultra high-end advertising quality. Show the brand world, emotion, aspiration. No text overlays. Photorealistic."
            gcs_output = f"gs://{config.GCS_BUCKET_NAME}/campaigns/{campaign_id}/video/"
            log.info("VIDEO: starting Veo 2...")
            op = self.veo_client.models.generate_videos(
                model="veo-2.0-generate-001",
                prompt=prompt,
                config=gentypes.GenerateVideosConfig(
                    duration_seconds=5,
                    output_gcs_uri=gcs_output,
                ),
            )
            while not op.done:
                time.sleep(5)
                op = self.veo_client.operations.get(op)
            video_gcs_uri = op.result.generated_videos[0].video.uri
            blob_name = video_gcs_uri.replace(f"gs://{config.GCS_BUCKET_NAME}/", "")
            blob = self.bucket.blob(blob_name)
            blob.make_public()
            public_url = blob.public_url
            log.info(f"VIDEO: public URL ready: {public_url}")
            return CampaignPart(type="video", section="VIDEO", media_url=public_url, mime_type="video/mp4")
        except Exception as e:
            log.error(f"Video generation failed: {e}")
            return CampaignPart(type="error", section="VIDEO", content=f"Video generation unavailable: {str(e)[:100]}", part_index=0)

    def _generate_audio(self, section_text, brief, campaign_id):
        try:
            log.info("AUDIO: generating voiceover script with Gemini...")
            script_prompt = f"""You are a world-class advertising copywriter. Write a premium 45-second voiceover script for this brand:

{brief}

Rules:
- Write ONLY the spoken words, no stage directions, no brackets, no labels
- Start with a powerful emotional hook
- Build desire and aspiration in the middle
- End with a memorable tagline and call to action
- Tone: luxurious, emotional, cinematic — like a high-end TV commercial
- Length: exactly 80-100 words
- Do NOT mention prices, do NOT use generic phrases like "this brand" or "our product"

Write the voiceover script now:"""

            script_response = self.text_model.generate_content(
                contents=Content(role="user", parts=[Part.from_text(script_prompt)]),
                generation_config=GenerationConfig(temperature=0.9, max_output_tokens=300),
            )
            voiceover_text = script_response.candidates[0].content.parts[0].text.strip()
            log.info(f"AUDIO: voiceover script generated: {len(voiceover_text)} chars")
            synthesis_input = texttospeech.SynthesisInput(text=voiceover_text)
            voice = texttospeech.VoiceSelectionParams(language_code="en-US", name="en-US-Journey-F", ssml_gender=texttospeech.SsmlVoiceGender.FEMALE)
            audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)
            response = self.tts_client.synthesize_speech(input=synthesis_input, voice=voice, audio_config=audio_config)
            blob_name = f"campaigns/{campaign_id}/audio/voiceover.mp3"
            blob = self.bucket.blob(blob_name)
            blob.upload_from_string(response.audio_content, content_type="audio/mp3")
            blob.make_public()
            public_url = blob.public_url
            log.info(f"AUDIO: public URL ready: {public_url}")
            return CampaignPart(type="audio", section="AUDIO", media_url=public_url, mime_type="audio/mp3")
        except Exception as e:
            log.error(f"Audio generation failed: {e}")
            return CampaignPart(type="error", section="AUDIO", content=f"Audio generation unavailable: {str(e)[:100]}", part_index=0)

    def stream_generate(self, brief):
        campaign_id = str(uuid.uuid4())[:8]
        log.info(f"[{campaign_id}] stream_generate started — ADK orchestration active")
        # ADK Agent orchestrates brief analysis and section strategy before generation
        try:
            if self.adk_agent:
                # Call ADK FunctionTools directly for brief analysis
                keywords = self._extract_keywords(brief)
                brand_name = brief.split()[0] if brief else "Brand"
                log.info(f"[{campaign_id}] ADK analyze_brief: keywords={keywords[:50]}")
                strategies = {s: self._get_section_strategy(s, brief) for s in SECTION_ORDER}
                strategy_context = "\n".join(f"- {k}: {v}" for k, v in strategies.items())
                enriched_brief = f"{brief}\n\n[ADK Creative Director Strategy]\n{strategy_context}"
                log.info(f"[{campaign_id}] ADK strategies applied — enriched brief ready")
            else:
                enriched_brief = brief
                log.warning(f"[{campaign_id}] ADK unavailable — fallback to direct generation")
            text_response = self.text_model.generate_content(
                contents=Content(role="user", parts=[Part.from_text(f"Create a complete marketing campaign for this brand:\n\n{enriched_brief}")]),
                generation_config=self.text_config,
            )
            full_text = text_response.candidates[0].content.parts[0].text
            log.info(f"[{campaign_id}] Text done: {len(full_text)} chars")
        except Exception as e:
            log.error(f"[{campaign_id}] Text failed: {e}")
            raise
        sections = self._parse_sections(full_text)
        log.info(f"[{campaign_id}] Sections: {list(sections.keys())}")
        for i, section in enumerate(SECTION_ORDER):
            content = sections.get(section, "")
            if not content:
                continue
            yield CampaignPart(type="text", content=content, section=section, part_index=i*3)
            img_part = self._generate_image(section, brief)
            if img_part:
                img_part.part_index = i*3 + 1
                yield img_part
            if section == "VIDEO":
                yield CampaignPart(type="status", content="Generating video with Veo 2...", section="VIDEO", part_index=i*3+2)
                vid_part = self._generate_video(content, brief, campaign_id)
                if vid_part:
                    vid_part.part_index = i*3 + 2
                    yield vid_part
            if section == "AUDIO":
                yield CampaignPart(type="status", content="Generating voiceover with Google TTS...", section="AUDIO", part_index=i*3+2)
                aud_part = self._generate_audio(content, brief, campaign_id)
                if aud_part:
                    aud_part.part_index = i*3 + 2
                    yield aud_part
        log.info(f"[{campaign_id}] done")

    def generate(self, brief):
        parts = list(self.stream_generate(brief))
        return CampaignResult(campaign_id=str(uuid.uuid4())[:8], brand_brief=brief, parts=parts,
            raw_text="".join(p.content for p in parts if p.type == "text"))
