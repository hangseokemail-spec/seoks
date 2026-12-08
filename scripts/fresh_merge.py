"""수치 레이어 ① 서버 받기 → manual.json 바로 쓰기 (2026-12-09 석스님 "공포탐욕 새벽 6시 13분에 제미나이가 정기보고 해..그거 적용해..
왜 주는걸 못 써먹어..제대로 코드화해" · "수치 받는 방식을 레이어로 … 무조건 최신 데이터를 채우고 내보내").

전에는 서버 gemini-sheet-sync가 허브 풀(core/series/us_sentiment.json)만 채우고, seoks에는 '다음 수집 때' 메모리 안에서만 합쳤다.
그래서 06:12 동기화가 06:13 제미나이 보고보다 먼저 돌거나 줄에 밀리면, 그날 아침 판은 전날 값으로 나갔다(12/9 공포탐욕 12/8=32 놓침).
이제 풀에 새 날짜가 생기면 서버 작업 seoks-fresh-merge(gemini-sheet-sync가 바꿨을 때 바로 뒤)가 이 스크립트로
data/manual.json에 **새 날짜만** 더해 커밋한다 → keys-work-signal이 manual.json 변경을 보고 점수를 다시 계산(recalc).

규칙: 손 입력(이미 있는 날짜)은 덮지 않는다 — 같은 날 값이 다르면 기록에 경고만. 지난 날짜도 새로 끼워 넣지 않는다(손 입력 마지막보다 새 것만).
결과 기록: data/runs/fresh_merge.json. 토큰 0.

  python3 scripts/fresh_merge.py [--dry]
"""
import copy, datetime as dt, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import flowpool as POOL  # noqa: E402

MAN = os.path.join(ROOT, 'data', 'manual.json')
OUT = os.path.join(ROOT, 'data', 'runs', 'fresh_merge.json')
KST = dt.timezone(dt.timedelta(hours=9))
KEYS = {'fg': 'date', 'pc': 'date', 'aaii': 'date', 'margin': 'month'}


def main():
    dry = '--dry' in sys.argv
    with open(MAN, encoding='utf-8') as f:
        man = json.load(f)
    merged = POOL.merge_manual(copy.deepcopy(man))
    added, warn = {}, list(POOL.LOG.get('_warn') or [])
    for k, dk in KEYS.items():
        old = man.get(k) or []
        have = {i.get(dk) for i in old}
        top = max(have - {None}) if have - {None} else ''
        new = [i for i in (merged.get(k) or []) if i.get(dk) and i[dk] not in have and i[dk] > top]
        if new:
            man[k] = sorted(old + new, key=lambda i: i[dk])
            added[k] = [{dk: i[dk], 'value': i.get('value', i.get('spread')), 'src': i.get('src')} for i in new]
    rep = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'added': added, 'warn': warn[:20],
           'err': POOL.LOG.get('_err') or [], 'last': {k: ((man.get(k) or [{}])[-1].get(KEYS[k])) for k in KEYS}}
    print(json.dumps(rep, ensure_ascii=False))
    if dry:
        return 0
    if added:
        tmp = MAN + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(man, f, ensure_ascii=False, indent=1)
        os.replace(tmp, MAN)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
