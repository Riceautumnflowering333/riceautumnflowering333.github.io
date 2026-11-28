// 자동 번역 (한국어 → 영어). 승인된 구성원이 글을 저장하면 사이트가 이 함수를 부르고,
// 함수가 DeepL로 번역해 *_en 칸에 저장합니다. 번역 키(DEEPL_API_KEY)는 Supabase 비밀값에만 둡니다.
import { createClient } from 'npm:@supabase/supabase-js@2';

const ORIGIN = 'https://khu-cbm.github.io';
const cors = {
  'Access-Control-Allow-Origin': ORIGIN,
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
};
const FIELDS: Record<string, [string, string][]> = {
  gallery: [['title', 'title_en'], ['description', 'description_en']],
  members: [['education', 'education_en'], ['bio', 'bio_en'], ['current_position', 'current_position_en'], ['thesis', 'thesis_en']],
  publications: [['title', 'title_en'], ['venue', 'venue_en']],
  site_pages: [['body', 'body_en']],
};
const HANGUL = /[가-힣]/;
const MAX_CHARS = 150000; // 한 번 호출에 번역할 최대 글자 수

async function sha(s: string) {
  const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  return Array.from(new Uint8Array(b)).map((x) => x.toString(16).padStart(2, '0')).join('');
}

// 구성원 이름은 DeepL이 로마자로 바꾸지 않도록, 번역 전에 본인이 등록한 영문 이름으로 바꿔 둡니다.
// (예: 박주호 → Jooho Park) 긴 이름부터 바꿔서 겹치는 이름이 섞이지 않게 합니다.
type NameMap = [string, string][];
function applyNames(text: string, names: NameMap) {
  const used: string[] = [];
  let out = text;
  for (const [ko, enName] of names) {
    if (out.includes(ko)) { out = out.split(ko).join(enName); used.push(ko + '=' + enName); }
  }
  return { out, used };
}

async function deepl(key: string, texts: string[]) {
  const host = key.endsWith(':fx') ? 'https://api-free.deepl.com' : 'https://api.deepl.com';
  const r = await fetch(host + '/v2/translate', {
    method: 'POST',
    headers: { Authorization: 'DeepL-Auth-Key ' + key, 'Content-Type': 'application/json' },
    body: JSON.stringify({ text: texts, source_lang: 'KO', target_lang: 'EN-US', preserve_formatting: true }),
  });
  if (!r.ok) throw new Error('deepl ' + r.status);
  const d = await r.json();
  return (d.translations || []).map((t: { text: string }) => t.text);
}

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: cors });
  const json = (o: unknown, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { ...cors, 'Content-Type': 'application/json' } });
  try {
    const key = Deno.env.get('DEEPL_API_KEY');
    if (!key) return json({ error: 'no_key' }, 503);
    // 서비스 키: 예전 방식(SUPABASE_SERVICE_ROLE_KEY) 또는 새 방식(SUPABASE_SECRET_KEYS JSON) 중 있는 것
    let service = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') || '';
    if (!service) { try { const m = JSON.parse(Deno.env.get('SUPABASE_SECRET_KEYS') || '{}'); service = (Object.values(m)[0] as string) || ''; } catch (_e) { /* 없음 */ } }
    if (!service) return json({ error: 'no_service_key' }, 500);
    const admin = createClient(Deno.env.get('SUPABASE_URL')!, service, { auth: { persistSession: false } });
    const jwt = (req.headers.get('Authorization') || '').replace(/^Bearer\s+/i, '');
    const { data: u } = await admin.auth.getUser(jwt);
    if (!u?.user) return json({ error: 'auth' }, 401);
    const { data: acc } = await admin.from('accounts').select('status, is_admin').eq('user_id', u.user.id).maybeSingle();
    if (!acc || acc.status !== 'approved') return json({ error: 'forbidden' }, 403);

    const body = await req.json().catch(() => ({}));
    const jobs: [string, Record<string, unknown>][] = [];
    if (body.all) {
      if (!acc.is_admin) return json({ error: 'forbidden' }, 403);
      for (const t of Object.keys(FIELDS)) {
        const { data } = await admin.from(t).select('*');
        (data || []).forEach((r) => jobs.push([t, r]));
      }
    } else {
      const t = String(body.table || '');
      if (!FIELDS[t]) return json({ error: 'table' }, 400);
      const idCol = t === 'site_pages' ? 'key' : 'id';
      const { data: r } = await admin.from(t).select('*').eq(idCol, String(body.id || '')).maybeSingle();
      if (r) jobs.push([t, r]);
    }

    const { data: ms } = await admin.from('members').select('name, name_en');
    const names: NameMap = (ms || [])
      .map((m) => [String(m.name || '').trim(), String(m.name_en || '').trim()] as [string, string])
      .filter(([ko, e]) => ko.length >= 2 && HANGUL.test(ko) && e && !HANGUL.test(e))
      .sort((a, b) => b[0].length - a[0].length);

    let chars = 0, updated = 0, skipped = 0;
    for (const [t, r] of jobs) {
      const idCol = t === 'site_pages' ? 'key' : 'id';
      if (t === 'site_pages') {
        if (!String(r.key).startsWith('about_')) continue;
        if (r.body_en && !r.tr_hash) continue; // 관리자가 직접 쓴 영어는 건드리지 않음
      }
      const pairs = FIELDS[t].filter(([s]) => typeof r[s] === 'string' && HANGUL.test(r[s] as string));
      const prepared = pairs.map(([s]) => applyNames(r[s] as string, names));
      const src = pairs.map(([s]) => r[s]).join('\u0001');
      const used = Array.from(new Set(prepared.flatMap((x) => x.used))).sort();
      // 영문 이름이 바뀌면 다시 번역되도록, 쓰인 이름도 해시에 넣습니다 (이름이 없으면 예전 해시와 같음)
      const hash = pairs.length ? await sha(used.length ? src + '\u0002' + used.join('\u0003') : src) : null;
      if (!pairs.length || r.tr_hash === hash) { skipped++; continue; }
      if (chars + src.length > MAX_CHARS) break;
      chars += src.length;
      const out = await deepl(key, prepared.map((x) => x.out));
      const patch: Record<string, unknown> = { tr_hash: hash };
      pairs.forEach(([, d], i) => { patch[d] = out[i] || ''; });
      const { error } = await admin.from(t).update(patch).eq(idCol, r[idCol]);
      if (error) throw error;
      updated++;
    }
    return json({ updated, skipped, chars });
  } catch (e) {
    return json({ error: String((e as Error).message || e) }, 500);
  }
});
