"""Supabase REST 호출 도우미 (GitHub Actions 전용, 서비스 키 사용)."""
import os
import sys

import requests

URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
KEY = os.environ.get("SUPABASE_SERVICE_KEY", "").strip()


def require():
    if not URL or not KEY:
        print("SUPABASE_URL / SUPABASE_SERVICE_KEY 시크릿이 설정되지 않았습니다. README의 설치 순서를 확인하세요.")
        sys.exit(0)


def headers(extra=None):
    h = {"apikey": KEY, "Content-Type": "application/json"}
    if not KEY.startswith("sb_"):          # 예전 방식(JWT) 키는 Authorization 도 필요
        h["Authorization"] = f"Bearer {KEY}"
    h.update(extra or {})
    return h


def get(table, query="select=*"):
    rows, start, step = [], 0, 1000
    while True:
        r = requests.get(f"{URL}/rest/v1/{table}?{query}", timeout=60,
                         headers=headers({"Range-Unit": "items", "Range": f"{start}-{start + step - 1}"}))
        r.raise_for_status()
        chunk = r.json()
        rows += chunk
        if len(chunk) < step:
            return rows
        start += step


def insert(table, row):
    r = requests.post(f"{URL}/rest/v1/{table}", json=row, timeout=60, headers=headers({"Prefer": "return=minimal"}))
    r.raise_for_status()


def update(table, row_id, patch):
    r = requests.patch(f"{URL}/rest/v1/{table}?id=eq.{row_id}", json=patch, timeout=60,
                       headers=headers({"Prefer": "return=minimal"}))
    r.raise_for_status()


def delete(table, row_id):
    r = requests.delete(f"{URL}/rest/v1/{table}?id=eq.{row_id}", timeout=60, headers=headers())
    r.raise_for_status()
