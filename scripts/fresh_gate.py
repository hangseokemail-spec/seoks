"""수치 레이어 관문 — 아침 판을 내보내기 전에 '최신 수치가 다 찼나'를 본다
(2026-12-09 석스님 "수치 받는 방식을 레이어로 만들어두고 이거 이 시간까지 안들어오면 다음..이런식으로 해서 무조건 최신 데이터를 채우고
일간지든 주간지든 내보내..시간에 쫓겨서 과거 데이터 내보내지 말고..그걸 봐야 할 이유가 없어"). 규칙 원본: 허브 core/data/FRESH.md.

  python3 scripts/fresh_gate.py            # 지금 시각 기준 관문 판정 + 지표마다 지금 써야 할 레이어
  python3 scripts/fresh_gate.py --at 06:22 # 시각을 바꿔 시험

출력 gate:
  ok     — 오늘 있어야 할 수치(usday.py due)가 모두 있음 → 숫자판·해석을 내보낸다.
  hold   — 빠진 수치가 있고 마지막 시각(FINAL) 전 → 내보내지 않고 `layers_now`의 레이어를 차례로 돌린다.
  final  — FINAL이 지나도 못 채움(원천이 아직 발표 전 등) → 내보내되 그 지표는 '확인 중'으로만 쓰고(지난 값을 오늘 값처럼 쓰지 않음)
           선생님께 바로 알림, 들어오는 대로 수정판.
토큰 0. 레이어 표는 아래 LAYERS(허브 FRESH.md 표와 같게 고친다).
"""
import datetime as dt, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = dt.timezone(dt.timedelta(hours=9))
FINAL = '07:00'   # 풍향계 아침 판 마지막 시각 — 석스 브리프(08:30)가 읽기 전에 끝나야 함

# 지표마다 레이어: (이 시각부터, 누가, 무엇을). 앞 레이어가 그 시각까지 못 채우면 다음 레이어로.
LAYERS = {
    'fg': [
        ('06:13', '서버', '제미나이 시트 06:13 보고 → gemini-sheet-sync(--wait-today 06:26) → seoks-fresh-merge가 manual.json에 씀 → recalc 자동'),
        ('06:16', '아침 세션', '서버가 아직이면 시트를 구글 시트 연결로 직접 읽기(get_values 「수치 조사_gemini」 일별 기록, 오늘 수집일자 줄) → put_value.py'),
        ('06:20', '아침 세션', 'CNN 값을 숫자로 인용한 기사 검색(Benzinga·TokenPost·CNBC·Yahoo 등, DAILY.md 3단계 1) → put_value.py'),
        ('06:30', '아침 세션', '선생님께 바로 알림(값을 주시면 put_value.py) + 시트·기사 5분마다 다시'),
    ],
    'pc': [
        ('06:13', '서버', 'Cboe 일별 통계 원출처(macro_more.cboe) + 제미나이 시트 → 풀 → manual.json'),
        ('06:16', '아침 세션', '시트 직접 읽기(Total Put/Call·기준일) → put_value.py'),
        ('06:20', '아침 세션', 'Cboe 일별 통계 페이지·YCharts·thetrading.tools 검색 → put_value.py'),
        ('06:30', '아침 세션', '선생님께 알림 + 5분마다 다시'),
    ],
    'aaii': [
        ('06:13', '서버', '제미나이 시트 AAII 칸 → 풀 → manual.json'),
        ('06:16', '아침 세션', '시트 직접 읽기(AAII Bull·Bear·기준일) → put_value.py'),
        ('06:20', '아침 세션', 'AAII 공식·YCharts·기사 검색 → put_value.py'),
        ('06:30', '아침 세션', '선생님께 알림 + 5분마다 다시'),
    ],
    'margin': [
        ('06:13', '서버', 'FINRA 풀(us_margin) + 제미나이 시트 → manual.json'),
        ('06:16', '아침 세션', '시트 직접 읽기(Margin Debt) → put_value.py'),
        ('06:20', '아침 세션', 'FINRA Margin Statistics·YCharts 검색 → put_value.py'),
        ('06:30', '아침 세션', '선생님께 알림 + 5분마다 다시'),
    ],
}


def hm(s):
    h, m = map(int, s.split(':'))
    return h * 60 + m


def main():
    a = sys.argv[1:]
    at = a[a.index('--at') + 1] if '--at' in a else dt.datetime.now(KST).strftime('%H:%M')
    u = json.loads(subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'usday.py')],
                                  capture_output=True, text=True, cwd=ROOT).stdout)
    out = {'at': at, 'us_date': u.get('us_date'), 'trading': u.get('trading'), 'final': FINAL,
           'missing': u.get('missing', []), 'missing_names': u.get('missing_names', [])}
    if not u.get('trading'):
        out['gate'] = 'closed'
    elif not out['missing']:
        out['gate'] = 'ok'
    else:
        out['gate'] = 'final' if hm(at) >= hm(FINAL) else 'hold'
        now = {}
        for k in out['missing']:
            L = LAYERS.get(k, [])
            cur = [x for x in L if hm(x[0]) <= hm(at)]
            nxt = [x for x in L if hm(x[0]) > hm(at)]
            now[k] = {'due': u['due'].get(k), 'have': u['have'].get(k),
                      'layers_now': [f'{t} {who}: {what}' for t, who, what in cur] or ['(아직 레이어 시작 전 — 서버 06:13)'],
                      'next': (f'{nxt[0][0]} {nxt[0][1]}: {nxt[0][2]}' if nxt else None)}
        out['layers'] = now
        out['do'] = ('내보내지 않는다 — 위 레이어를 차례로 돌리고 채워지면 recalc 뒤 숫자판·해석을 올린다'
                     if out['gate'] == 'hold' else
                     '내보낸다 — 빠진 지표는 해석에 "확인 중"으로만(지난 값을 오늘 값처럼 쓰지 않음), 선생님께 바로 알림, 들어오면 수정판')
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
