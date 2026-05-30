const SUPABASE_URL = Deno.env.get("SUPABASE_URL")!;

Deno.serve(async (req) => {
  const corsHeaders = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
    "Access-Control-Allow-Methods": "GET, OPTIONS",
  };

  if (req.method === "OPTIONS") {
    return new Response("ok", { headers: corsHeaders });
  }

  const url = new URL(req.url);
  const path = url.pathname;

  if (path === "/health" || path === "/") {
    return new Response(
      JSON.stringify({ 
        status: "ok", 
        agent: "INFINITUM",
        stack: "Supabase · OpenAI · MuAPI",
        version: "2.0.0"
      }),
      { headers: { "Content-Type": "application/json", ...corsHeaders } }
    );
  }

  if (path === "/campaigns" && req.method === "GET") {
    return new Response(
      JSON.stringify({ message: "Use Supabase client to query campaigns table" }),
      { headers: { "Content-Type": "application/json", ...corsHeaders } }
    );
  }

  return new Response(
    JSON.stringify({ error: "Not found" }),
    { status: 404, headers: { "Content-Type": "application/json", ...corsHeaders } }
  );
});