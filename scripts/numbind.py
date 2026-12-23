"""해석 글 속 숫자를 코드 자리표로 — 사람(AI)이 친 숫자를 없앤다 (2026-12-09 석스님 14:30 "자동화 할 수 있는건 코드로 빠르게
대체해서 실수하지 않도록 … 일간지가 수치를 틀리면 답이 없는거지", 허브 일감 core/b/inbox/done/20261209-1450-수치-코드화-전수.md).

  python3 scripts/numbind.py bind <날짜> [--file 경로] [--dry]     # Fable이 쓴 코멘트의 숫자를 숫자판·자료 묶음 값에 묶음(자리표)
  python3 scripts/numbind.py render <날짜> [--file 경로] [--note 글] [--dry]   # 묶인 칸을 지금 숫자판 값으로 다시 채움(늦은 최종값)
  python3 scripts/numbind.py selftest

- 자리표 `⟦b:<경로>|<꼴>⟧`(숫자판 data/board/<날짜>.json) · `⟦r:<경로>|<꼴>⟧`(자료 묶음 data/raw/brief_<날짜>.json — 풍향계·심리·유동성·
  구간 경계처럼 brief.py가 코드로 계산한 값, 12/9부터 대표 신고가 실적 `r:대표_신고가_실적/<티커>/facts/<i>/#<j>` = 그 사실 글의 j번째 숫자). 경로는 '/'로 잇고, 목록은 t·key·name·이름 값으로 고른다(예 `b:top40/GEN/chg`).
  꼴: 소수 자리 수 + 앞 표시 — `+2`(늘 부호) · `a2`(절댓값 — '0.48% 올랐다') · `,0`(천 단위 쉼표) · `2`(그대로) · `u`(마이너스를 −로).
- Fable은 자리표를 직접 써도 되고(FABLE.md ★★), 숫자로 써도 bind가 같은 값의 칸을 찾아 자리표로 바꾼다. 화면 JSON의 글 칸은 늘
  채운 글이고, 자리표 원본은 코멘트 JSON `_num`(화면·가판대는 읽지 않음)에 둔다: `{"tpl": {칸: 자리표 글}, "last": {칸: 마지막으로 채운 글},
  "vals": {자리표: 묶을 때 값}, "at": 시각}`.
- 묶는 규칙(틀리게 묶지 않기 — 모르면 묶지 않음): 값이 같은 칸 후보 중 숫자 바로 앞 같은 문장에 그 칸의 이름 낱말(S&P500·신저가·
  유동성·티커 …)이 있는 후보가 하나면 묶는다. (낱말 없이 값만 같은 것은 묶지 않음 — 0.25%p가 엉뚱한 종목 등락에 묶인 12/9 시험) 대표 신고가 칸은 그 종목 티커를 낱말로 본다.
  같은 종목이 여러 목록(top40·features·mega…)에 같은 값으로 있으면 하나로 본다. 날짜·시각·연도·만기(10년물)·기간(50일선)은 숫자로 치지 않는다.
- render: 칸 글이 `last`와 같을 때만(그 뒤 사람이 고쳤으면 건드리지 않고 '다시 bind' 알림) 자리표를 지금 값으로 채운다. 원천 파일이
  없으면(자료 묶음은 커밋 안 됨) 묶을 때 값(`vals`)을 쓴다. 바뀐 칸이 있으면 `revised`에 '수치 다시 채움 HH:MM — n칸'.
- late_fix.py(06:20 숫자판 다시 만들기 뒤)·허브 core/tools/fresh_propagate.py wind(VIX 최종값)가 텍스트 고치기 전에 render를 먼저 부른다.
- 끝 코드: 0 정상 · 1 오류(파일 없음 등). 결과는 JSON 한 덩어리.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
KST = dt.timezone(dt.timedelta(hours=9))
TOK = re.compile(r"⟦([br]):([^|⟧]+)\|([^⟧]*)⟧")
SKIP_KEYS = {"date", "author", "revised"}          # 숫자를 묶지 않는 칸(앞머리 '_' 칸도)

# 숫자로 치지 않는 자리(원문 위치 그대로 찾음)
NOT_NUM = [re.compile(x) for x in (
    r"\d{4}[-./]\d{1,2}[-./]\d{1,2}", r"\d{1,2}/\d{1,2}(?:\([^)]*\))?", r"\d{1,2}:\d{2}", r"(?<![\d,.])(?:19|20)\d{2}(?=년|\b|[^\d,.%])",
    r"S&P\s?500", r"나스닥\s?100", r"러셀\s?2000", r"다우\s?30", r"코스피\s?200", r"\b\d+-[A-Z](?![A-Za-z0-9])",
    r"\d+\s?(?:년물|주물|개월|거래일|일선|분기|번째|째|단계|년\s?만|일\s?연속|주\s?(?:연속|째|전|뒤|간|동안))",
    r"\d+\s?년\s?(?:중|간|새|동안|래|전|뒤|째|치|평균|최고|최저)",   # 12/19 허브 O-hq-편지묶음-1219 ⑤: '3년 중 가장 낮은'의 3을 백분위에 묶던 것(편지 20261211-0652)
    r"(?<![\d,.])\d[\d,]*(?:\.\d+)?\s?선(?![가-힣]{2})",   # 12/24: '45 선' 같은 경계 숫자는 값이 아니라 기준 — 같은 값(45.0)이던 유동성바람에 묶이던 것
    r"\b(?:Q|FY|H)\d+\b|\b\d+[QH]\b", r"\b[A-Za-z]+\d+[A-Za-z0-9]*", r"RSI\(\d+\)?",
)]
NUM = re.compile(r"(?<![A-Za-z\d.,])([+\-−]?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?")

# 칸 이름 낱말 — 숫자 바로 앞(같은 문장) 글에 있어야 그 칸으로 묶음
IDX = {"spx": ["S&P"], "ixic": ["나스닥 종합", "나스닥종합", "나스닥은", "나스닥이", "나스닥도"], "ndx": ["나스닥100", "나스닥 100"],
       "dji": ["다우"], "kospi": ["코스피"], "vix": ["VIX", "공포지수", "변동성"], "dxy": ["달러"], "us10y": ["10년물", "10년 만기", "국채"]}
# 상승·하락: 숫자 칸 '상승 2,665 · 하락 2,671'도 묶음(12/19 허브 O-hq-편지묶음-1219 ⑤, 편지 20261217-0635)
BREADTH = {"adv": ["오른 종목", "상승 종목", "오른", "상승"], "dec": ["내린 종목", "하락 종목", "내린", "하락"], "nh": ["신고가"], "nl": ["신저가"],
           "above50": ["50일"], "above200": ["200일"], "sp500_above200": ["200일"], "sp500_above50": ["50일"], "universe": ["종목"]}
RWORDS = {"풍향계": ["풍향계", "바람"], "트렌드캐치": ["심리"], "유동성": ["유동성", "돈줄"], "현황판": []}


def now():
    return dt.datetime.now(KST)


def jl(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def wj(p, o):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)


# ── 값 찾기 ──
def get(src, path):
    """'/' 경로 → 값(목록은 t·key·name·이름·숫자 자리로 고름). 없으면 None"""
    o = src
    for seg in path.split("/"):
        if isinstance(o, dict):
            o = o.get(seg)
        elif isinstance(o, list):
            hit = None
            for it in o:
                if isinstance(it, dict) and (seg in (it.get("t"), it.get("key"), it.get("name"), it.get("이름"))
                                             or (len(seg) > 6 and f"({seg})" in str(it.get("q") or ""))):   # 사건 확률은 시장 코드로
                    hit = it
                    break
            if hit is None and seg.isdigit() and int(seg) < len(o):
                hit = o[int(seg)]
            o = hit
        elif isinstance(o, str) and re.fullmatch(r"#\d+", seg):   # 글 속 j번째 숫자(대표 신고가 실적 facts — 12/9 판정 1449)
            ns = numbers(o)
            j = int(seg[1:])
            if j >= len(ns):
                return None
            o = -ns[j][3] if ns[j][2] and ns[j][2] in "-−" else ns[j][3]
        else:
            return None
        if o is None:
            return None
    return o if isinstance(o, (int, float)) and not isinstance(o, bool) else None


def fmt(v, f):
    """값·꼴 → 글. 꼴 = [+|a][,][u]<소수 자리>"""
    d = int(re.sub(r"\D", "", f) or 0)
    v = v * 100 if "p" in f else v          # p = 확률 0~1 → %
    x = abs(v) if "a" in f else v
    s = f"{abs(x):,.{d}f}" if "," in f else f"{abs(x):.{d}f}"
    if x < 0 and round(abs(x), d) != 0:
        s = ("−" if "u" in f else "-") + s
    elif "+" in f and round(x, d) != 0:
        s = "+" + s
    return s


LISTS_T = ("features", "top40", "mega", "gainers", "losers", "nh_list")   # 같은 종목이면 앞 목록 하나로


def board_index(b):
    """숫자판 → [(경로, 값, 낱말들, 같은 값 묶음 키)]"""
    out = []
    for k, r in (b.get("indices") or {}).items():
        for f in ("close", "chg", "chg_bp"):
            if isinstance(r.get(f), (int, float)):
                out.append((f"indices/{k}/{f}", r[f], IDX.get(k, []), None))
    for grp in ("breadth", "prev"):
        for k, v in (b.get(grp) or {}).items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out.append((f"{grp}/{k}", v, BREADTH.get(k, []) + (["전날"] if grp == "prev" else []), None))
    for k in ("nh_sp500", "tc", "lq"):   # nh_total = breadth.nh(같은 값 두 칸이면 못 묶음)
        if isinstance(b.get(k), (int, float)):
            w = {"nh_sp500": ["S&P", "신고가"], "tc": ["심리"], "lq": ["유동성", "돈줄"]}[k]
            out.append((k, b[k], w, None))
    for grp, keys in (("sectors", ("count", "pct")), ("sector_perf", ("chg", "up_pct"))):
        for r in b.get(grp) or []:
            for f in keys:
                if isinstance(r.get(f), (int, float)):
                    out.append((f"{grp}/{r['name']}/{f}", r[f], [r["name"]], None))
    for grp in ("ind_top", "ind_bottom"):
        for r in b.get(grp) or []:
            if isinstance(r.get("chg"), (int, float)):
                out.append((f"{grp}/{r['name']}/chg", r["chg"], [r["name"], "업종", "산업"] + IND_KO.get(r["name"], []), None))
    seen = {}
    for grp in LISTS_T:
        for r in b.get(grp) or []:
            t = r.get("t")
            if not t or not isinstance(r.get("chg"), (int, float)):
                continue
            key = (t, "chg")
            if key in seen:
                continue
            seen[key] = 1
            out.append((f"{grp}/{t}/chg", r["chg"], [t] + KO.get(t, []), key))
    return out


KO = {}   # 티커 → 한글 이름 낱말(companies.json desc 괄호 안 이름 + 아래 큰 종목)
KO_BASE = {"MSFT": ["마이크로소프트"], "AAPL": ["애플"], "NVDA": ["엔비디아"], "AMZN": ["아마존"], "GOOGL": ["알파벳", "구글"],
           "GOOG": ["알파벳", "구글"], "META": ["메타"], "TSLA": ["테슬라"], "AVGO": ["브로드컴"], "BRK-B": ["버크셔"], "APP": ["앱러빈"],
           "FTNT": ["포티넷"], "PANW": ["팔로알토"], "CRWD": ["크라우드스트라이크"], "ORCL": ["오라클"], "AMD": ["AMD"], "MU": ["마이크론"],
           "TSM": ["TSMC"], "NFLX": ["넷플릭스"], "JPM": ["JP모건"], "TTD": ["트레이드데스크"], "NDAQ": ["나스닥"], "CBOE": ["Cboe"]}
IND_KO = {}   # 산업 영문 이름 → 한글(자료 묶음 현황판 강한_산업·약한_산업 '한글')


def load_ko():
    for t, w in KO_BASE.items():
        KO.setdefault(t, list(w))
    c = jl(os.path.join(DATA, "notes", "companies.json"), {}) or {}
    for t, r in c.items():
        m = re.search(r"\(([^()]+)\)\s*$", (r or {}).get("desc") or "")
        if m:
            KO.setdefault(t, []).extend(x.strip() for x in m.group(1).split("·") if x.strip())


def raw_index(raw):
    """자료 묶음(코드 계산 값)에서 해석에 쓰는 칸만"""
    out = []
    if not raw:
        return out
    w = raw.get("풍향계") or {}
    for k in ("값", "1주전", "심리바람", "유동성바람"):
        if isinstance(w.get(k), (int, float)):
            out.append((f"풍향계/{k}", w[k], ["풍향계", "바람"], None))
    for side, sub in ((w.get("구간경계_계산") or {}).items()):
        if isinstance(sub, dict):
            word = ["유동성"] if "유동성" in side.split("그대로일 때")[-1] else ["심리", "트렌드캐치"]
            for kk, vv in sub.items():
                if isinstance(vv, (int, float)):
                    out.append((f"풍향계/구간경계_계산/{side}/{kk}", vv, word, None))
    for i, q in enumerate((raw.get("사건_확률") or {}).get("질문") or []):
        if isinstance(q, dict) and isinstance(q.get("now"), (int, float)) and q.get("unit") == "확률":
            m = re.search(r"\(([A-Z0-9][A-Z0-9-]{5,})\)", q.get("q") or "")
            out.append((f"사건_확률/질문/{m.group(1) if m else i}/now", q["now"], ["확률"], "p"))   # 넷째 칸 'p' = ×100 꼴
    # 대표 신고가 실적(earnings.for_brief — 오늘 조사 → data/notes/earnings.json): facts 글 속 숫자마다 한 칸, 낱말 = 티커·한글 이름
    for t, e in (raw.get("대표_신고가_실적") or {}).items():
        for i, f in enumerate((e or {}).get("facts") or [] if isinstance(e, dict) else []):
            if not isinstance(f, str):
                continue
            for j, (_, _, sg, v, _, _) in enumerate(numbers(f)):
                out.append((f"대표_신고가_실적/{t}/facts/{i}/#{j}", -v if sg in "-−" and sg else v, [t] + list(KO.get(t) or []), None))
    for part, words in (("트렌드캐치", ["심리"]), ("유동성", ["유동성", "돈줄"])):
        p = raw.get(part) or {}
        for k in ("1주전", "3년_백분위"):   # 오늘 값은 숫자판 tc·lq로(같은 값 두 칸이면 묶지 못함)
            if isinstance(p.get(k), (int, float)):
                out.append((f"{part}/{k}", p[k], words, None))
        for it in p.get("지표") or []:
            key = it.get("key")
            nm = (it.get("이름") or "").split(" 3개월")[0]
            for f in ("값", "값_3개월변화", "점수", "점수_1주전"):
                if isinstance(it.get(f), (int, float)) and key:
                    out.append((f"{part}/지표/{key}/{f}", it[f], [nm] if nm else [], None))
    return out


# ── 숫자 찾기 ──
def numbers(s):
    """글 속 숫자 → [(시작, 끝, 부호, 값, 소수 자리, 쉼표)] — 날짜·시각·연도·만기·기간·제품 이름은 뺌"""
    blocked = []
    for rx in NOT_NUM:
        blocked += [m.span() for m in rx.finditer(s)]
    for m in TOK.finditer(s):
        blocked.append(m.span())
    out = []
    for m in NUM.finditer(s):
        a, e = m.span()
        if any(x <= a < y or x < e <= y for x, y in blocked):
            continue
        sg, whole, frac = m.group(1), m.group(2), m.group(3) or ""
        v = float(whole.replace(",", "") + frac)
        out.append((a, e, sg, v, len(frac) - 1 if frac else 0, "," in whole))
    return out


def same(v, x, d, sg):
    if d == 0 and abs(v - round(v)) > 1e-9:
        return False
    if sg == "+" and not v > 0:
        return False
    if sg in "-−" and sg and not v < 0:
        return False
    return round(abs(v), d) == round(x, d) and (d > 0 or abs(abs(v) - x) < 1e-9)


def window(s, a):
    """숫자 바로 앞 같은 문장(마침표·가운뎃점·줄바꿈 뒤부터)"""
    head = s[:a]
    cut = max(head.rfind(". "), head.rfind("\n"), head.rfind(" · "), head.rfind(";"))
    return head[cut + 1:][-40:]


def pick(s, a, e, sg, x, d, idx, own=""):
    cands = [c for c in idx if same(c[2] * (100 if c[4] == "p" else 1), x, d, sg)]
    if not cands:
        return None, "없음"
    w = own + " " + window(s, a)
    after = s[e:e + 12]
    hit = [c for c in cands if any(k and (k in w or (k in after and len(k) > 1)) for k in c[3])]
    if len(hit) == 1:
        return hit[0], "낱말"
    if len(hit) > 1 and len({c[2] for c in hit}) == 1 and sum(c[0] == "b" for c in hit) == 1:
        return [c for c in hit if c[0] == "b"][0], "낱말(숫자판 먼저)"   # 같은 값이 숫자판·자료 묶음에 다 있으면 숫자판
    if len(hit) > 1:
        # 가장 가까운 낱말
        def dist(c):
            ps = [w.rfind(k) for k in c[3] if k and k in w]
            return -(max(ps) if ps else -99)
        hit.sort(key=dist)
        if dist(hit[0]) != dist(hit[1]):
            return hit[0], "가까운 낱말"
        return None, f"모호({len(hit)})"
    return None, f"모호({len(cands)})"


def walk_str(o, path=""):
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            if k.startswith("_") or (not path and k in SKIP_KEYS):
                continue
            yield from walk_str(v, f"{path}.{k}" if path else k)
    elif isinstance(o, list):
        for j, v in enumerate(o):
            yield from walk_str(v, f"{path}[{j}]")


def set_path(o, path, val):
    parts = re.findall(r"[^.\[\]]+|\[\d+\]", path)
    for p in parts[:-1]:
        o = o[int(p[1:-1])] if p.startswith("[") else o[p]
    last = parts[-1]
    if last.startswith("["):
        o[int(last[1:-1])] = val
    else:
        o[last] = val


def sources(date):
    b = jl(os.path.join(DATA, "board", f"{date}.json"), {}) or {}
    r = jl(os.path.join(DATA, "raw", f"brief_{date}.json"))
    return b, r


def value_of(kind, path, b, r, vals, tok):
    v = get(b if kind == "b" else (r or {}), path)
    if v is None:
        v = vals.get(tok)
    return v


def fill(tpl, b, r, vals):
    miss = []

    def rep(m):
        v = value_of(m.group(1), m.group(2), b, r, vals, m.group(0))
        if v is None:
            miss.append(m.group(0))
            return m.group(0)
        return fmt(v, m.group(3))
    return TOK.sub(rep, tpl), miss


def bind(date, path=None, dry=False):
    load_ko()
    cp = path or os.path.join(DATA, "comments", f"{date}.json")
    cm = jl(cp)
    if cm is None:
        return {"ok": False, "error": f"코멘트 없음: {cp}"}
    b, r = sources(date)
    if not b:
        return {"ok": False, "error": f"숫자판 없음: data/board/{date}.json"}
    for key in ("강한_산업", "약한_산업"):
        for x in ((r or {}).get("현황판") or {}).get(key) or []:
            if isinstance(x, dict) and x.get("name") and x.get("한글"):
                IND_KO[x["name"]] = [w for w in re.split(r"[·/ ]+", x["한글"]) if len(w) > 1] + [x["한글"]]
    idx = [("b",) + c for c in board_index(b)] + [("r",) + c for c in raw_index(r)]
    nb = cm.get("_num") or {}
    tpl, last, vals = dict(nb.get("tpl") or {}), dict(nb.get("last") or {}), dict(nb.get("vals") or {})
    bound, unbound, kept = 0, [], 0
    for p, s in list(walk_str(cm)):
        if p in tpl and last.get(p) == s:       # 그대로면 묶음 유지
            kept += 1
            continue
        tpl.pop(p, None)
        last.pop(p, None)
        out, pos, n = [], 0, 0
        for a, e, sg, x, d, comma in numbers(s):
            own = p.split(".")[1] if p.startswith("features.") else ""   # 대표 신고가 칸이면 그 종목
            c, why = pick(s, a, e, sg, x, d, idx, own)
            if not c:
                if why != "없음":
                    unbound.append(f"{p}: {s[a:e]} — {why}")
                continue
            kind, cpath, v = c[0], c[1], c[2]
            f = ("+" if sg == "+" else "a" if (not sg and v < 0) else "") + ("," if comma else "") + ("u" if sg == "−" else "") \
                + ("p" if c[4] == "p" else "") + str(d)
            tok = f"⟦{kind}:{cpath}|{f}⟧"
            if fmt(v, f) != s[a:e]:
                unbound.append(f"{p}: {s[a:e]} — 꼴 안 맞음({fmt(v, f)})")
                continue
            vals[tok] = v
            out.append(s[pos:a] + tok)
            pos, n = e, n + 1
        if TOK.search(s) or n:
            t = "".join(out) + s[pos:]
            filled, miss = fill(t, b, r, vals)
            tpl[p], last[p] = t, filled
            if filled != s:
                set_path(cm, p, filled)
            bound += n + len(TOK.findall(s))
    cm["_num"] = {"tpl": tpl, "last": last, "vals": {k: v for k, v in vals.items() if any(k in t for t in tpl.values())},
                  "at": now().strftime("%Y-%m-%d %H:%M KST"), "board": b.get("generated")}
    if not dry:
        wj(cp, cm)
    return {"ok": True, "file": os.path.relpath(cp, ROOT), "fields": len(tpl), "bound": bound, "kept_fields": kept,
            "unbound": unbound}


def published(cp):
    """한 번이라도 커밋된 코멘트인가 — 첫 발행 전이면 '수정판' 줄을 적지 않는다(허브 편지 20261223-1800-a-takeover-수정판줄).
    저장소 밖 파일(시험)이나 git을 못 쓰면 예전처럼 적는다."""
    ap = os.path.abspath(cp)
    if not ap.startswith(ROOT + os.sep):
        return True
    try:
        x = subprocess.run(["git", "-C", ROOT, "log", "-1", "--format=%h", "--", ap], capture_output=True, text=True, timeout=20)
        return x.returncode != 0 or bool(x.stdout.strip())
    except Exception:
        return True


def render(date, path=None, note=None, dry=False):
    cp = path or os.path.join(DATA, "comments", f"{date}.json")
    cm = jl(cp)
    if cm is None:
        return {"ok": False, "error": f"코멘트 없음: {cp}"}
    nb = cm.get("_num")
    if not nb:
        return {"ok": True, "changed": 0, "note": "묶인 칸 없음(_num 없음) — bind 먼저"}
    b, r = sources(date)
    changed, stale, miss_all = [], [], []
    cur = dict(walk_str(cm))
    for p, t in nb["tpl"].items():
        if p not in cur:
            stale.append(f"{p}: 칸 없어짐")
            continue
        if cur[p] != nb["last"].get(p):
            stale.append(f"{p}: 묶은 뒤 글이 바뀜 — bind 다시")
            continue
        filled, miss = fill(t, b, r, nb.get("vals") or {})
        miss_all += [f"{p}: {m}" for m in miss]
        if filled != cur[p]:
            changed.append(f"{p}: {cur[p][:40]} → {filled[:40]}")
            set_path(cm, p, filled)
            nb["last"][p] = filled
    for tok in list((nb.get("vals") or {}).keys()):
        m = TOK.fullmatch(tok)
        if m:
            v = get(b if m.group(1) == "b" else (r or {}), m.group(2))
            if v is not None:
                nb["vals"][tok] = v
    pub = published(cp)
    if changed and pub:
        rv = cm.setdefault("revised", [])
        rv.append({"at": now().strftime("%H:%M"), "what": note or f"수치 다시 채움 — 숫자판 새 값으로 {len(changed)}칸(코드, numbind)"})
    if (changed or note) and not dry:
        if note and not changed and pub:
            cm.setdefault("revised", []).append({"at": now().strftime("%H:%M"), "what": note})
        wj(cp, cm)
    return {"ok": not miss_all, "changed": len(changed), "detail": changed, "stale": stale, "missing": miss_all}


def selftest():
    import tempfile
    b = {"generated": "x", "indices": {"spx": {"close": 7257.08, "chg": 0.48}, "vix": {"close": 21.83, "chg": -6.15},
                                       "kospi": {"close": 5328.41, "chg": 2.0}},
         "breadth": {"adv": 2285, "dec": 3069, "nh": 107, "nl": 407}, "prev": {"nh": 141, "nl": 333}, "lq": 2.0, "tc": 3.1,
         "top40": [{"t": "GEN", "chg": 3.99}], "mega": [{"t": "MSFT", "chg": 3.99}]}
    r = {"풍향계": {"값": 38.5, "1주전": 46.0}, "유동성": {"값": 2.0}}
    cm = {"date": "2026-12-08", "market": {"cards": [
        {"num": "S&P500 +0.48%", "back": "S&P500은 7257.08로 0.48% 올랐고 VIX는 6.15% 내렸습니다."},
        {"num": "신고가 107 · 신저가 407", "back": "신저가는 333개에서 407개로 늘었습니다. 10/28 실적, 2026년."},
        {"num": "마이크로소프트 +3.99%", "back": "유동성이 2.0에서 2.65 위로, 코스피 2.0% 올랐다."}]},
        "wind": {"guide": {"buy": "풍향계가 38.5로 1주 전 46.0에서 내려왔습니다."}}}
    d = tempfile.mkdtemp()
    global DATA
    old = DATA
    DATA = d
    try:
        os.makedirs(os.path.join(d, "board"))
        os.makedirs(os.path.join(d, "raw"))
        os.makedirs(os.path.join(d, "comments"))
        wj(os.path.join(d, "board", "2026-12-08.json"), b)
        wj(os.path.join(d, "raw", "brief_2026-12-08.json"), r)
        cp = os.path.join(d, "comments", "2026-12-08.json")
        wj(cp, cm)
        x = bind("2026-12-08")
        c2 = jl(cp)
        tp = c2["_num"]["tpl"]
        assert tp["market.cards[0].num"] == "S&P500 ⟦b:indices/spx/chg|+2⟧%", tp
        assert "⟦b:indices/vix/chg|a2⟧" in tp["market.cards[0].back"] and "⟦b:indices/spx/close|2⟧" in tp["market.cards[0].back"], tp
        assert "⟦b:prev/nl|0⟧" in tp["market.cards[1].back"] and "10/28" in tp["market.cards[1].back"], tp
        assert "⟦b:lq|1⟧" in tp["market.cards[2].back"] and "⟦b:indices/kospi/chg|1⟧" in tp["market.cards[2].back"], tp
        assert tp["market.cards[2].num"] == "마이크로소프트 ⟦b:mega/MSFT/chg|+2⟧%", tp   # 3.99는 GEN·MSFT 둘 — 한글 이름 낱말로 고름
        assert "⟦r:풍향계/값|1⟧" in tp["wind.guide.buy"] and "⟦r:풍향계/1주전|1⟧" in tp["wind.guide.buy"], tp
        assert c2["market"]["cards"][0]["back"] == cm["market"]["cards"][0]["back"]   # 묶어도 글은 그대로
        # 늦은 최종값: VIX −6.15 → −6.79, spx 7257.08 → 7260.00 → 글이 코드로 바뀜
        b["indices"]["vix"]["chg"] = -6.79
        b["indices"]["spx"]["close"] = 7260.0
        wj(os.path.join(d, "board", "2026-12-08.json"), b)
        y = render("2026-12-08")
        c3 = jl(cp)
        assert y["changed"] == 1 and "7260.00로" in c3["market"]["cards"][0]["back"] and "6.79% 내렸" in c3["market"]["cards"][0]["back"], (y, c3)
        assert c3["revised"] and "numbind" in c3["revised"][-1]["what"]
        # 사람이 고친 칸은 render가 건드리지 않음
        c3["market"]["cards"][1]["back"] = "고친 글 407개."
        wj(cp, c3)
        b["breadth"]["nl"] = 410
        wj(os.path.join(d, "board", "2026-12-08.json"), b)
        z = render("2026-12-08")
        assert any("bind 다시" in s for s in z["stale"]) and jl(cp)["market"]["cards"][1]["back"] == "고친 글 407개.", z
        # 두 번째 render는 그대로
        assert render("2026-12-08")["changed"] == 0
        # 대표 신고가 실적(12/9 판정 1449): facts 글 속 숫자 → r:대표_신고가_실적 칸
        r["대표_신고가_실적"] = {"ADP": {"facts": ["1분기(7~9월) 매출 54.9억 달러(+6%)", "조정 EPS 2.82달러(+13%)"]}}
        wj(os.path.join(d, "raw", "brief_2026-12-08.json"), r)
        c4 = jl(cp)
        c4["features"] = {"ADP": {"e1": "1분기 매출 54.9억 달러(+6%), 조정 EPS 2.82달러로 13% 늘었다."}}
        wj(cp, c4)
        bind("2026-12-08")
        t4 = jl(cp)["_num"]["tpl"]["features.ADP.e1"]
        assert "⟦r:대표_신고가_실적/ADP/facts/0/#2|1⟧억" in t4 and "⟦r:대표_신고가_실적/ADP/facts/0/#3|+0⟧%" in t4, t4
        assert "⟦r:대표_신고가_실적/ADP/facts/1/#0|2⟧달러" in t4 and "⟦r:대표_신고가_실적/ADP/facts/1/#1|0⟧%" in t4, t4
        assert get(r, "대표_신고가_실적/ADP/facts/1/#9") is None
        # 꼴
        assert fmt(-6.15, "u2") == "−6.15" and fmt(3069, ",0") == "3,069" and fmt(0.0, "+2") == "0.00" and fmt(-0.48, "a2") == "0.48"
    finally:
        DATA = old
    print("numbind selftest 통과", json.dumps({"bind": x}, ensure_ascii=False)[:300])


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("bind", "render", "selftest"):
        sys.exit(__doc__)
    if a[0] == "selftest":
        return selftest()
    if len(a) < 2:
        sys.exit("날짜를 주세요")
    date = a[1]
    path = a[a.index("--file") + 1] if "--file" in a else None
    dry = "--dry" in a
    if a[0] == "bind":
        rep = bind(date, path, dry)
    else:
        rep = render(date, path, a[a.index("--note") + 1] if "--note" in a else None, dry)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    sys.exit(0 if rep.get("ok", True) or a[0] == "render" else 1)


if __name__ == "__main__":
    main()
