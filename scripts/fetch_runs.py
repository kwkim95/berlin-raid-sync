#!/usr/bin/env python3
"""intervals.icu에서 러닝 기록을 받아 data/runs.json으로 저장한다.

- 표준 라이브러리만 쓴다 (설치할 것 없음).
- API 키는 환경변수 INTERVALS_API_KEY로만 받는다. 코드·파일에 넣지 않는다.
- 내용이 바뀔 때만 파일이 달라지도록, 받은 시각 같은 값은 넣지 않는다.
"""
import base64
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request

START = os.environ.get("RAID_START", "2026-12-01")
BASE = os.environ.get("INTERVALS_BASE", "https://intervals.icu")
ATHLETE = os.environ.get("INTERVALS_ATHLETE_ID", "0") or "0"  # 0 = 키 주인
OUT = os.environ.get("RAID_OUT", os.path.join(os.path.dirname(__file__), "..", "data", "runs.json"))
RUN_TYPES = {"Run", "TrailRun", "VirtualRun"}  # VirtualRun = 트레드밀 등
FIELDS = "id,start_date_local,type,distance,moving_time,elapsed_time"


def fetch(key: str) -> list:
    newest = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()  # 한국 날짜 기준 오늘
    url = f"{BASE}/api/v1/athlete/{ATHLETE}/activities?oldest={START}&newest={newest}&fields={FIELDS}"
    token = base64.b64encode(f"API_KEY:{key}".encode()).decode()
    req = urllib.request.Request(url, headers={"Authorization": f"Basic {token}", "Accept": "application/json",
                                       "User-Agent": "berlin-raid-sync/1.0"})  # 기본 Python UA는 403으로 막힘)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        hint = " (API 키를 확인하세요)" if e.code in (401, 403) else ""
        sys.exit(f"intervals.icu 응답 오류 {e.code}{hint}")


def to_runs(acts: list) -> list:
    runs = []
    for a in acts:
        if a.get("type") not in RUN_TYPES:
            continue
        dist = a.get("distance") or 0
        if dist <= 0:
            continue
        sec = a.get("moving_time") or a.get("elapsed_time")
        runs.append({
            "iid": str(a["id"]),
            "date": str(a.get("start_date_local", ""))[:10],
            "at": str(a.get("start_date_local") or "") or None,
            "km": round(dist / 1000, 2),
            "sec": int(sec) if sec else None,
            "type": a.get("type"),
        })
    runs = [r for r in runs if r["date"] >= START]
    runs.sort(key=lambda r: (r["date"], r["iid"]))
    return runs


def main() -> None:
    key = os.environ.get("INTERVALS_API_KEY", "").strip()
    if not key:
        sys.exit("INTERVALS_API_KEY가 없어요. GitHub 저장소 Secrets에 넣어 주세요.")
    acts = fetch(key)
    if not isinstance(acts, list):
        sys.exit("예상과 다른 응답이에요: 목록이 아님")
    runs = to_runs(acts)
    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"start": START, "runs": runs}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"러닝 {len(runs)}개 저장 (전체 활동 {len(acts)}개 중, {START}부터)")


if __name__ == "__main__":
    main()
