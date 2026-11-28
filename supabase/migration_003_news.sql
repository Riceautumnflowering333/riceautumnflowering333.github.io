-- 003: 갤러리 → 소식 (분류·상단 고정). 여러 번 실행해도 안전
alter table public.gallery add column if not exists category text not null default '행사';
alter table public.gallery add column if not exists pinned boolean not null default false;
alter table public.gallery drop constraint if exists gallery_category_check;
alter table public.gallery add constraint gallery_category_check
  check (category in ('공지', '논문', '수상', '학회·발표', '행사', '기타'));
alter table public.gallery drop constraint if exists gallery_checks;
alter table public.gallery add constraint gallery_checks check (
  public.all_https(images) and cardinality(images) <= 30
  and char_length(title) between 1 and 200 and char_length(description) <= 5000);

-- 공지·상단 고정은 관리자만, 작성자는 바뀌지 않음
create or replace function public.gallery_guard() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() and not public.is_service() then
    if new.category = '공지' or new.pinned then
      raise exception '공지와 상단 고정은 관리자만 쓸 수 있습니다.';
    end if;
    if tg_op = 'UPDATE' then
      new.created_by := old.created_by;
    end if;
  end if;
  return new;
end $$;
drop trigger if exists gallery_guard on public.gallery;
create trigger gallery_guard before insert or update on public.gallery
  for each row execute function public.gallery_guard();
