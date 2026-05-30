/// <reference types="https://deno.land/x/supabase@2.0.0/mod.ts" />

interface DownloadRequest {
  campaign_id: string;
  brief: string;
  tone?: string;
  sections: Record<string, string>;
  video_url?: string;
  audio_url?: string;
  images: string[];
}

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
    const body: DownloadRequest = await req.json();
    const encoder = new TextEncoder();

    // Create text-based campaign export (simplified - production would use JSZip)
    let content = `∞ INFINITUM - AI Creative Director\nCampaign ID: ${body.campaign_id}\n\n`;
    for (const [section, text] of Object.entries(body.sections)) {
      content += `\n=== ${section} ===\n${text}\n`;
    }
    if (body.video_url) content += `\n\nVideo: ${body.video_url}`;
    if (body.audio_url) content += `\n\nAudio: ${body.audio_url}`;

    return new Response(
      JSON.stringify({
        campaign_id: body.campaign_id,
        brief: body.brief,
        tone: body.tone,
        sections: body.sections,
        video_url: body.video_url,
        audio_url: body.audio_url,
        export_text: content,
      }, null, 2),
      {
        headers: {
          "Content-Type": "application/json",
          "Content-Disposition": `attachment; filename=infinitum-campaign-${body.campaign_id}.json`,
          ...corsHeaders,
        },
      }
    );

  } catch (error) {
    return new Response(
      JSON.stringify({ error: error.message }),
      { status: 500, headers: { "Content-Type": "application/json", ...corsHeaders } }
    );
  }
});