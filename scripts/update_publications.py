#!/usr/bin/env python3
"""구성원의 ORCID / Semantic Scholar ID로 논문을 모아 Supabase publications 표에 반영합니다.

- 구성원이 직접 등록한 논문(source=manual)은 건드리지 않고, 같은 논문이면 연구실 저자만 합칩니다.
- 관리자가 숨긴 논문(hidden)은 계속 숨긴 채로 둡니다 (다시 나타나지 않음).
- 구성원별 연도 제한: 관리자 페이지의 '논문 표시 시작/끝 연도'.
- API가 일시적으로 실패하면 그 구성원의 기존 자동 논문은 그대로 둡니다.
"""
import html
import os
import re
import sys
import time
from pathlib import Path

import requests
import supa

UA = {"User-Agent": "lab-website-publication-bot (GitHub Actions)"}
S2_KEY = os.environ.get("S2_API_KEY", "").strip()
MAX_AUTHORS = 10


def http_get(url, params=None, headers=None, tries=4):
    h = dict(UA, **(headers or {}))
    for i in range(tries):
        try:
            r = requests.get(url, params=params, headers=h, timeout=40)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(5 * (i + 1))
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"요청 실패: {url}")


CONF_WORDS = re.compile(r"conference|proceedings|congress|symposium|meeting|workshop|annual\s+conf|학술대회|학회\s*발표", re.I)


THESIS_WORDS = re.compile(r"thesis|dissertation|학위논문|석사|박사", re.I)


def guess_type(raw_type="", venue=""):
    t = (raw_type or "").lower()
    if t in ("dissertation-thesis", "dissertation", "thesis"):
        return "thesis"
    if t == "patent":
        return "patent"
    if t.startswith("conference") or t in ("proceedings-article", "conference"):
        return "conference"
    if t in ("journal-article", "journalarticle", "journal"):
        return "journal"
    if THESIS_WORDS.search(venue or "") and not t:
        return "thesis"
    return "conference" if CONF_WORDS.search(venue or "") else "journal"


def clean_title(t):
    t = re.sub(r"<[^>]+>", "", t or "")
    return html.unescape(re.sub(r"\s+", " ", t)).strip()


def norm_title(t):
    return re.sub(r"[^0-9a-z가-힣]+", "", (t or "").lower())


def key_of(p):
    doi = (p.get("doi") or "").lower().strip()
    return f"doi:{doi}" if doi else f"t:{norm_title(p.get('title'))}"


def to_year(v):
    try:
        return int(str(v)[:4])
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- sources
def fetch_orcid(orcid):
    data = http_get(f"https://pub.orcid.org/v3.0/{orcid}/works", headers={"Accept": "application/json"})
    pubs = []
    for g in data.get("group", []):
        s = (g.get("work-summary") or [{}])[0]
        title = clean_title(((s.get("title") or {}).get("title") or {}).get("value", ""))
        if not title:
            continue
        year = to_year((((s.get("publication-date") or {}).get("year")) or {}).get("value"))
        venue = ((s.get("journal-title") or {}).get("value")) or ""
        if not venue and (s.get("type") or "").lower() == "dissertation-thesis":
            venue = (((s.get("organization") or {}).get("name")) or "")
        doi = ""
        for eid in ((s.get("external-ids") or {}).get("external-id") or []):
            if (eid.get("external-id-type") or "").lower() == "doi":
                doi = (eid.get("external-id-value") or "").strip()
                doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi, flags=re.I)
                break
        url = ((s.get("url") or {}).get("value")) or (f"https://doi.org/{doi}" if doi else "")
        pubs.append({"title": title, "authors": "", "venue": venue, "year": year, "doi": doi, "url": url,
                     "pub_type": guess_type(s.get("type"), venue)})
    return pubs


def s2_headers():
    return {"x-api-key": S2_KEY} if S2_KEY else {}


def fmt_authors(names):
    names = [n for n in names if n]
    if len(names) > MAX_AUTHORS:
        return ", ".join(names[:MAX_AUTHORS]) + ", et al."
    return ", ".join(names)


def fetch_s2(author_id):
    pubs, offset = [], 0
    while True:
        data = http_get(f"https://api.semanticscholar.org/graph/v1/author/{author_id}/papers",
                        params={"fields": "title,year,venue,externalIds,authors,url,publicationTypes", "limit": 500, "offset": offset},
                        headers=s2_headers())
        for p in data.get("data", []):
            title = clean_title(p.get("title"))
            if not title:
                continue
            doi = ((p.get("externalIds") or {}).get("DOI")) or ""
            pubs.append({"title": title,
                         "authors": fmt_authors([a.get("name") for a in p.get("authors") or []]),
                         "venue": p.get("venue") or "", "year": p.get("year"), "doi": doi,
                         "url": (f"https://doi.org/{doi}" if doi else p.get("url") or ""),
                         "pub_type": guess_type("conference" if ("Conference" in (p.get("publicationTypes") or []) and "JournalArticle" not in (p.get("publicationTypes") or [])) else ("journal" if "JournalArticle" in (p.get("publicationTypes") or []) else ""), p.get("venue") or "")})
        if data.get("next") is None:
            break
        offset = data["next"]
        time.sleep(1)
    return pubs


