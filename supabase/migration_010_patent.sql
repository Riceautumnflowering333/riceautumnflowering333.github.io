-- 010: 특허 (출원/등록)
alter table public.publications add column if not exists patent_no text not null default '';
alter table public.publications add column if not exists patent_status text not null default '';
alter table public.publications drop constraint if exists publications_pub_type_check;
alter table public.publications add constraint publications_pub_type_check
  check (pub_type in ('journal', 'conference', 'thesis', 'patent'));
alter table public.publications drop constraint if exists publications_patent_check;
alter table public.publications add constraint publications_patent_check
  check (patent_status in ('', 'Filed', 'Registered') and char_length(patent_no) <= 60);
-- 소식 분류에 '영상' 추가
alter table public.gallery drop constraint if exists gallery_category_check;
alter table public.gallery add constraint gallery_category_check
  check (category in ('공지', '논문', '수상', '학회·발표', '행사', '영상', '기타'));
