"""keys-work 작업 하나가 끝날 때까지 한 번의 명령으로 기다린다 — 깃허브 작업과 서버 실행기 둘 다 본다.
  python3 scripts/wait_job.py <맡긴 시각 UTC ISO> [최대 초=420]
① 깃허브: 맡긴 시각 뒤에 시작된 keys-work.yml 작업이 끝났나(사이트 배포 작업과 헷갈리지 않게 keys-work만).
② 서버(12/19 허브 O-hq-편지묶음-1219 ⑤ — 편지 20261217-0635: 서버에서 돈 recalc·notify를 '아직 시작 안 됨'으로 420초씩 기다리던 것):
   15초마다 `git pull -q` 뒤 data/runs/collect_last.json `finished`·data/notify/result.json `sent`(KST)가 맡긴 시각 뒤인가.
15초마다 조용히 확인하고, 끝나면 한 줄만 출력한다."""
import datetime as dt
import json
import os
import subprocess
import sys
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
KST = dt.timezone(dt.timedelta(hours=9))
since, limit = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 420


def _utc(s):
    try:
        t = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def _kst(s):
    try:
        return dt.datetime.strptime(str(s)[:19], '%Y-%m-%d %H:%M:%S').replace(tzinfo=KST)
    except ValueError:
        return None


S = _utc(since)


def server_done():
    """서버 실행기가 맡긴 시각 뒤에 recalc(collect)·알림을 끝냈으면 그 설명, 아니면 None."""
    subprocess.run(['git', 'pull', '-q', '--rebase', '--autostash'], cwd=ROOT, capture_output=True, text=True)
    out = []
    for rel, key, what in (('data/runs/collect_last.json', 'finished', '서버 수집·재계산'), ('data/notify/result.json', 'sent', '서버 알림')):
        try:
            d = json.load(open(os.path.join(ROOT, rel), encoding='utf-8'))
        except (OSError, ValueError):
            continue
        t = _kst(d.get(key))
        if S and t and t >= S:
            rc = d.get('collect_rc', d.get('status'))
            out.append(f'{what} {d.get(key)}' + (f' (rc {rc})' if rc is not None else ''))
    return ' · '.join(out) or None


t0 = time.time()
while True:
    r = subprocess.run(['gh', 'run', 'list', '-R', 'hangseokemail-spec/seoks', '-w', 'keys-work.yml', '-L', '5',
                        '--json', 'status,conclusion,createdAt,displayTitle,databaseId'], capture_output=True, text=True)
    try:
        runs = [x for x in json.loads(r.stdout or '[]') if x['createdAt'] >= since]
    except ValueError:
        runs = []
    done = [x for x in runs if x['status'] == 'completed']
    if done:
        x = done[-1]
        print(json.dumps({'끝남': True, '결과': x['conclusion'], '작업': x['displayTitle'][:40], '기다린_초': round(time.time() - t0)}, ensure_ascii=False))
        break
    sv = server_done()
    if sv:
        print(json.dumps({'끝남': True, '결과': '서버', '작업': sv[:80], '기다린_초': round(time.time() - t0)}, ensure_ascii=False))
        break
    if time.time() - t0 > limit:
        print(json.dumps({'끝남': False, '상태': runs[0]['status'] if runs else '아직 시작 안 됨(깃허브·서버 둘 다)', '기다린_초': round(time.time() - t0)}, ensure_ascii=False))
        break
    time.sleep(15)
