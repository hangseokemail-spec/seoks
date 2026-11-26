"""아침 해설 작업이 시간 예약 수집(keys-work auto, 06:02·예비 07:00 KST)의 결과를 기다린다(통합 계획 W-H-1).
  python3 scripts/wait_collect.py [최대 초=900]
30초마다 조용히 git pull 해서 그날 미국 날짜의 현황판(data/board/<us>.json)과 latest.json 날짜를 확인하고, 끝나면 한 줄만 출력한다.
해설 작업은 수집 신호를 보내지 않는다 — 결과만 읽는다(DAILY.md 2단계)."""
import datetime as dt, json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
limit = int(sys.argv[1]) if len(sys.argv) > 1 else 900
us = ((dt.datetime.utcnow() + dt.timedelta(hours=9)).date() - dt.timedelta(days=1)).isoformat()


def read(rel):
    try:
        return json.load(open(os.path.join(ROOT, rel), encoding='utf-8'))
    except Exception:
        return {}


t0 = time.time()
while True:
    subprocess.run(['git', '-C', ROOT, 'pull', '-q', '--rebase'], capture_output=True)
    latest, auto = read('data/latest.json').get('date'), read('data/runs/auto_last.json')
    ready = latest == us and os.path.exists(os.path.join(ROOT, 'data', 'board', f'{us}.json'))
    skipped = auto.get('us_date') == us and str(auto.get('reason', '')).startswith('미국 휴장')
    if ready or skipped or time.time() - t0 > limit:
        last = read('data/runs/collect_last.json')
        print(json.dumps({'끝남': ready or skipped, 'us_date': us, '현황판': ready, '휴장': skipped, 'latest': latest,
                          '수집_결과': last.get('result'), '수집_시작': last.get('started'), '예약_수집': {k: auto.get(k) for k in ('slot', 'action', 'reason', 'ok', 'finished')},
                          '기다린_초': round(time.time() - t0)}, ensure_ascii=False))
        break
    time.sleep(30)
