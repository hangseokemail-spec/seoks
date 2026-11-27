"""선생님이 알려 준 웹 지표 값을 manual.json에 넣고 푸시한다 → keys-work가 저절로 점수를 다시 계산(recalc).
선생님 지시(2026-11-28): "만에 하나 못 찾은 지표가 있으면 바로 나한테 알리고.. 값주면 바로 반영하면 되니까"

  python3 scripts/put_value.py fg 2026-11-27 20
  python3 scripts/put_value.py pc 2026-11-26 0.98
  python3 scripts/put_value.py aaii 2026-11-25 37.1 45.4          (bull bear — spread는 계산)
  python3 scripts/put_value.py margin 2026-10 1448360 [yoy%]      (백만 달러)
  끝에 --src "출처" 를 붙이면 그 출처로, 없으면 "선생님 입력 (<오늘>)".
  --no-push 면 파일만 고친다.

푸시 뒤 `python3 scripts/wait_job.py <출력된 since> 420` 으로 recalc 끝을 기다리고, 해설에 그 지표를 말한 문장이 있으면
Fable에게 그 부분만 고치게 한 뒤 data/comments를 다시 올린다(DAILY.md 3단계 4).
"""
import datetime as dt, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'data', 'manual.json')
a = sys.argv[1:]
src = None
if '--src' in a:
    i = a.index('--src'); src = a[i + 1]; del a[i:i + 2]
push = '--no-push' not in a
a = [x for x in a if x != '--no-push']
if len(a) < 3:
    sys.exit(__doc__)
key, when, vals = a[0], a[1], a[2:]
today = (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(hours=9)).date().isoformat()
src = src or f'선생님 입력 ({today})'


def num(x, lo, hi, name):
    v = float(x)
    if not lo <= v <= hi:
        sys.exit(f'{name} {v}이(가) 상식 범위({lo}~{hi})를 벗어남 — 확인 필요')
    return int(v) if v == int(v) else v


if key == 'fg':
    rec = {'date': when, 'value': num(vals[0], 0, 100, '공포탐욕'), 'src': src}
elif key == 'pc':
    rec = {'date': when, 'value': num(vals[0], 0.2, 3, '풋콜'), 'src': src}
elif key == 'aaii':
    b, r = float(num(vals[0], 0, 100, 'Bull')), float(num(vals[1], 0, 100, 'Bear'))
    rec = {'date': when, 'bull': b, 'bear': r, 'spread': round(b - r, 1), 'src': src}
elif key == 'margin':
    rec = {'month': when, 'value': num(vals[0], 3e5, 5e6, '신용융자(백만 달러)'), 'src': src}
    if len(vals) > 1:
        rec['yoy'] = float(vals[1])
else:
    sys.exit('지표는 fg · pc · aaii · margin 중 하나')

m = json.load(open(P, encoding='utf-8'))
k = 'month' if key == 'margin' else 'date'
rows = [r for r in m[key] if r.get(k) != when] + [rec]
m[key] = sorted(rows, key=lambda r: r[k])
json.dump(m, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(P, 'a').write('\n')
print('넣음:', json.dumps(rec, ensure_ascii=False))
if not push:
    sys.exit(0)
since = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).strftime('%Y-%m-%dT%H:%M:%SZ')
g = ['git', '-C', ROOT, '-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com']
subprocess.run(g + ['add', 'data/manual.json'], check=True)
subprocess.run(g + ['commit', '-qm', f'웹 지표 {key} {when} (선생님 입력)'], check=True)
for _ in range(3):
    subprocess.run(['git', '-C', ROOT, 'pull', '-q', '--rebase'])
    if subprocess.run(['git', '-C', ROOT, '-c', 'push.negotiate=true', 'push', '-q']).returncode == 0:
        print(json.dumps({'푸시': True, 'since': since, '다음': f'python3 scripts/wait_job.py {since} 420'}, ensure_ascii=False))
        sys.exit(0)
sys.exit('푸시 실패')
