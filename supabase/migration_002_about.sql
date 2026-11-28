-- 002: 학력 칸 + 연구실 소개 페이지 (setup.sql 실행 후 한 번 실행. 여러 번 실행해도 안전)
alter table public.members add column if not exists education text not null default '';
alter table public.members drop constraint if exists members_checks;
alter table public.members add constraint members_checks check (
  public.ok_img(photo_url) and public.ok_url(scholar_url) and public.ok_url(homepage)
  and char_length(name) between 1 and 60 and char_length(name_en) <= 80
  and char_length(bio) <= 2000 and char_length(research) <= 300 and char_length(thesis) <= 300
  and char_length(current_position) <= 200 and char_length(email) <= 200 and char_length(education) <= 1000);

create table if not exists public.site_pages (
  key        text primary key check (key ~ '^[a-z_]{1,40}$'),
  title      text not null default '' check (char_length(title) <= 100),
  body       text not null default '' check (char_length(body) <= 20000),
  updated_by uuid references auth.users(id) on delete set null,
  updated_at timestamptz not null default now()
);
alter table public.site_pages enable row level security;

create or replace function public.site_pages_touch() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  new.updated_at := now();
  if auth.uid() is not null then new.updated_by := auth.uid(); end if;
  return new;
end $$;
drop trigger if exists site_pages_touch on public.site_pages;
create trigger site_pages_touch before insert or update on public.site_pages
  for each row execute function public.site_pages_touch();

drop policy if exists site_pages_select on public.site_pages;
create policy site_pages_select on public.site_pages for select to anon, authenticated using (true);
drop policy if exists site_pages_insert on public.site_pages;
create policy site_pages_insert on public.site_pages for insert to authenticated with check (public.is_admin());
drop policy if exists site_pages_update on public.site_pages;
create policy site_pages_update on public.site_pages for update to authenticated
  using (public.is_admin()) with check (public.is_admin());

grant select on public.site_pages to anon, authenticated;
grant insert, update on public.site_pages to authenticated;
grant all on public.site_pages to service_role;

-- 기본 내용 (관리자가 홈페이지에서 수정)
insert into public.site_pages (key, title, body) values
('about_intro', '연구실 소개', '임상운동역학연구실(Clinical Biomechanics Lab)은 경희대학교 체육학과 소속 연구실로, 사람의 움직임을 역학적으로 분석해 임상과 일상의 문제를 해결하는 연구를 합니다.

보행, 일상 동작, 스포츠 동작에서 나타나는 운동학·운동역학적 특성을 정량적으로 측정하고, 이를 낙상·부상 예방, 재활, 수행력 향상에 활용합니다.

## 연구 방법
- 광학식 모션캡처와 지면반력 측정을 이용한 3차원 동작 분석
- IMU 등 웨어러블 센서를 이용한 실생활 환경의 보행·동작 측정
- 근전도(EMG)를 이용한 근활성 분석
- 머신러닝·딥러닝을 활용한 동작 데이터 분석'),
('about_research', '연구 분야', '## 보행 분석과 낙상 예방
보행 특성과 지면 환경에 따른 변화를 분석하고, 낙상·미끄러짐 위험을 평가합니다.

## 임상 바이오메카닉스
근골격계 통증·질환이 있는 사람의 움직임을 분석하고, 재활과 운동 중재의 효과를 평가합니다.

## 스포츠 바이오메카닉스
스포츠 동작의 운동학·운동역학 분석을 통해 부상 예방과 수행력 향상 방안을 연구합니다.

## 웨어러블 & AI
웨어러블 센서 데이터와 인공지능을 결합해 실험실 밖에서도 쓸 수 있는 동작 평가 기술을 개발합니다.'),
('about_pi', '책임교수', ''),
('about_join', '함께할 연구원 모집', '임상운동역학연구실은 사람의 움직임에 관심 있는 석사·박사과정생과 학부연구생을 모집합니다.

관심 있는 분은 연구실 이메일로 간단한 자기소개와 관심 연구 분야를 보내 주세요.')
on conflict (key) do nothing;
