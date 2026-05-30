/// <reference types="https://deno.land/x/supabase@2.0.0/mod.ts" />

const MUAPI_API_KEY = Deno.env.get("MUAPI_API_KEY")!;
const OPENAI_API_KEY = Deno.env.get("OPENAI_API_KEY")!;

Deno.serve(async (req) => {
  const corsHeaders = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
  };

  if (req.method === "OPTIONS") {
    return new Response("ok", { headers: corsHeaders });
  }

  try {
    const { section_text, brief, campaign_id } = await req.json();

    const scriptPrompt = `You are a world-class advertising copywriter. Write a premium 45-second voiceover script for this brand:

${brief}

Rules:
- Write ONLY the spoken words, no stage directions, no brackets, no labels
- Start with a powerful emotional hook
- Build desire and aspiration in the middle
- End with a memorable tagline and call to action
- Tone: luxurious, emotional, cinematic
- Length: exactly 80-100 words
- Do NOT mention prices, do NOT use generic phrases

Write the voiceover script now:`;

    const scriptResponse = await fetch("https://api.openai.com/v1/responses", {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${OPENAI_API_KEY}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        model: "gpt-4o",
        input: scriptPrompt,
        max_output_tokens: 300,
        temperature: 0.9,
      }),
    });

    const scriptData = await scriptResponse.json();
    const voiceoverText = scriptData.output_text || "";

    const audioResponse = await fetch("https://api.muapi.ai/api/v1/mubi-tts", {
      method: "POST",
      headers: {
        "x-api-key": MUAPI_API_KEY,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        text: voiceoverText,
        voice: "female_elegant",
        speed: 1.0,
      }),
    });

    const audioData = await audioResponse.json();

    if (!audioResponse.ok) {
      throw new Error(audioData.error || "MuAPI audio generation failed");
    }

    let result = audioData;
    const maxPolls = 30;
    for (let i = 0; i < maxPolls && result.status !== "completed"; i++) {
      await new Promise(resolve => setTimeout(resolve, 1500));
      const pollResponse = await fetch(
        `https://api.muapi.ai/api/v1/predictions/${audioData.request_id}/result`,
        { headers: { "x-api-key": MUAPI_API_KEY } }
      );
      result = await pollResponse.json();
    }

    let audioUrl = "";
    if (result?.outputs?.[0]?.url) {
      audioUrl = result.outputs[0].url;
    }

    return new Response(
      JSON.stringify({ 
        audio_url: audioUrl,
        mime_type: "audio/mp3" 
      }),
      { headers: { "Content-Type": "application/json", ...corsHeaders } }
    );

  } catch (error) {
    return new Response(
      JSON.stringify({ error: error.message }),
      { status: 500, headers: { "Content-Type": "application/json", ...corsHeaders } }
    );
  }
});