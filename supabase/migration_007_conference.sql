-- 007: 학회 발표 정보 (발표일·발표 형식·장소)
alter table public.publications add column if not exists event_date date;
alter table public.publications add column if not exists presentation text not null default '';
alter table public.publications add column if not exists location text not null default '';
alter table public.publications drop constraint if exists publications_presentation_check;
alter table public.publications add constraint publications_presentation_check
  check (presentation in ('', '구두', '포스터', '초청', '기타') and char_length(location) <= 200);
