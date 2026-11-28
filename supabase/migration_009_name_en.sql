-- 009: 회원가입 때 영문 이름(이름·성)을 받아 구성원 카드에 넣기
alter table public.accounts add column if not exists name_en text not null default '';
alter table public.accounts drop constraint if exists accounts_name_en_check;
alter table public.accounts add constraint accounts_name_en_check check (char_length(name_en) <= 80);

create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
declare
  admin_email text;
  is_boot boolean;
begin
  select value into admin_email from public.settings where key = 'admin_email';
  is_boot := lower(new.email) = lower(coalesce(admin_email, ''));
  insert into public.accounts (user_id, email, display_name, name_en, requested_position, status, is_admin)
  values (new.id, new.email,
          left(coalesce(new.raw_user_meta_data ->> 'name', ''), 50),
          left(regexp_replace(coalesce(new.raw_user_meta_data ->> 'name_en', ''), '[^A-Za-z .''-]', '', 'g'), 80),
          left(coalesce(new.raw_user_meta_data ->> 'position', ''), 30),
          case when is_boot then 'approved' else 'pending' end,
          is_boot)
  on conflict (user_id) do nothing;
  if is_boot then
    perform public.ensure_member(new.id);
  end if;
  return new;
end $$;

create or replace function public.ensure_member(uid uuid) returns void
language plpgsql security definer set search_path = public as $$
declare a public.accounts;
begin
  select * into a from public.accounts where user_id = uid;
  if a.user_id is null or exists (select 1 from public.members where user_id = uid) then
    return;
  end if;
  perform set_config('lab.bypass', 'on', true);   -- 아래 insert 는 보호 트리거를 건너뜀
  insert into public.members (user_id, name, name_en, position, email)
  values (uid,
          coalesce(nullif(a.display_name, ''), split_part(a.email, '@', 1)),
          coalesce(a.name_en, ''),
          coalesce(nullif(a.requested_position, ''), '석사과정'),
          a.email);
  perform set_config('lab.bypass', 'off', true);
end $$;
