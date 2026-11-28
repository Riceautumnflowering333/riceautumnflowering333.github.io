-- 008: 학위논문 종류 추가 + 발표 형식 영문 표기(Oral/Poster/Invited/Other)
alter table public.publications add column if not exists degree text not null default '';

alter table public.publications drop constraint if exists publications_pub_type_check;
alter table public.publications add constraint publications_pub_type_check
  check (pub_type in ('journal', 'conference', 'thesis'));

alter table public.publications drop constraint if exists publications_presentation_check;
update public.publications set presentation = case presentation
  when '구두' then 'Oral' when '포스터' then 'Poster' when '초청' then 'Invited' when '기타' then 'Other' else presentation end;
alter table public.publications add constraint publications_presentation_check
  check (presentation in ('', 'Oral', 'Poster', 'Invited', 'Other') and char_length(location) <= 200);

alter table public.publications drop constraint if exists publications_degree_check;
alter table public.publications add constraint publications_degree_check check (degree in ('', 'master', 'doctoral'));
