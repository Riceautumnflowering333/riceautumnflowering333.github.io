-- 006: 소식에 영상 (직접 업로드한 짧은 영상 + YouTube 링크)
alter table public.gallery add column if not exists videos text[] not null default '{}';
alter table public.gallery add column if not exists youtube text[] not null default '{}';
create or replace function public.all_youtube(arr text[]) returns boolean
language sql immutable as $$
  select coalesce(bool_and(u ~ '^https://(www\.)?(youtube\.com/(watch\?v=|shorts/|embed/)|youtu\.be/)[A-Za-z0-9_-]{6,}'), true) from unnest(arr) as u;
$$;
alter table public.gallery drop constraint if exists gallery_media_checks;
alter table public.gallery add constraint gallery_media_checks check (
  public.all_https(videos) and cardinality(videos) <= 5 and public.all_youtube(youtube) and cardinality(youtube) <= 5);

-- 저장소: 사진 + 영상(mp4/webm/mov), 파일당 최대 50MB (무료 플랜 상한)
update storage.buckets
   set file_size_limit = 52428800,
       allowed_mime_types = array['image/jpeg', 'image/png', 'image/webp', 'video/mp4', 'video/webm', 'video/quicktime']
 where id = 'media';
