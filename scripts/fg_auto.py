"""CNN 공포탐욕을 사람 손 없이 채우는 서버 작업(2026-12-01 지휘 본부 O-hq-12월1일판단 ④).

규칙(DAILY.md 1) 그대로: CNN 페이지·자료 주소는 직접 열지 않고, 봇 차단을 우회하지 않고, 미러 사이트를 쓰지 않는다.
CNN 값을 숫자로 인용한 기사만 쓴다 — Benzinga 장 요약("At a current reading of N ... on <요일>")을
Benzinga 공개 RSS(https://www.benzinga.com/feed, robots 허용)에서 찾아 그 기사 한 쪽만 읽는다. 키 없음.

- 기사는 미국 마감 약 11시간 뒤(KST 17시 무렵)에 나온다 → 06:20 숫자판에는 '전날 값'이 들어가고,
  그날 값은 지금처럼 Gemini '수치 조사' → 손 입력(06:55 무렵 수정판)이 예비로 채운다.
- 이미 그 날짜 값이 있으면 덮어쓰지 않는다(장중 값이면 마감 값으로 바꿈). 값이 2 넘게 다르면 기록에 경고만.
- 결과 기록: data/runs/fg_auto.json (매번), 넣은 값은 data/manual.json → keys-work-signal이 점수 다시 계산.

  python3 scripts/fg_auto.py [--dry]
"""
import datetime as dt, email.utils, html, json, os, re, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, 'data', 'manual.json')
OUT = os.path.join(ROOT, 'data', 'runs', 'fg_auto.json')
FEED = 'https://www.benzinga.com/feed'
UA = 'SeoksBot/1.0 (+https://seoks.app; personal market dashboard; once per few hours)'
DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
KST = dt.timezone(dt.timedelta(hours=9))


def get(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=20)
    return r.read().decode('utf-8', 'replace')


def text(s):
    return html.unescape(re.sub(r'<[^>]+>', ' ', s))


def find(dry=False):
    res = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'feed': FEED, 'found': [], 'added': [], 'notes': []}
    try:
        feed = get(FEED)
    except Exception as e:
        res['notes'].append(f'피드 못 읽음: {e.__class__.__name__}')
        return res
    items = re.findall(r'<item>(.*?)</item>', feed, re.S)
    for it in items:
        title = text((re.findall(r'<title>(.*?)</title>', it, re.S) or [''])[0])
        if not re.search(r'fear|greed', title, re.I):
            continue
        link = (re.findall(r'<link>(.*?)</link>', it, re.S) or [''])[0].strip()
        pub = (re.findall(r'<pubDate>(.*?)</pubDate>', it) or [''])[0]
        body = text((re.findall(r'<content:encoded>(.*?)</content:encoded>', it, re.S) or [''])[0])
        if 'current reading' not in body and link.startswith('https://www.benzinga.com/'):
            try:
                body = text(get(link))
            except Exception as e:
                res['notes'].append(f'기사 못 읽음 {link}: {e.__class__.__name__}')
                continue
        m = re.search(r'current reading of\s+(\d{1,3}(?:\.\d+)?)[^.]{0,200}?\bon\s+(%s)' % '|'.join(DAYS), body)
        if not m or 'CNN' not in body:
            continue
        val = float(m.group(1))
        if not 0 <= val <= 100:
            continue
        # 기준 날짜 = 기사 시각(뉴욕 날짜) 당일이나 그 앞에서 그 요일인 가장 가까운 날
        pd_ = email.utils.parsedate_to_datetime(pub).astimezone(dt.timezone(dt.timedelta(hours=-5)))
        d = pd_.date()
        while d.strftime('%A') != m.group(2):
            d -= dt.timedelta(days=1)
        res['found'].append({'date': d.isoformat(), 'value': int(round(val)), 'raw': val, 'title': title[:140], 'link': link, 'pub': pub})
    if not res['found']:
        res['notes'].append(f'피드 {len(items)}개 중 CNN 공포탐욕 인용 기사 없음(기사는 미국 마감 약 11시간 뒤에 나옴)')
        return res
    man = json.load(open(MAN, encoding='utf-8'))
    rows = man.get('fg', [])
    by = {r['date']: r for r in rows}
    changed = False
    for f in sorted(res['found'], key=lambda x: x['date']):
        old = by.get(f['date'])
        if old and '장중' not in str(old.get('src', '')):
            if abs(float(old['value']) - f['value']) > 2:
                res['notes'].append(f"{f['date']} 이미 {old['value']}(출처 {old.get('src', '')[:40]}) — 기사 값 {f['value']}와 2 넘게 다름, 덮지 않음")
            continue
        rec = {'date': f['date'], 'value': f['value'], 'src': f"Benzinga (CNN Fear & Greed 인용, {f['raw']}) — 서버 자동 {res['at'][5:16].replace('T', ' ')}"}
        by[f['date']] = rec
        res['added'].append(rec)
        changed = True
    if changed and not dry:
        man['fg'] = sorted(by.values(), key=lambda r: r['date'])
        json.dump(man, open(MAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(MAN, 'a').write('\n')
    return res


def main():
    dry = '--dry' in sys.argv
    res = find(dry)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    # 기록은 넣은 값이나 경고가 있을 때만(하루 세 번 '기사 없음'으로 커밋·배포가 돌지 않게)
    if not dry and (res['added'] or any('다름' in n or '못 읽음' in n for n in res['notes'])):
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
