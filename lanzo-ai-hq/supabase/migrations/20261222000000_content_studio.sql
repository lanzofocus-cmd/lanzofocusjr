-- LANZO AI HQ: content studio (video library + content calendar), manual channel stats and the
-- daily morning brief. Same security model as every other table: RLS on, members may read,
-- and only the HQ server (its own database connection) writes. Nothing is granted to anon.

create table public.videos (
  id text primary key,
  number int check (number is null or number between 1 and 100000),
  title text not null check (char_length(title) between 1 and 160),
  status text not null default 'idea' check (status in ('idea', 'scripting', 'editing', 'ready', 'posted')),
  platform text not null default 'both' check (platform in ('tiktok', 'youtube', 'both')),
  scheduled_for date,
  posted_at timestamptz,
  url text check (url is null or (url like 'https://%' and char_length(url) <= 500)),
  -- Small preview image as a data URL, resized in the browser (about 15 KB).
  thumbnail text check (thumbnail is null or (thumbnail ~ '^data:image/(jpeg|png|webp);base64,' and char_length(thumbnail) <= 80000)),
  notes text not null default '' check (char_length(notes) <= 4000),
  task_id text references public.tasks(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  is_demo boolean not null default false
);
create index videos_scheduled_idx on public.videos (scheduled_for);

create table public.channel_stats (
  id text primary key,
  platform text not null check (platform in ('tiktok', 'youtube')),
  followers bigint not null check (followers >= 0),
  views bigint not null check (views >= 0),
  recorded_on date not null,
  created_at timestamptz not null default now(),
  is_demo boolean not null default false,
  unique (platform, recorded_on)
);

alter table public.videos enable row level security;
alter table public.channel_stats enable row level security;
create policy videos_read on public.videos for select to authenticated using (public.is_member());
create policy channel_stats_read on public.channel_stats for select to authenticated using (public.is_member());
revoke all on public.videos, public.channel_stats from anon, authenticated;
grant select on public.videos, public.channel_stats to authenticated;

-- Morning brief: local time (null = off), time zone, and the local day it last went out.
alter table public.company_settings
  add column brief_time text check (brief_time is null or brief_time ~ '^([01][0-9]|2[0-3]):[0-5][0-9]$'),
  add column timezone text not null default 'Asia/Manila' check (char_length(timezone) between 1 and 64),
  add column brief_last_sent date;

alter type public.notification_category add value if not exists 'morning_brief';
