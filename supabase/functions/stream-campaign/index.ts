/// <reference types="https://deno.land/x/supabase@2.0.0/mod.ts" />

const SUPABASE_URL = Deno.env.get("SUPABASE_URL")!;
const SUPABASE_ANON_KEY = Deno.env.get("SUPABASE_ANON_KEY")!;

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

    const campaignId = crypto.randomUUID().slice(0, 8);
    const stream = new TransformStream();
    const writer = stream.writable.getWriter();
    const encoder = new TextEncoder();

    (async () => {
      const startTime = Date.now();
      
      try {
        await writer.write(encoder.encode(`data: ${JSON.stringify({ section: "STATUS", content: "Generating campaign content..." })}\n\n`));
        
        const textResponse = await fetch(`${SUPABASE_URL}/functions/v1/generate-text`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ brief, tone }),
        });

        const textData = await textResponse.json();
        if (!textResponse.ok) throw new Error(textData.error || "Text generation failed");

        const sections = textData.sections || {};
        
        for (const section of SECTION_ORDER) {
          const content = sections[section] || "";
          if (!content) continue;
          
          await writer.write(encoder.encode(`data: ${JSON.stringify({ 
            section, 
            type: "text", 
            content,
            part_index: SECTION_ORDER.indexOf(section) * 3 
          })}\n\n`));

          await writer.write(encoder.encode(`data: ${JSON.stringify({ 
            section, 
            type: "status", 
            content: "Generating visual..." 
          })}\n\n`));

          const imgResponse = await fetch(`${SUPABASE_URL}/functions/v1/generate-image`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ section, brief }),
          });

          const imgData = await imgResponse.json();
          if (imgResponse.ok && imgData.image_b64) {
            await writer.write(encoder.encode(`data: ${JSON.stringify({ 
              section, 
              type: "image", 
              image_b64: imgData.image_b64,
              mime_type: imgData.mime_type,
              part_index: SECTION_ORDER.indexOf(section) * 3 + 1
            })}\n\n`));
          }

          if (section === "VIDEO") {
            await writer.write(encoder.encode(`data: ${JSON.stringify({ 
              section, 
              type: "status", 
              content: "Generating video with MuAPI..." 
            })}\n\n`));

            const vidResponse = await fetch(`${SUPABASE_URL}/functions/v1/generate-video`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ section_text: content, brief, campaign_id: campaignId }),
            });

            const vidData = await vidResponse.json();
            if (vidResponse.ok && vidData.video_url) {
              await writer.write(encoder.encode(`data: ${JSON.stringify({ 
                section, 
                type: "video", 
                media_url: vidData.video_url,
                mime_type: "video/mp4",
                part_index: SECTION_ORDER.indexOf(section) * 3 + 2
              })}\n\n`));
            }
          }

          if (section === "AUDIO") {
            await writer.write(encoder.encode(`data: ${JSON.stringify({ 
              section, 
              type: "status", 
              content: "Generating voiceover with MuAPI..." 
            })}\n\n`));

            const audResponse = await fetch(`${SUPABASE_URL}/functions/v1/generate-audio`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ section_text: content, brief, campaign_id: campaignId }),
            });

            const audData = await audResponse.json();
            if (audResponse.ok && audData.audio_url) {
              await writer.write(encoder.encode(`data: ${JSON.stringify({ 
                section, 
                type: "audio", 
                media_url: audData.audio_url,
                mime_type: "audio/mp3",
                part_index: SECTION_ORDER.indexOf(section) * 3 + 2
              })}\n\n`));
            }
          }
        }

        const elapsed = Math.round((Date.now() - startTime) / 1000);
        await writer.write(encoder.encode(`data: ${JSON.stringify({ 
          section: "DONE", 
          content: "", 
          part_index: -1, 
          campaign_id: campaignId, 
          elapsed 
        })}\n\n`));

      } catch (error) {
        await writer.write(encoder.encode(`data: ${JSON.stringify({ 
          section: "ERROR", 
          content: error.message, 
          part_index: -1 
        })}\n\n`));
      } finally {
        writer.close();
      }
    })();

    return new Response(stream.readable, {
      headers: {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        ...corsHeaders,
      },
    });

  } catch (error) {
    return new Response(
      JSON.stringify({ error: error.message }),
      { status: 500, headers: { "Content-Type": "application/json", ...corsHeaders } }
    );
  }
});