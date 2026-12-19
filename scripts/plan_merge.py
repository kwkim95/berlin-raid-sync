#!/usr/bin/env python3
"""runs.json(가민)과 레이드 db의 runs 문서를 비교해 db_write에 넣을 ops를 만든다.

사용: python plan.py <runs.json> <db_runs 파일>
- db_runs 파일: db_list 결과. JSON 배열이나 한 줄에 하나씩인 JSON 모두 받는다.
  각 항목은 {"id", "data", "version"}.
출력(JSON): {"ops": [...], "added": n, "removed": n, "total": n, "merged": n, "skipped_removals": n}

규칙 (HANDOFF.md 그대로)
- 가민 문서 id는 runs/g_<iid>. 몇 번 돌려도 중복 없음.
- 같은 날짜의 수동 기록(src 없음)과 거리 차이가 0.5km 이하 또는 10% 이내면
  수동 기록을 지우고 메모를 가민 기록으로 옮긴다.
- runs.json에서 사라진 g_ 문서(시작일 이후)는 지운다.
  단, 한 번에 3개 넘게 지워야 하면 이상한 응답일 수 있으니 지우지 않는다.
"""
import json
import sys

MAX_REMOVE = 3


def load_db(path):
    raw = open(path, encoding="utf-8").read().strip()
    if not raw:
        return []
    try:
        v = json.loads(raw)
        items = v if isinstance(v, list) else v.get("documents") or v.get("docs") or [v]
    except json.JSONDecodeError:
        items = [json.loads(line) for line in raw.splitlines() if line.strip().startswith("{")]
    out = []
    for d in items:
        if not isinstance(d, dict) or "id" not in d:
            continue
        out.append({"id": str(d["id"]).split("/")[-1], "data": d.get("data") or {}, "version": d.get("version")})
    return out


def close(a, b):
    a, b = float(a or 0), float(b or 0)
    return abs(a - b) <= 0.5 or abs(a - b) <= 0.1 * max(a, b)


def plan(runs_doc, docs):
    start = runs_doc.get("start") or "0000-00-00"
    runs = runs_doc.get("runs")
    if not isinstance(runs, list):
        raise SystemExit("runs.json 형식이 이상해요: runs 목록이 없음")
    by_id = {d["id"]: d for d in docs}
    manual = [d for d in docs if not d["data"].get("src") and not d["id"].startswith("g_")]
    used_manual = set()
    ops, added, merged = [], 0, 0

    for r in runs:
        gid = "g_" + str(r["iid"])
        cur = by_id.get(gid)
        memo = (cur["data"].get("memo") if cur else "") or ""
        match = None
        if not cur:
            for m in manual:
                if m["id"] in used_manual or m["data"].get("date") != r["date"]:
                    continue
                if close(m["data"].get("km"), r["km"]):
                    match = m
                    break
        if match:
            used_manual.add(match["id"])
            memo = match["data"].get("memo") or ""
            ops.append({"op": "delete", "path": "runs/" + match["id"], "ifVersion": match["version"]})
            merged += 1
        data = {"date": r["date"], "km": r["km"], "sec": r.get("sec"), "memo": memo,
                "at": r.get("at") or r["date"], "src": "garmin", "iid": str(r["iid"])}
        if cur:
            if any(cur["data"].get(k) != v for k, v in data.items()):
                ops.append({"op": "set", "path": "runs/" + gid, "data": data, "ifVersion": cur["version"]})
        else:
            ops.append({"op": "set", "path": "runs/" + gid, "data": data})
            added += 1

    keep = {"g_" + str(r["iid"]) for r in runs}
    gone = [d for d in docs if d["id"].startswith("g_") and d["id"] not in keep
            and str(d["data"].get("date", "")) >= start]
    skipped = 0
    if len(gone) > MAX_REMOVE:
        skipped, gone = len(gone), []
    for d in gone:
        ops.append({"op": "delete", "path": "runs/" + d["id"], "ifVersion": d["version"]})

    total = len([d for d in docs if d["id"].startswith("g_")]) + added - len(gone)
    return {"ops": ops, "added": added, "removed": len(gone), "total": total,
            "merged": merged, "skipped_removals": skipped}


if __name__ == "__main__":
    runs_doc = json.load(open(sys.argv[1], encoding="utf-8"))
    print(json.dumps(plan(runs_doc, load_db(sys.argv[2])), ensure_ascii=False, indent=1))
