/// <reference types="https://deno.land/x/supabase@2.0.0/mod.ts" />

const MUAPI_API_KEY = Deno.env.get("MUAPI_API_KEY")!;
const SUPABASE_URL = Deno.env.get("SUPABASE_URL")!;
const SUPABASE_ANON_KEY = Deno.env.get("SUPABASE_ANON_KEY")!;

interface MuAPIResponse {
  request_id?: string;
  status: string;
  error?: string;
  outputs?: { url: string }[];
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
    const { section_text, brief, campaign_id } = await req.json();

    const prompt = `5-second cinematic brand video. Ultra high-end advertising quality. Show the brand world, emotion, aspiration. No text overlays. Photorealistic. ${brief}`;

    const submitResponse = await fetch("https://api.muapi.ai/api/v1/wan2.1", {
      method: "POST",
      headers: {
        "x-api-key": MUAPI_API_KEY,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        prompt: prompt,
        duration: 5,
        aspect_ratio: "16:9",
      }),
    });

    const submitData: MuAPIResponse = await submitResponse.json();

    if (!submitResponse.ok) {
      throw new Error(submitData.error || "MuAPI video submission failed");
    }

    const requestId = submitData.request_id;
    let result = await pollResult(requestId);

    let videoUrl = "";
    if (result?.outputs?.[0]?.url) {
      const downloadResponse = await fetch(result.outputs[0].url);
      const videoBuffer = await downloadResponse.arrayBuffer();
      
      const uploadResponse = await fetch(
        `${SUPABASE_URL}/storage/v1/object/campaign-videos/${campaign_id}/video.mp4`,
        {
          method: "POST",
          headers: {
            "Authorization": `Bearer ${SUPABASE_ANON_KEY}`,
            "Content-Type": "video/mp4",
          },
          body: videoBuffer,
        }
      );

      const uploadData = await uploadResponse.json();
      videoUrl = uploadData.publicUrl || `${SUPABASE_URL}/storage/v1/object/public/campaign-videos/${campaign_id}/video.mp4`;
    }

    return new Response(
      JSON.stringify({ 
        video_url: videoUrl,
        mime_type: "video/mp4" 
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

async function pollResult(requestId: string | undefined, maxAttempts: number = 60): Promise<MuAPIResponse | null> {
  if (!requestId) return null;
  
  const checkResponse = await fetch(
    `https://api.muapi.ai/api/v1/predictions/${requestId}/result`,
    {
      headers: { "x-api-key": MUAPI_API_KEY },
    }
  );
  
  const data: MuAPIResponse = await checkResponse.json();
  
  if (data.status === "completed") {
    return data;
  }
  
  if (data.status === "failed") {
    throw new Error("Video generation failed");
  }

  await new Promise(resolve => setTimeout(resolve, 2000));
  return pollResult(requestId, maxAttempts - 1);
}