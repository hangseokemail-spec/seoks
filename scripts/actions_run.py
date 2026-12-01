"""GitHub 작업(Actions)에서 열쇠(비밀값)가 필요한 일만 한다. 열쇠는 GitHub 비밀값 FINVIZ_AUTH·FRED_KEY·ONESIGNAL_KEY.
  python scripts/actions_run.py collect [--no-board|--force-board]  → collect.py (+ 전체 수집이면 analyze.py), 결과 data/runs/collect_last.json
  python scripts/actions_run.py notify                              → data/notify/latest.json 내용으로 OneSignal 알림, 결과 data/notify/result.json
  python scripts/actions_run.py check                               → 열쇠 3개가 맞는지만 확인(알림은 보내지 않음), 결과 data/runs/keys_check.json
  python scripts/actions_run.py factors                             → 새 팩터 원자료(FRED)와 장기 지수 받기, 결과 data/runs/factors_last.json
  python scripts/actions_run.py auto [예약|신호]                    → 매일 수집(통합 계획 W-H-1, Claude 없이). 미국 휴장·이미 수집됨이면 건너뜀,
                                                                       결과 data/runs/auto_last.json (+ collect_last.json)
  python scripts/actions_run.py recalc                              → data/manual.json(웹 지표)이 바뀌어 푸시되면 collect.py --no-board로 점수만 다시 계산
결과 파일·로그에는 열쇠를 절대 남기지 않는다(공개 저장소)."""
import datetime as dt, json, os, re, subprocess, sys, urllib.request, urllib.error

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
KEYS = [os.environ.get(k, '').strip() for k in ('FINVIZ_AUTH', 'FRED_KEY', 'ONESIGNAL_KEY')]
APP_ID = 'c323691f-5bf6-4942-aac1-fd6254f1b0c0'
KST = dt.timezone(dt.timedelta(hours=9))


def scrub(s):
    s = str(s)
    for k in KEYS:
        if k:
            s = s.replace(k, '***')
    return re.sub(r"(auth|api_key)=[^&'\" ]+", r"\1=***", s)


def save(rel, obj):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def now():
    return dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M:%S KST')


def run(args):
    r = subprocess.run([sys.executable] + args, cwd=ROOT, capture_output=True, text=True)
    out = scrub(r.stdout + ('\n' + r.stderr if r.stderr else ''))
    print(out)
    return r.returncode, out


def last_json(text):
    for line in reversed(text.strip().splitlines()):
        line = line.strip()
        if line.startswith('{') and line.endswith('}'):
            try:
                return json.loads(line)
            except ValueError:
                pass
    return None


def collect(extra):
    started = now()
    # 새 팩터(watch·active) 원자료를 먼저 새로 받는다 — 실패해도 수집은 계속
    rcf, outf = run(['scripts/factors.py', 'fetch', '--no-long'])
    rc, out = run(['scripts/collect.py'] + extra)
    res = {'started': started, 'args': extra, 'collect_rc': rc, 'result': last_json(out), 'factors': last_json(outf),
           'log_tail': out.strip().splitlines()[-25:]}
    if rc == 0 and '--no-board' not in extra:
        rc2, out2 = run(['scripts/analyze.py'])
        res.update({'analyze_rc': rc2, 'analyze_tail': out2.strip().splitlines()[-8:]})
    res['finished'] = now()
    save('data/runs/collect_last.json', res)
    return rc


def late_refresh(us, bpath):
    """숫자판이 VIX 최종값 시각(16:15 ET + 2분) 전에 만들어졌고 지금은 그 뒤면 True(그날 한 번만 — 다시 만들면 generated가 그 뒤가 된다)."""
    from zoneinfo import ZoneInfo
    ny = ZoneInfo('America/New_York')
    fin = dt.datetime.combine(us, dt.time(16, 17), tzinfo=ny)
    if dt.datetime.now(dt.timezone.utc) < fin:
        return False
    try:
        g = json.load(open(bpath, encoding='utf-8')).get('generated', '')
        made = dt.datetime.strptime(g[:16], '%Y-%m-%d %H:%M').replace(tzinfo=KST)
    except Exception:
        return False
    return made < fin and dt.datetime.now(dt.timezone.utc) - fin < dt.timedelta(hours=2)


