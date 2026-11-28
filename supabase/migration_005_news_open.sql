-- 005: 소식은 승인된 구성원 누구나 모든 분류(공지 포함)로 작성. 맨 위 고정만 관리자
create or replace function public.gallery_guard() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() and not public.is_service() then
    if new.pinned and (tg_op = 'INSERT' or not old.pinned) then
      raise exception '맨 위 고정은 관리자만 할 수 있습니다.';
    end if;
    if tg_op = 'UPDATE' then
      new.created_by := old.created_by;
      new.pinned := old.pinned;
    end if;
  end if;
  return new;
end $$;
