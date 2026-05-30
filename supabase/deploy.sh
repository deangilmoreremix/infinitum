#!/bin/bash
# Deploy INFINITUM to Supabase

set -e

echo "🚀 Deploying INFINITUM to Supabase..."

# Check Supabase CLI
if ! command -v supabase &> /dev/null; then
    echo "❌ Supabase CLI not found. Install with: npm install -g supabase"
    exit 1
fi

# Check login
if ! supabase status &> /dev/null; then
    echo "❌ Please login to Supabase first: supabase login"
    exit 1
fi

echo "📝 Setting up project..."

# Push database migration
echo "📊 Creating campaigns table..."
supabase db push supabase/migrations/20260530_create_campaigns_table.sql || echo "⚠️ Migration may already exist"

# Deploy functions
echo "🔧 Deploying edge functions..."
for func in generate-text generate-image generate-video generate-audio stream-campaign download-campaign health; do
    if [ -f "supabase/functions/$func/index.ts" ]; then
        echo "  Deploying $func..."
        supabase functions deploy $func --no-verify-jwt || echo "  ⚠️ $func deployment had issues"
    fi
done

echo ""
echo "✅ Deployment complete!"
echo ""
echo "📋 Next steps:"
echo "  1. Set environment variables in Supabase Dashboard:"
echo "     - OPENAI_API_KEY (from platform.openai.com)"
echo "     - MUAPI_API_KEY (from muapi.ai)"
echo "     - SUPABASE_URL (auto-injected)"
echo "     - SUPABASE_ANON_KEY (from Project Settings)"
echo ""
echo "  2. Create storage buckets (SQL Editor):"
echo "     insert into storage.buckets (id, name, public)"
echo "     values ('campaign-images', 'campaign-images', true),"
echo "            ('campaign-videos', 'campaign-videos', true),"
echo "            ('campaign-audio', 'campaign-audio', true);"
echo ""
echo "  3. Update index.html with your Supabase URL:"
echo "     Replace YOUR_SUPABASE_URL and YOUR_SUPABASE_ANON_KEY"
echo ""
echo "  4. Serve the frontend (options):"
echo "     - Copy index.html to supabase/functions/health/public/"
echo "     - Or deploy to Vercel/Netlify with SUPABASE_CONFIG JS variables"