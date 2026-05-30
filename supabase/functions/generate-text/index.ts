/// <reference types="https://deno.land/x/supabase@2.0.0/mod.ts" />

const OPENAI_API_KEY = Deno.env.get("OPENAI_API_KEY")!;
const OPENAI_MODEL = "gpt-4o";

const TEXT_SYSTEM_PROMPT = `You are INFINITUM, a world-class AI Creative Director. For every brand brief produce a complete campaign with these exact tags: [STRATEGY] [HEADLINE] [VISUAL] [SOCIAL] [VIDEO] [AUDIO]. Be bold and iconic.`;

const SECTION_ORDER = ["STRATEGY", "HEADLINE", "VISUAL", "SOCIAL", "VIDEO", "AUDIO"];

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
    const { brief, tone } = await req.json();
    
    if (!brief || !brief.trim()) {
      return new Response(
        JSON.stringify({ error: "Brief cannot be empty" }),
        { status: 400, headers: { "Content-Type": "application/json", ...corsHeaders } }
      );
    }

    const toneContext = tone ? `\n\nTone of Voice: ${tone}` : "";
    
    const response = await fetch("https://api.openai.com/v1/responses", {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${OPENAI_API_KEY}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        model: OPENAI_MODEL,
        instructions: TEXT_SYSTEM_PROMPT,
        input: `Create a complete marketing campaign for this brand:\n\n${brief}${toneContext}`,
        max_output_tokens: 8192,
        temperature: 0.9,
        top_p: 0.95,
      }),
    });

    const data = await response.json();
    
    if (!response.ok) {
      throw new Error(data.error?.message || "OpenAI API error");
    }

    const fullText = data.output_text || "";
    
    // Parse sections from the response
    const sections: Record<string, string> = {};
    const pattern = new RegExp(
      `\\[(${SECTION_ORDER.join("|")})\\](.*?)(?=\\[(${SECTION_ORDER.join("|")})\\]|$)`,
      "gs"
    );
    
    let match;
    while ((match = pattern.exec(fullText)) !== null) {
      sections[match[1]] = match[2].trim();
    }

    return new Response(
      JSON.stringify({ 
        full_text: fullText,
        sections,
        section_order: SECTION_ORDER 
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