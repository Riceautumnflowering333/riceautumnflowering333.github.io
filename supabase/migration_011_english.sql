-- 011: 영어 화면용 칸 (소개 페이지 글·연락처 영문 주소)
alter table public.site_pages add column if not exists title_en text not null default '' check (char_length(title_en) <= 100);
alter table public.site_pages add column if not exists body_en  text not null default '' check (char_length(body_en) <= 20000);
