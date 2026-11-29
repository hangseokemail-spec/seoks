"""토스증권·한국투자증권 자료 그림자 기록(1단계 — 기록만, 점수·가중치·화면에 쓰지 않는다).
허브 공지(core/signal/seoks 2026-11-29 17:35, core/toss/PLAN.md 4절·8절): 토스·한투는 직접 부르지 않고 허브 core/toss/read.py로만 읽는다.

  python3 scripts/toss_shadow.py          → data/shadow/toss_kis.jsonl 에 미국 거래일 한 줄(같은 날이면 바꿔 씀), 마지막 줄 JSON 출력

기록하는 것(계산 결과만 — 원자료는 다시 올리지 않는다, 출처 표기 "토스증권"·"한국투자증권")
  fx        원/달러 교차 확인: 토스 fx vs 야후 KRW=X(data/db/usdkrw.json 마지막 값), 0.5% 넘게 다르면 off=true
  breadth   순 신고가(한투 us_breadth): 거래소별 신고가−신저가, 한 거래소라도 100(한도)이면 net=null·capped=true
  ant_us    개미 온도계(토스 us_rank): 토스 고객 거래대금 상위 20 중 레버리지·인버스 ETF 대금 비중, 강세 대 약세 레버리지 대금 비,
            시장 전체 상위 20과 겹친 수
  ant_kr    개미 온도계(국내, 한투 kr_funds): 신용융자 ÷ 고객예탁금, 신용융자 20거래일 변화율
없으면(read.py·파일 없음, 묵음) 그 칸은 null — 수집·발행을 절대 막지 않는다(언제나 종료 코드 0).
2단계(그림자 팩터 심사)는 지휘 본부의 공통 지표(signals.json) 편지 뒤, WEIGHTS.md 규칙대로.
"""
import datetime as dt, json, os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
KST = dt.timezone(dt.timedelta(hours=9))
OUT = os.path.join(ROOT, 'data', 'shadow', 'toss_kis.jsonl')
BULL = {'SOXL', 'TQQQ', 'NVDL', 'TSLL', 'UPRO', 'SPXL', 'TECL', 'FNGU', 'LABU', 'CONL', 'MSTU', 'NVDU', 'TNA', 'UDOW',
        'BITX', 'ETHU', 'AMDL', 'PLTU', 'GGLL', 'AAPU', 'METU', 'MSFU', 'AMZU', 'TSLR', 'MSTX', 'NUGT', 'YINN', 'SSO', 'QLD'}
BEAR = {'SOXS', 'SQQQ', 'TSLQ', 'TSLS', 'NVDD', 'SPXU', 'SPXS', 'SDOW', 'TZA', 'FNGD', 'LABD', 'MSTZ', 'TECS', 'SH',
        'PSQ', 'SDS', 'QID', 'UVXY', 'SVXY', 'VIXY', 'DUST', 'YANG', 'CONI', 'NVD'}


def hub():
    for p in (os.environ.get('RUNNER_HUB'), os.path.join(ROOT, '..', 'hangseokemail-spec.github.io'),
              os.path.join(ROOT, '..', 'hub')):
        if p and os.path.exists(os.path.join(p, 'core', 'toss', 'read.py')):
            return p
    return None


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def fx_check(load):
    d = load('fx', max_age_h=20)
    rate = num(((d or {}).get('data') or {}).get('rate'))
    if rate is None:
        return None
    out = {'toss': rate, 'asof': d.get('asof_kst')}
    try:
        y = json.load(open(os.path.join(ROOT, 'data', 'db', 'usdkrw.json'), encoding='utf-8'))
        out.update({'yahoo': y['v'][-1], 'yahoo_d': y['d'][-1]})
        out['diff_pct'] = round((rate / y['v'][-1] - 1) * 100, 3)
        out['off'] = abs(out['diff_pct']) > 0.5
    except Exception:  # noqa — 야후 값이 없으면 토스 값만
        pass
    return out


