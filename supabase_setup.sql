-- Supabase setup: profiles table, trigger, and RLS policies
-- Run this in Supabase SQL editor (Project -> SQL Editor -> New query)

-- 1) Create profiles table linked to auth.users
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  email text,
  full_name text,
  phone text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- 2) Trigger function to auto-create profile on new auth.users
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer as $$
begin
  insert into public.profiles (id, email, created_at, updated_at)
  values (NEW.id, NEW.email, now(), now())
  on conflict (id) do nothing;
  return NEW;
end;
$$;

-- Remove existing trigger if present, then create a new one
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
after insert on auth.users
for each row execute procedure public.handle_new_user();

-- 3) Enable Row Level Security and create policiesdatabase

alter table public.profiles enable row level security;

-- Drop policies if they already exist to allow safe re-runs
drop policy if exists "Profiles: select own" on public.profiles;
drop policy if exists "Profiles: update own" on public.profiles;
drop policy if exists "Profiles: insert own" on public.profiles;

-- allow users to select their own profile
create policy "Profiles: select own" on public.profiles
for select using (auth.uid() = id);

-- allow users to update their own profile
create policy "Profiles: update own" on public.profiles
for update using (auth.uid() = id) with check (auth.uid() = id);

-- allow users to insert (if you expect client-side insert)
create policy "Profiles: insert own" on public.profiles
for insert with check (auth.uid() = id);

-- Optional: grant explicit permissions to anon role if you need public read access
-- revoke all on public.profiles from public;
-- grant select on public.profiles to anon;

-- You can run additional migrations here if needed.
