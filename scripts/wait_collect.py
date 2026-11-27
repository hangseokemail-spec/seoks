"""아침 해설 작업이 매일 수집(keys-work auto)을 깨우고 결과를 기다린다(통합 계획 W-H-1, 2026-11-28 고침).
  python3 scripts/wait_collect.py kick        → 그날 현황판이 아직 없으면 .github/triggers/auto 를 푸시해 곧바로 수집을 깨운다(한 줄 출력).
                                                auto는 이미 받았으면 건너뛰고, 마감 5분 뒤까지 스스로 기다리므로 일찍 보내도 된다.
  python3 scripts/wait_collect.py [최대 초=600] → 30초마다 조용히 git pull 해서 그날 미국 날짜의 현황판과 latest.json 날짜를 확인, 끝나면 한 줄.
GitHub 시간 예약은 몇 시간 늦을 때가 있어(11/27·11/28) 예약만 기다리지 않는다 — 시작하자마자 kick."""
import datetime as dt, json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KICK = len(sys.argv) > 1 and sys.argv[1] == 'kick'
limit = int(sys.argv[1]) if len(sys.argv) > 1 and not KICK else 600
us = ((dt.datetime.utcnow() + dt.timedelta(hours=9)).date() - dt.timedelta(days=1)).isoformat()


def read(rel):
    try:
        return json.load(open(os.path.join(ROOT, rel), encoding='utf-8'))
    except Exception:
        return {}


def ready_now():
    latest = read('data/latest.json').get('date')
    return latest == us and os.path.exists(os.path.join(ROOT, 'data', 'board', f'{us}.json'))


if KICK:
    subprocess.run(['git', '-C', ROOT, 'pull', '-q', '--rebase'], capture_output=True)
    if ready_now():
        print(json.dumps({'kick': False, '이유': '이미 수집됨', 'us_date': us}, ensure_ascii=False))
        sys.exit(0)
    t = dt.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    open(os.path.join(ROOT, '.github', 'triggers', 'auto'), 'w').write(f'auto {t}\n')
    g = ['git', '-C', ROOT, '-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com']
    subprocess.run(g + ['add', '.github/triggers/auto'], capture_output=True)
    subprocess.run(g + ['commit', '-qm', f'수집 깨우기 {us}'], capture_output=True)
    ok = False
    for _ in range(3):
        subprocess.run(['git', '-C', ROOT, 'pull', '-q', '--rebase'], capture_output=True)
        if subprocess.run(['git', '-C', ROOT, '-c', 'push.negotiate=true', 'push', '-q'], capture_output=True).returncode == 0:
            ok = True
            break
        time.sleep(3)
    print(json.dumps({'kick': ok, 'us_date': us, '보낸_시각': t}, ensure_ascii=False))
    sys.exit(0 if ok else 1)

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