def breadth(load):
    d = load('us_breadth', max_age_h=20, src='kis')
    s = ((d or {}).get('data') or {}).get('summary') or {}
    if not s:
        return None
    ex, capped = {}, False
    for k, v in s.items():
        hi, lo = v.get('new_high'), v.get('new_low')
        if hi is None or lo is None:
            continue
        capped = capped or hi >= 100 or lo >= 100
        ex[k] = {'hi': hi, 'lo': lo, 'net': hi - lo}
    net = None if capped else sum(v['net'] for v in ex.values())
    return {'date': d.get('date'), 'by_ex': ex, 'net': net, 'capped': capped}


def ant_us(load):
    d = load('us_rank', max_age_h=20)
    data = (d or {}).get('data') or {}
    toss = ((data.get('TOSS_SECURITIES_TRADING_AMOUNT/1d') or {}).get('rankings') or [])[:20]
    mkt = ((data.get('MARKET_TRADING_AMOUNT/1d') or {}).get('rankings') or [])[:20]
    if not toss:
        return None
    amt = {r['symbol']: num(r.get('tradingAmount')) or 0 for r in toss}
    tot = sum(amt.values()) or 1
    bull = sum(v for s, v in amt.items() if s in BULL)
    bear = sum(v for s, v in amt.items() if s in BEAR)
    return {'date': d.get('date'), 'lev_share': round((bull + bear) / tot, 4),
            'bull_bear': round(bull / bear, 3) if bear else None,
            'overlap_mkt20': len(set(amt) & {r['symbol'] for r in mkt}) if mkt else None}


def ant_kr(load):
    d = load('kr_funds', max_age_h=96, src='kis')
    rows = [r for r in ((d or {}).get('data') or []) if num(r.get('cust_dpmn_amt')) and num(r.get('crdt_loan_rmnd'))]
    if not rows:
        return None
    rows.sort(key=lambda r: r.get('bsop_date', ''), reverse=True)
    a = rows[0]
    out = {'date': a.get('bsop_date'), 'credit_to_deposit': round(num(a['crdt_loan_rmnd']) / num(a['cust_dpmn_amt']), 4)}
    if len(rows) > 20:
        out['credit_chg20_pct'] = round((num(a['crdt_loan_rmnd']) / num(rows[20]['crdt_loan_rmnd']) - 1) * 100, 2)
    return out


def main():
    rec = {'at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST'), 'src': '토스증권·한국투자증권(허브 core/toss/read.py)'}
    h = hub()
    if not h:
        rec['skip'] = 'read.py 없음'
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    sys.path.insert(0, os.path.join(h, 'core', 'toss'))
    try:
        from read import load
    except Exception as e:  # noqa
        rec['skip'] = f'read.py 못 읽음: {type(e).__name__}'
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    for k, f in (('fx', fx_check), ('breadth', breadth), ('ant_us', ant_us), ('ant_kr', ant_kr)):
        try:
            rec[k] = f(load)
        except Exception as e:  # noqa — 한 칸이 깨져도 나머지는 기록
            rec[k] = {'error': type(e).__name__}
    if not any(rec.get(k) for k in ('fx', 'breadth', 'ant_us', 'ant_kr')):
        rec['skip'] = '토스·한투 자료 없음(원래 원천 그대로)'
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    # 미국 거래일: us_rank·us_breadth 날짜, 없으면 한국 날짜 - 1일
    day = ((rec.get('ant_us') or {}).get('date') or (rec.get('breadth') or {}).get('date')
           or (dt.datetime.now(KST).date() - dt.timedelta(days=1)).isoformat())
    rec = {'us_date': day, **rec}
    lines = []
    if os.path.exists(OUT):
        lines = [l for l in open(OUT, encoding='utf-8').read().splitlines() if l.strip()]
    keep = []
    for l in lines:
        try:
            old = json.loads(l)
        except ValueError:
            continue
        if old.get('us_date') != day:
            keep.append(l)
        elif {k: v for k, v in old.items() if k != 'at'} == {k: v for k, v in rec.items() if k != 'at'}:
            print(json.dumps({'same': day}, ensure_ascii=False))   # 바뀐 것이 없으면 쓰지 않는다(커밋 줄이기)
            return 0
    keep.append(json.dumps(rec, ensure_ascii=False))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write('\n'.join(keep[-400:]) + '\n')
    print(json.dumps(rec, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:  # noqa — 무슨 일이 있어도 수집을 막지 않는다
        print(json.dumps({'error': type(e).__name__}, ensure_ascii=False))
        sys.exit(0)