def auto(extra):
    """시간 예약 수집(화~토 06:02 KST, 예비 07:00 KST). Claude 예약이 한도에 걸려도 숫자는 갱신되게 한다(core/PLAN.md 3-1절).
    - 미국 날짜(us) = 한국 날짜 - 1일. 미국 휴장이면 아무것도 하지 않는다.
    - 그날 현황판(data/board/<us>.json)과 latest.json 날짜가 이미 us이면 건너뛴다(예비 실행이 두 번 받지 않게, finviz 아낌).
    - 마감 직후 값이 굳도록 마감 5분 뒤까지 기다린다(겨울엔 06:02 KST = 16:02 ET).
    - 지수·finviz 날짜가 아직 us가 아니면 4분 쉬고 다시(최대 3번). 그래도 안 되면 07:00 예비 실행이 다시 한다."""
    import time
    from zoneinfo import ZoneInfo
    import usday
    slot = extra[0] if extra else ''
    res = {'started': now(), 'slot': slot}
    kst_now = dt.datetime.now(KST)
    us = kst_now.date() - dt.timedelta(days=1)
    res['us_date'] = us.isoformat()
    res['calendar'] = usday.CAL_NOTE
    bpath = os.path.join(ROOT, 'data', 'board', f'{us}.json')

    def have():
        try:
            latest = json.load(open(os.path.join(ROOT, 'data', 'latest.json'), encoding='utf-8')).get('date')
        except Exception:
            latest = None
        return os.path.exists(bpath) and latest == us.isoformat()

    if not usday.is_trading(us):
        res.update({'action': 'skip', 'reason': f'미국 휴장({usday.holiday_name(us) or "주말"})'})
    elif have() and late_refresh(us, bpath):
        # O-hq-12월2일준비 ③(12/1 숫자판 VIX 21.82·10년물 4.85 — 06:05 숫자판이 VIX 최종값(16:15 ET)·FRED 공개 전):
        # 최종값 시각 뒤 첫 회차(06:20)가 숫자판을 한 번 다시 만든다. 06:28:30 숫자판 푸시 전에 끝난다(1~2분).
        rc = collect(['--force-board'])
        res.update({'action': 'refresh', 'reason': 'VIX 최종값(16:15 ET) 뒤 숫자판 다시 만들기', 'rc': rc, 'ok': rc == 0 and have()})
        run(['scripts/toss_shadow.py'])
    elif have():
        print(json.dumps({'action': 'skip', 'reason': '이미 수집됨', 'us_date': us.isoformat(), 'slot': slot}, ensure_ascii=False))
        run(['scripts/toss_shadow.py'])   # 토스(06:20)·한투(06:25)는 첫 수집 뒤에 오므로 뒤 회차에서도 그림자 기록(바뀐 것 없으면 안 씀)
        return 0   # 여러 번 거는 예약이 매번 커밋하지 않게 기록을 남기지 않는다
    else:
        ny = ZoneInfo('America/New_York')
        close = dt.datetime.combine(us, usday.close_time(us), tzinfo=ny) + dt.timedelta(minutes=5)
        wait = (close - dt.datetime.now(dt.timezone.utc)).total_seconds()
        if 0 < wait < 1800:
            print(f'마감 5분 뒤까지 {int(wait)}초 기다림')
            time.sleep(wait)
        tries = []
        for k in range(3):
            rc = collect([])
            got = json.load(open(os.path.join(ROOT, 'data', 'runs', 'collect_last.json'), encoding='utf-8')).get('result') or {}
            tries.append({'rc': rc, 'date': got.get('date'), 'board': os.path.exists(bpath)})
            if have():
                break
            if k < 2:
                time.sleep(240)
        res.update({'action': 'collect', 'tries': tries, 'ok': have()})
        run(['scripts/toss_shadow.py'])   # 토스·한투 그림자 기록 — 기록만, 실패해도 수집 결과와 무관(scripts/toss_shadow.py)
    res['finished'] = now()
    save('data/runs/auto_last.json', res)
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res.get('action') == 'skip' or res.get('ok') else 1


