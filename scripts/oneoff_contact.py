"""한 번만 실행: 총괄 관리자를 성정하로 지정하고, 모집 글에 직접 적어 둔 문의 줄을 지웁니다(이제 자동 표시)."""
import re
import requests
import supa

supa.require()
ms = [m for m in supa.get("members", "select=id,name,email") if m["name"] == "성정하" and m.get("email")]
if not ms:
    raise SystemExit("성정하 구성원을 찾지 못했습니다.")
pid = ms[0]["id"]
r = requests.post(f"{supa.URL}/rest/v1/site_pages?on_conflict=key", json={"key": "contact_person", "title": "총괄 관리자", "body": pid},
                  timeout=60, headers=supa.headers({"Prefer": "resolution=merge-duplicates,return=minimal"}))
r.raise_for_status()
row = supa.get("site_pages", "select=key,body,body_en&key=eq.about_join")[0]
strip = lambda t: re.sub(r"\n*\s*(문의|Contact)\s*:[^\n]*\s*$", "", t or "").rstrip()
patch = {"body": strip(row["body"]), "body_en": strip(row["body_en"])}
r = requests.patch(f"{supa.URL}/rest/v1/site_pages?key=eq.about_join", json=patch, timeout=60, headers=supa.headers({"Prefer": "return=minimal"}))
r.raise_for_status()
print("contact_person =", pid, "| about_join:", repr(patch["body"][-40:]), "|", repr(patch["body_en"][-40:]))
