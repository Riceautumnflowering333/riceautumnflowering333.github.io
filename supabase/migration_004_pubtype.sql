-- 004: 논문 종류 (저널 / 학회 발표). 여러 번 실행해도 안전
alter table public.publications add column if not exists pub_type text not null default 'journal';
alter table public.publications drop constraint if exists publications_pub_type_check;
alter table public.publications add constraint publications_pub_type_check check (pub_type in ('journal', 'conference'));