def onesignal(body):
    req = urllib.request.Request('https://api.onesignal.com/notifications?c=push', data=json.dumps(body).encode(),
                                 headers={'Authorization': f'Key {KEYS[2]}', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b'{}')
        except ValueError:
            return e.code, {}


def notify():
    msg = json.load(open(os.path.join(ROOT, 'data', 'notify', 'latest.json'), encoding='utf-8'))
    body = {'app_id': APP_ID, 'target_channel': 'push', 'included_segments': ['Total Subscriptions'],
            'headings': {'en': msg['heading'], 'ko': msg['heading']}, 'contents': {'en': msg['contents'], 'ko': msg['contents']},
            'url': msg.get('url') or 'https://seoks.app/seoks/'}
    code, resp = onesignal(body)
    save('data/notify/result.json', {'sent': now(), 'for': msg.get('date'), 'status': code,
                                      'id': resp.get('id'), 'errors': scrub(resp.get('errors')) if resp.get('errors') else None})
    print('알림', code, scrub(resp.get('errors') or 'ok'))
    return 0


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30) as r:
            return r.status, r.read(400).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, ''
    except Exception as e:
        return 0, scrub(e)[:120]


def factors(extra):
    """새 팩터 후보·사용 중 팩터의 원자료(FRED)와 장기 지수를 받는다."""
    started = now()
    rc, out = run(['scripts/factors.py', 'fetch'] + [x for x in extra if not x.startswith('--')])
    save('data/runs/factors_last.json', {'started': started, 'rc': rc, 'result': last_json(out), 'log_tail': out.strip().splitlines()[-15:], 'finished': now()})
    return rc


def check():
    res = {'checked': now()}
    s, body = get(f'https://elite.finviz.com/quote_export.ashx?t=SPY&p=d&auth={KEYS[0]}')   # collect.py와 같은 주소
    res['FINVIZ_AUTH'] = 'ok' if s == 200 and ('Date' in body or 'Close' in body) else f'실패 {s}' if KEYS[0] else '없음'
    s, body = get(f'https://api.stlouisfed.org/fred/series/observations?series_id=DGS10&file_type=json&limit=1&api_key={KEYS[1]}')
    res['FRED_KEY'] = 'ok' if s == 200 and 'observations' in body else f'실패 {s}' if KEYS[1] else '없음'
    if KEYS[2]:   # 아무에게도 가지 않는 대상(없는 사용자)으로 보내 열쇠만 확인한다
        code, resp = onesignal({'app_id': APP_ID, 'target_channel': 'push', 'include_aliases': {'external_id': ['seoks-key-check-nobody']},
                                'contents': {'en': 'key check'}})
        res['ONESIGNAL_KEY'] = ('실패(열쇠 거부)' if code in (401, 403) else 'ok') + f' ({code})'
        res['onesignal_reply'] = scrub(resp.get('errors') or resp)[:300]
        res['onesignal_key_shape'] = {'length': len(KEYS[2]), 'starts_os_v2': KEYS[2].startswith('os_v2_'),
                                      'has_space_or_newline': any(c.isspace() for c in KEYS[2])}
    else:
        res['ONESIGNAL_KEY'] = '없음'
    save('data/runs/keys_check.json', res)
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'collect'
    sys.exit({'collect': lambda: collect(sys.argv[2:]), 'notify': notify, 'check': check, 'factors': lambda: factors(sys.argv[2:]),
              'auto': lambda: auto(sys.argv[2:]), 'recalc': lambda: collect(['--no-board'])}[what]())
