-- Create campaigns table for storing generated content
create table if not exists campaigns (
  id uuid primary key default uuid_generate_v4(),
  campaign_id text unique not null,
  brand_brief text not null,
  tone text,
  status text default 'pending',
  created_at timestamp with time zone default now(),
  completed_at timestamp with time zone,
  sections jsonb default '{}',
  video_url text,
  audio_url text,
  images jsonb default '[]',
  score jsonb default '{}'
);

-- Create index for quick lookups
create index if not exists idx_campaigns_campaign_id on campaigns(campaign_id);
create index if not exists idx_campaigns_created_at on campaigns(created_at desc);

-- Enable Row Level Security (optional - adjust as needed)
alter table campaigns enable row level security;

-- Create policy for public read access (adjust for production)
create policy if not exists "Campaigns are accessible" 
  on campaigns for select using (true);