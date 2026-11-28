-- 012: 자동 번역(영어 화면용). 번역문은 Edge Function(translate)이 서비스 키로 채웁니다.
alter table public.gallery      add column if not exists title_en text not null default '';
alter table public.gallery      add column if not exists description_en text not null default '';
alter table public.gallery      add column if not exists tr_hash text;
alter table public.members      add column if not exists education_en text not null default '';
alter table public.members      add column if not exists bio_en text not null default '';
alter table public.members      add column if not exists current_position_en text not null default '';
alter table public.members      add column if not exists thesis_en text not null default '';
alter table public.members      add column if not exists tr_hash text;
alter table public.publications add column if not exists title_en text not null default '';
alter table public.publications add column if not exists venue_en text not null default '';
alter table public.publications add column if not exists tr_hash text;
alter table public.site_pages   add column if not exists tr_hash text;
