/// <reference types="https://deno.land/x/supabase@2.0.0/mod.ts" />

const OPENAI_API_KEY = Deno.env.get("OPENAI_API_KEY")!;

const QUALITY = "photorealistic, shot on Hasselblad, 8K, sharp focus, cinematic lighting, no AI artifacts";

const SECTION_STYLES: Record<string, string> = {
  STRATEGY: `Hero brand campaign advertisement. Show the product or brand world — environment, lifestyle, mood. ${QUALITY}.`,
  HEADLINE: "Iconic advertising visual. Focus on brand identity — product, environment, or lifestyle shot. Award-winning composition. " + QUALITY + ".",
  VISUAL: "Editorial brand photograph. Cinematic color grade specific to this brand. Show what makes it unique — materials, environment, people using the product. " + QUALITY + ".",
  SOCIAL: "Instagram post lifestyle photography showing real use case. Vibrant, scroll-stopping, authentic moment. " + QUALITY + ".",
  VIDEO: "Cinematic film still for brand commercial. Dramatic scene showing brand world. Golden hour, shallow depth of field, 35mm film grain. " + QUALITY + ".",
  AUDIO: "Abstract sonic visualization. Sound and music as visual art. Flowing light, minimal, elegant, premium. No faces. " + QUALITY + ".",
};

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
    const { section, brief } = await req.json();

    const prompt = `Professional advertising photograph for brand: ${SECTION_STYLES[section] || SECTION_STYLES.STRATEGY}`;

    const response = await fetch("https://api.openai.com/v1/responses", {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${OPENAI_API_KEY}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        model: "gpt-4o",
        input: prompt,
        tools: [{ type: "image_generation" }],
      }),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error?.message || "OpenAI image generation failed");
    }

    const imageOutput = data.output?.find((o: any) => o.type === "image_generation_call");
    const imageUrl = imageOutput?.results?.[0]?.url;

    if (!imageUrl) {
      throw new Error("No image generated");
    }

    const imageResponse = await fetch(imageUrl);
    const imageBuffer = await imageResponse.arrayBuffer();
    const base64 = btoa(String.fromCharCode(...new Uint8Array(imageBuffer)));

    return new Response(
      JSON.stringify({ 
        image_url: imageUrl,
        image_b64: base64,
        mime_type: "image/jpeg" 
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