def enrich_authors(pubs):
    """ORCID에는 저자 목록이 없어서, DOI가 있으면 Semantic Scholar에서 저자를 채웁니다 (실패해도 무시)."""
    need = [p for p in pubs if not p.get("authors") and p.get("doi")]
    for i in range(0, len(need), 400):
        chunk = need[i:i + 400]
        try:
            r = requests.post("https://api.semanticscholar.org/graph/v1/paper/batch",
                              params={"fields": "authors,venue"},
                              json={"ids": [f"DOI:{p['doi']}" for p in chunk]},
                              headers=dict(UA, **s2_headers()), timeout=60)
            r.raise_for_status()
            for p, info in zip(chunk, r.json()):
                if info:
                    p["authors"] = fmt_authors([a.get("name") for a in info.get("authors") or []])
                    if not p.get("venue"):
                        p["venue"] = info.get("venue") or ""
        except Exception as e:  # noqa: BLE001
            print(f"[경고] 저자 정보 보강 실패: {e}", file=sys.stderr)
        time.sleep(1)


# ---------------------------------------------------------------- merge
def db_key(doi, title):
    """DB 트리거(publications_guard)와 같은 규칙으로 중복 확인 키를 만듭니다."""
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", (doi or "").strip(), flags=re.I).strip().lower()
    return f"doi:{d}" if d else f"t:{norm_title(title)}"


def in_range(pub, member):
    y = to_year(pub.get("year"))
    lo, hi = to_year(member.get("pub_from")), to_year(member.get("pub_until"))
    if y is None:
        return True
    return (lo is None or y >= lo) and (hi is None or y <= hi)


def main():
    supa.require()
    members = supa.get("members", "select=id,name,orcid,semantic_scholar,pub_from,pub_until")
    existing = supa.get("publications", "select=*")
    by_key = {p["key"]: p for p in existing}
    by_title = {f"t:{norm_title(p['title'])}": p for p in existing}

    found, failed, fetched_ok = {}, set(), set()
    for m in members:
        orcid = (m.get("orcid") or "").strip()
        s2 = str(m.get("semantic_scholar") or "").strip()
        if not orcid and not s2:
            continue
        got = []
        try:
            if orcid:
                got += fetch_orcid(orcid)
            if s2:
                got += fetch_s2(s2)
            print(f"{m.get('name')}: {len(got)}건")
            fetched_ok.add(m["id"])
        except Exception as e:  # noqa: BLE001
            print(f"[경고] {m.get('name')} 논문 수집 실패 — 기존 목록 유지: {e}", file=sys.stderr)
            failed.add(m["id"])
            continue
        for p in got:
            if not in_range(p, m):
                continue
            k = db_key(p.get("doi"), p.get("title"))
            cur = found.setdefault(k, {"title": "", "authors": "", "venue": "", "year": None, "doi": "", "url": "", "member_ids": [], "pub_type": ""})
            for f in ("title", "authors", "venue", "year", "doi", "url", "pub_type"):
                if p.get(f) and not cur.get(f):
                    cur[f] = p[f]
            if m["id"] not in cur["member_ids"]:
                cur["member_ids"].append(m["id"])

    enrich_authors(list(found.values()))

    added = changed = removed = 0
    seen_ids = set()
    for k, p in found.items():
        ex = by_key.get(k) or by_title.get(f"t:{norm_title(p['title'])}")
        if ex is None:
            row = {"title": p["title"], "authors": p["authors"] or "", "venue": p["venue"] or "",
                   "year": to_year(p["year"]), "doi": p["doi"] or "", "url": p["url"] or "",
                   "member_ids": p["member_ids"], "source": "auto", "pub_type": p.get("pub_type") or "journal"}
            try:
                supa.insert("publications", row)
                added += 1
            except Exception as e:  # noqa: BLE001
                print(f"[경고] 추가 실패: {p['title'][:60]} — {e}", file=sys.stderr)
            continue
        seen_ids.add(ex["id"])
        patch = {}
        ids = list(dict.fromkeys((ex.get("member_ids") or []) + p["member_ids"]))
        if set(ids) != set(ex.get("member_ids") or []):
            patch["member_ids"] = ids
        if ex.get("source") == "auto":          # 직접 등록한 논문의 내용은 바꾸지 않음
            for f in ("authors", "venue", "url"):
                if p.get(f) and not ex.get(f):
                    patch[f] = p[f]
            if to_year(p.get("year")) and not ex.get("year"):
                patch["year"] = to_year(p["year"])
        if patch:
            supa.update("publications", ex["id"], patch)
            changed += 1

    # 더 이상 수집되지 않는 자동 논문 정리 (숨긴 논문·수집 실패 구성원 논문은 유지)
    for ex in existing:
        if ex.get("source") != "auto" or ex["id"] in seen_ids or ex.get("hidden"):
            continue
        mids = set(ex.get("member_ids") or [])
        if mids & failed:
            continue
        supa.delete("publications", ex["id"])
        removed += 1

    print(f"완료: 추가 {added} · 갱신 {changed} · 정리 {removed}")


if __name__ == "__main__":
    main()
