# berlin-raid-sync

가민 → intervals.icu → 이 저장소 → (Claude 예약 작업) → 베를린 레이드 페이지

- `scripts/fetch_runs.py`: intervals.icu에서 2026-12-01 이후 러닝만 받아 `data/runs.json`으로 저장. 표준 라이브러리만 사용.
- `.github/workflows/sync.yml`: 3시간마다 실행, 바뀐 게 있을 때만 커밋. Actions 탭에서 수동 실행 가능.
- Claude 예약 작업이 하루 2번 `data/runs.json`을 읽어 레이드 페이지 기록에 반영.

## 비밀값

- `INTERVALS_API_KEY`: 저장소 Settings → Secrets and variables → Actions에만 둔다. 코드·문서·채팅에 넣지 않는다.
- 키가 틀리면 워크플로가 실패하고 GitHub가 메일로 알려 준다.

## runs.json 형식

```json
{"start": "2026-12-01", "runs": [{"iid": "i123", "date": "2026-12-20", "at": "2026-12-20T07:12:00", "km": 7.03, "sec": 2700, "type": "Run"}]}
```

- `iid`: intervals.icu 활동 id. 레이드 쪽 문서 id는 `g_<iid>`로 고정해서 몇 번을 돌려도 중복되지 않는다.
- `at`: 시작 시각(현지). 레이드 기록 정렬에 쓴다.
- `sec`: 이동 시간(초). 없으면 null.
- 시작일을 바꾸려면 워크플로 env에 `RAID_START`를 넣는다.

## 로컬에서 시험

```bash
INTERVALS_API_KEY=... python3 scripts/fetch_runs.py   # .env에 두고 불러올 것, 커밋 금지
```
