#!/usr/bin/env python3
"""공개 데이터를 assets/data/snapshot.json 으로 백업합니다.

- Supabase에 문제가 생겨도 홈페이지가 이 백업으로 표시됩니다.
- 매일 실행되어 Supabase 무료 프로젝트가 일시정지되지 않게 하는 역할도 합니다.
"""
import json
from pathlib import Path

import supa

OUT = Path(__file__).resolve().parent.parent / "assets" / "data" / "snapshot.json"
DROP = {"user_id", "created_by", "updated_by"}


def clean(rows):
    return [{k: v for k, v in r.items() if k not in DROP} for r in rows]


def main():
    supa.require()
    data = {
        "members": clean(supa.get("members", "select=*&visible=eq.true&order=sort_order,name")),
        "site_pages": clean(supa.get("site_pages", "select=*")),
        "publications": clean(supa.get("publications", "select=*&hidden=eq.false&order=year.desc.nullslast,title")),
        "gallery": clean(supa.get("gallery", "select=*&order=date.desc")),
        "equipment": clean(supa.get("equipment", "select=*&order=name")),
    }
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True)
    old = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    if text != old:
        OUT.write_text(text, encoding="utf-8")
        print("백업 갱신:", {k: len(v) for k, v in data.items()})
    else:
        print("변경 없음")


if __name__ == "__main__":
    main()
