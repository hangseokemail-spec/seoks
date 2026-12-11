"""Fable이 쓴 코멘트를 검사한다.  (작업 담당 Opus가 실행)

python3 scripts/check_comments.py <날짜> [--file 다른경로.json]
  - 오류(errors): 형식이 틀려 화면이 깨지거나 빠지는 것 → 반드시 고친다
  - 경고(warnings): 길이 초과, 단정적 표현, 자료 묶음에서 찾을 수 없는 숫자 → Fable에게 확인시킨다
  - 가독성(readability): 너무 긴 문장(90자 넘음)·괄호·숫자·쉼표가 많은 문장, 존댓말이 아닌 끝맺음, 마침표 없는 문단,
    같은 끝말 3번 연속, 빈칸·줄바꿈·따옴표 모양 → Fable이 모두 고친다 (FABLE.md 5-1절)
  --tidy: 공백 모양만 고친다(앞뒤 빈칸·줄바꿈·두 칸 빈칸·문장부호 앞 빈칸). 낱말과 문장은 바꾸지 않는다.
종료 코드: 오류 있으면 1, 없으면 0. 결과는 JSON 한 덩어리로 출력.

숫자 대조: 코멘트 속 숫자를 data/raw/brief_<날짜>.json(자료 묶음, research 포함)의 숫자와 맞춰 본다.
반올림·부호·%/bp 환산까지는 같은 값으로 본다. 두 값으로 계산한 값(예: 453÷75≈6배)은 경고로 나올 수 있으니
Fable이 근거를 확인하고 남길지 정한다.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

TONES = {"up", "down", "flat"}
FEAT_KEYS = ["tag", "bm", "e1", "e2", "point", "caution"]
LIMITS = {  # 화면에서 넘치지 않게 (글자 수, 넘으면 경고)
    "wind.headline": 80, "wind.verdict": 60, "guide": 95, "scen": 110, "market.headline": 60, "point.h": 32, "point.t": 260,
    "card.tag": 12, "card.title": 26, "card.num": 26, "card.back": 105,   # 카드 뒷면: 226px 카드에 360px 휴대폰까지 스크롤 없이 들어가는 글자 수(2026-11-26 실측)
    "tc_summary": 360, "lq_summary": 360, "conclusion": 60, "quad.item": 90, "feature": 40, "feature.tag": 14,
}
VAGUE = ["주시할 필요", "유의할 필요", "신중한 접근", "지켜볼 필요", "관심이 필요"]
STRONG = ["매수하세요", "매도하세요", "사세요", "파세요", "사야 합니다", "팔아야 합니다", "무조건", "반드시 오", "확실히 오",
          "확실히 내", "추천합니다", "지금 당장", "올인", "finviz", "Finviz"]
# 코멘트 관점(2026-12-02 선생님, 주문 O-seoks-코멘트관점): 핵심·심리·유동성 코멘트는 '무엇을 볼까 → 무슨 뜻인가 → 해석'.
# 매매 권유 문장은 오류(판단은 Bridge Brief 한 곳), 과거 성적·옛 이름 '트렌드캐치'는 경고.
PTS = re.compile(r"^(?:wind\.points|tc_points|lq_points)\[\d+\]\.(?:h|t)$")
ADVICE = re.compile(r"사라[.!'’\s]|사라$|사지 마|미루세요|미루는 편|나눠 사|나눠서 사|조금씩 사|사 모으|사 모을|사들일 때|살 때입니다|사기 좋은 때|"
                    r"팔 때입니다|파는 편|줄이세요|줄일 때|줄이는 편|늘리세요|늘릴 때|담으세요|담을 때|기다리세요|기다릴 때|매수할 때|매도할 때|"
                    r"비중을 (?:줄|늘)")
PAST = ["과거", "60거래일 뒤", "거래일 뒤", "그때마다"]
NAMES = ["S&P500", "S&P 500", "나스닥100", "나스닥 100", "다우30", "코스피200", "M2", "10년물", "2년물", "200일선", "50일선",
         "20일선", "200일", "50일", "20일", "RSI(14일)", "RSI(14)", "FY", "1~5"]


def walk_strings(o, path=""):
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            if isinstance(k, str) and k.startswith("_"):   # _num(자리표 원본, numbind.py) 등 화면 밖 칸
                continue
            yield from walk_strings(v, f"{path}.{k}" if path else k)
    elif isinstance(o, list):
        for j, v in enumerate(o):
            yield from walk_strings(v, f"{path}[{j}]")


def walk_numbers(o):
    if isinstance(o, bool):
        return
    if isinstance(o, (int, float)):
        yield float(o)
    elif isinstance(o, str):
        for x in nums_in(o, keep_small=True):
            yield x[0]
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from walk_numbers(k) if isinstance(k, str) and re.search(r"\d", k) else iter(())
            yield from walk_numbers(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk_numbers(v)


NUM = re.compile(r"(?<![A-Za-z&\d.])[-−+]?\$?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?")


def nums_in(text, keep_small=False):
    t = text
    for n in NAMES:
        t = t.replace(n, " ")
    t = re.sub(r"\d{1,2}/\d{1,2}", " ", t)                 # 날짜 11/13
    t = re.sub(r"\d{1,2}:\d{2}", " ", t)                    # 시각
    t = re.sub(r"(?<![\d,.])(19|20)\d{2}(?![\d,.])", " ", t)  # 연도 2026
    t = re.sub(r"\d+\s*(?:개월|거래일|주\s*(?:뒤|전|연속|째|간|동안|이동)|분기|번째|위\b|등\b|단계|일\s*연속|일째|년\s*만)", " ", t)
    t = re.sub(r"\d+Q|Q\d+|\d+H\b", " ", t)                   # 3Q, Q3
    out = []
    for m in NUM.finditer(t):
        whole, frac = m.group(1).replace(",", ""), m.group(2) or ""
        x = float(whole + frac)
        d = len(frac) - 1 if frac else 0
        if not keep_small and d == 0 and x <= 12:
            continue
        out.append((x, d, m.start()))
    return out


def matches(x, d, pool):
    for c in pool:
        for y in (c, c * 100, c / 100, c / 1000, c / 1e6, c * 10):  # %·bp·억·조 환산
            if round(abs(y), d) == x:
                return True
    return False


# ── 문장 가독성 · 문단 모양 (선생님 지시 2026-11-24: "문장 가독성 체크하고 발행", "문단 모양 통일해서 격을 갖춰") ──
# 기준은 2026-11-13~23 발간 코멘트 1,052문장의 분포로 정함(중간값 40자, 90% 75자, 95% 85자, 99% 101자).
READ = {"문장_권장": 70, "문장_최대": 90, "괄호_최대": 2, "숫자_최대": 5, "쉼표_최대": 3, "같은_끝말_연속": 3}
# 여러 문장으로 된 '문단' 칸 — 존댓말(합쇼체) 끝맺음·마침표를 본다. 제목·한 줄·숫자 칸은 길이·공백만 본다.
PROSE = re.compile(r"^(?:(?:wind\.points|tc_points|lq_points)\[\d+\]\.t|market\.cards\[\d+\]\.back|market\.news\[\d+\]|market\.leaders"
                   r"|features\.[A-Z0-9.\-]+\.why|tc_summary|lq_summary|tc_conclusion|lq_conclusion|quad(?:\[\d+\])?|tc|lq|wind\.guide\.(?:buy|hold|watch)|wind\.scenarios\[\d+\]\.then)$")
SENT = re.compile(r"(?<![A-Za-z][.])(?<=[.?!])\s+(?=\S)")   # Wall St.·W.R. 같은 영문 약어에서는 나누지 않음
POLITE = ("니다", "니까", "세요", "시오")
# 화면에 숫자로 바로 보이는 칸 — 자료 묶음에 없는 숫자가 있으면 오류(12/9 수치 코드화)
SCREEN_NUM = re.compile(r"^(?:summary|oneliner|market\.headline|market\.cards\[\d+\]\.(?:title|num|back)|features\.[A-Z0-9.\-]+\.(?:e1|e2|point|why)"
                        r"|wind\.guide\.(?:buy|hold|watch)|wind\.scenarios\[\d+\]\.if|wind\.headline)$")
SRC_ONLY = re.compile(r"^\([^()]*\)\.?$")          # (Reuters · Yahoo Finance) 같은 출처 괄호


def sentences(s):
    return [x for x in SENT.split(s.strip()) if x and not SRC_ONLY.match(x)]


def ending(x):
    t = re.sub(r"\s*\([^()]*\)\s*$", "", x.rstrip(" .?!"))   # 끝의 출처·풀이 괄호
    t = re.sub(r"[\s'\"’”」』)\].?!…]+$", "", t)
    return t


def count_nums(x):
    t = re.sub(r"\d{1,2}/\d{1,2}(?:\([^)]*\))?", " ", x)       # 날짜
    t = re.sub(r"(?<![\d,.])(19|20)\d{2}(?![\d,.])", " ", t)   # 연도
    t = re.sub(r"(\d)\s*~\s*(?=\d)", r"\1", t)                 # 96~98% 같은 범위는 숫자 하나로
    return len(re.findall(r"\d+(?:[.,]\d+)*", t))


def readability(cm):
    """가독성 경고 목록과 요약을 돌려준다. 고치는 일은 Fable이 한다(Opus는 --tidy로 공백만 고칠 수 있음)."""
    out, lens, n_long = [], [], 0
    quotes = {"곧은": 0, "굽은": 0}
    for p, s in walk_strings(cm):
        if p in ("date", "author"):
            continue
        quotes["곧은"] += s.count("'") + s.count('"')
        quotes["굽은"] += sum(s.count(q) for q in "‘’“”")
        # 공백·문장부호 모양 (모든 칸)
        if s != s.strip():
            out.append(f"{p}: 앞뒤에 빈칸이 있음")
        if "\n" in s or "\t" in s:
            out.append(f"{p}: 문단 안에 줄바꿈·탭이 있음 (화면이 양쪽 정렬로 맞추므로 줄을 직접 나누지 않음)")
        if re.search(r"\S {2,}\S", s):
            out.append(f"{p}: 빈칸이 두 칸 이상인 곳이 있음")
        if re.search(r"\s[.,?!)]", s):
            out.append(f"{p}: 문장부호 앞에 빈칸이 있음")
        m = re.search(r",(?=[^\s\d'\"’”)\]])|(?<=[가-힣])\.(?=[가-힣A-Za-z(])", s)   # rallies.ai 같은 주소는 제외
        if m:
            out.append(f"{p}: 쉼표·마침표 뒤에 빈칸이 없음 (… '{s[max(0, m.start() - 8): m.start() + 8]}' …)")
        prose = bool(PROSE.match(p))
        S = sentences(s) if prose else [s.strip()]
        if prose and s.strip() and not re.search(r"[.?!]\)?$|\)\s*$", s.strip()):
            out.append(f"{p}: 문단이 마침표로 끝나지 않음")
        ends = []
        for j, x in enumerate(S):
            L = len(x)
            lens.append(L)
            tag = f"{p}" + (f" {j + 1}번째 문장" if prose and len(S) > 1 else "")
            head = x[:22] + ("…" if L > 22 else "")
            if L > READ["문장_최대"]:
                n_long += 1
                out.append(f"{tag}: {L}자 — 너무 긴 문장, 둘로 나눌 것 (권장 {READ['문장_권장']}자 안팎) '{head}'")
            if x.count("(") > READ["괄호_최대"]:
                out.append(f"{tag}: 괄호 {x.count('(')}개 — 한 문장의 괄호 풀이는 {READ['괄호_최대']}개까지 '{head}'")
            if count_nums(x) > READ["숫자_최대"]:
                out.append(f"{tag}: 숫자 {count_nums(x)}개 — 한 문장의 숫자는 {READ['숫자_최대']}개까지, 나머지는 다음 문장으로 '{head}'")
            if x.count(",") > READ["쉼표_최대"]:
                out.append(f"{tag}: 쉼표 {x.count(',')}개 — 문장을 나눌 것 '{head}'")
            if prose:
                e = ending(x)
                if not e.endswith(POLITE):
                    out.append(f"{tag}: 끝맺음이 존댓말(~습니다·~입니다)이 아님 '…{e[-12:]}'")
                ends.append(e.split()[-1] if e.split() else "")
        k = READ["같은_끝말_연속"]
        for j in range(len(ends) - k + 1):
            if ends[j] and len(set(ends[j:j + k])) == 1:
                out.append(f"{p}: {j + 1}~{j + k}번째 문장이 모두 '{ends[j]}'로 끝남 — 끝말을 바꿔 단조로움을 줄일 것")
                break
    if quotes["곧은"] and quotes["굽은"]:
        out.append(f"따옴표 모양이 섞임(곧은 ' {quotes['곧은']}개 · 굽은 ‘’ {quotes['굽은']}개) — 곧은 작은따옴표 '…' 한 가지로")
    summ = {"문장_수": len(lens), "평균_글자": round(sum(lens) / len(lens), 1) if lens else 0,
            f"{READ['문장_최대']}자_넘는_문장": n_long, "경고": len(out), "기준": READ}
    return out, summ


def tidy(path):
    """공백 모양만 고친다(낱말·문장은 바꾸지 않음): 앞뒤 빈칸, 줄바꿈·탭, 두 칸 빈칸, 문장부호 앞 빈칸."""
    cm = json.load(open(path, encoding="utf-8"))
    n = [0]

    def fx(o):
        if isinstance(o, str):
            t = re.sub(r"[\n\t]+", " ", o)
            t = re.sub(r" {2,}", " ", t).strip()
            t = re.sub(r" +([.,?!)])", r"\1", t)
            n[0] += t != o
            return t
        if isinstance(o, dict):
            return {k: (v if k in ("date", "author") else fx(v)) for k, v in o.items()}
        if isinstance(o, list):
            return [fx(v) for v in o]
        return o
    cm = fx(cm)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cm, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return n[0]


def main():
    if len(sys.argv) < 2:
        sys.exit("사용법: check_comments.py <날짜> [--file 경로] [--tidy]")
    date = sys.argv[1]
    path = sys.argv[sys.argv.index("--file") + 1] if "--file" in sys.argv else os.path.join(DATA, "comments", f"{date}.json")
    errors, warns = [], []
    tidied = None
    if "--tidy" in sys.argv:
        try:
            tidied = tidy(path)
        except (OSError, ValueError):
            pass
    try:
        cm = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(json.dumps({"ok": False, "errors": [f"JSON을 읽을 수 없음: {e}"], "warnings": []}, ensure_ascii=False))
        sys.exit(1)
    board = None
    try:
        board = json.load(open(os.path.join(DATA, "board", f"{date}.json"), encoding="utf-8"))
    except (OSError, ValueError):
        pass
    brief = {}
    try:
        brief = json.load(open(os.path.join(DATA, "raw", f"brief_{date}.json"), encoding="utf-8"))
    except (OSError, ValueError):
        warns.append("자료 묶음(brief)이 없어 숫자 대조를 못 함")

    def need_str(obj, key, where, lim=None):
        v = obj.get(key) if isinstance(obj, dict) else None
        if not isinstance(v, str) or not v.strip():
            errors.append(f"{where}.{key} 없음/빈 값")
            return ""
        if lim and len(v) > lim:
            warns.append(f"{where}.{key} {len(v)}자 (권장 {lim}자 이하)")
        return v

    def points(P, key, n=3):
        if not isinstance(P, list) or len(P) != n:
            errors.append(f"{key}: {n}개 {{tone,h,t}} 목록이어야 함")
            return
        for j, p in enumerate(P):
            need_str(p, "h", f"{key}[{j}]", LIMITS["point.h"])
            need_str(p, "t", f"{key}[{j}]", LIMITS["point.t"])
            if p.get("tone") not in TONES:
                errors.append(f"{key}[{j}].tone은 up/down/flat 중 하나")

    if cm.get("date") != date:
        errors.append(f"date가 {date}가 아님 ({cm.get('date')})")
    W = cm.get("wind") or {}
    need_str(W, "headline", "wind", LIMITS["wind.headline"])
    if W.get("verdict"):   # 총평은 Bridge Wind에서 숨김 — 비워도 됨(12/2 O-seoks-코멘트관점)
        need_str(W, "verdict", "wind", LIMITS["wind.verdict"])
    G = W.get("guide")
    if not isinstance(G, dict):
        errors.append("wind.guide 없음 ({buy, hold, watch})")
    else:
        for k in ("buy", "hold", "watch"):
            need_str(G, k, "wind.guide", LIMITS["guide"])
    points(W.get("points"), "wind.points")
    SC = W.get("scenarios")
    if not isinstance(SC, list) or not 2 <= len(SC) <= 4:
        errors.append("wind.scenarios: 2~4개 {tone,if,then} 목록이어야 함")
    else:
        for j, x in enumerate(SC):
            need_str(x, "if", f"wind.scenarios[{j}]", LIMITS["scen"])
            need_str(x, "then", f"wind.scenarios[{j}]", LIMITS["scen"])
            if x.get("tone") not in TONES:
                errors.append(f"wind.scenarios[{j}].tone은 up/down/flat 중 하나")
    M = cm.get("market") or {}
    mh = need_str(M, "headline", "market", LIMITS["market.headline"])
    if cm.get("oneliner") != mh:
        errors.append("oneliner는 market.headline과 같아야 함")
    cards = M.get("cards")
    if not isinstance(cards, list) or not 4 <= len(cards) <= 8:
        errors.append("market.cards: 4~8장이어야 함")
    else:
        for j, cd in enumerate(cards):
            if cd.get("tone") not in TONES:
                errors.append(f"market.cards[{j}].tone은 up/down/flat 중 하나")
            for k in ("tag", "title", "num", "back"):
                need_str(cd, k, f"market.cards[{j}]", LIMITS[f"card.{k}"])
    # 종합의견·결론·판단 보조는 Bridge Wind에서 숨김 — 비워도 됨(화면이 자동 문장으로 채움, 12/2 O-seoks-코멘트관점). 쓰면 형식만 본다
    for k in ("tc_summary", "lq_summary"):
        if cm.get(k):
            need_str(cm, k, "", LIMITS[k])
    for k in ("tc_conclusion", "lq_conclusion"):
        if cm.get(k):
            need_str(cm, k, "", LIMITS["conclusion"])
    Q = cm.get("quad")
    if Q in (None, "", []):
        pass
    elif isinstance(Q, str):
        errors.append("quad: 문장 하나씩 나눈 목록(4~6개)이어야 함 — 화면에 1. 2. 3. 4.로 나옴")
    elif not isinstance(Q, list) or not 4 <= len(Q) <= 6 or not all(isinstance(x, str) and x.strip() for x in Q):
        errors.append("quad: 4~6개 문장 목록이어야 함")
    else:
        for j, x in enumerate(Q):
            if len(x) > LIMITS["quad.item"]:
                warns.append(f"quad[{j}] {len(x)}자 (권장 {LIMITS['quad.item']}자 이하)")
            if len(sentences(x)) > 1:
                warns.append(f"quad[{j}]: 한 항목에 문장이 {len(sentences(x))}개 — 한 항목에 한 문장")
    for k in ("tc", "lq"):
        need_str(cm, k, "")
    points(cm.get("tc_points"), "tc_points")
    points(cm.get("lq_points"), "lq_points")
    F = cm.get("features")
    want = [r["t"] for r in (board or {}).get("features") or []]
    if want:
        if not isinstance(F, dict):
            errors.append("features 없음")
        else:
            for t in want:
                if t not in F:
                    errors.append(f"features.{t} 없음 (대표 신고가)")
            for t, e in F.items():
                if t not in want:
                    warns.append(f"features.{t}: 오늘 대표 신고가가 아님")
                    continue
                for k in FEAT_KEYS:
                    need_str(e, k, f"features.{t}", LIMITS["feature.tag" if k == "tag" else "feature"])
                # why(2026-12-02 20:34 선생님 "왜 이게 신고가인지 포인트를 2~3줄"): 2~3문장, 매매 권유 금지. 첫 주는 없으면 경고(화면은 가격 자료로 대신 씀)
                wy = str(e.get("why") or "").strip()
                if not wy:
                    warns.append(f"features.{t}.why 없음 — '왜 신고가인가' 2~3문장(FABLE.md)")
                else:
                    if len(wy) > 230:
                        warns.append(f"features.{t}.why {len(wy)}자 — 230자 안으로")
                    if wy.count(".") + wy.count("다.") // 2 < 2 and len(wy) < 80:
                        warns.append(f"features.{t}.why 너무 짧음 — 2~3문장")
                    if ADVICE.search(wy):
                        errors.append(f"features.{t}.why: 매매 권유 문장 금지 — 왜 신고가에 닿았는지(재료·가격)만")
                for k in ("point", "caution"):   # 12/2 21:04 선생님: 주의·포인트도 사실만("신고가 근처라 하루 변동이 큽니다"처럼)
                    if ADVICE.search(str(e.get(k, ""))):
                        errors.append(f"features.{t}.{k}: 매매 권유 문장 금지 — 사실만(예: '신고가 근처라 하루 변동이 큽니다')")
                for k in ("e1", "e2"):   # 선생님 지시 2026-11-26: 실적은 검색해서 채운다
                    if "확인된 자료가 없" in str(e.get(k, "")) or "자료가 없어" in str(e.get(k, "")):
                        errors.append(f"features.{t}.{k}: '확인된 자료가 없음' 금지 — 자료 묶음의 대표_신고가_실적을 쓸 것")

    # 정보 없는 문장 금지(2026-12-10 석스님 "정보를 주지 못하는 내용은 첨가할 이유가 없어")
    NOINFO = re.compile(r"확인된 (보도|자료|기사)가 없|(원인|이유)(은|는) (확인되지|확인된 보도가 없|알려지지|나오지)|뚜렷한 (개별 )?뉴스|확인하지 못했|확인 못 ?했|원인을 (찾지|확인하지) 못")
    def _walk(o, p=""):
        if isinstance(o, dict):
            for k, v in o.items():
                if not str(k).startswith("_"):
                    yield from _walk(v, f"{p}.{k}" if p else str(k))
        elif isinstance(o, list):
            for i, v in enumerate(o):
                yield from _walk(v, f"{p}[{i}]")
        elif isinstance(o, str):
            yield p, o
    for _p, _s in _walk(cm):
        if _p.startswith("revised"):
            continue
        _m = NOINFO.search(_s)
        if _m:
            errors.append(f"{_p}: 정보 없는 문장 금지('{_m.group(0)}') — 원인을 모르면 그 문장·종목을 뺄 것")

    # 회사 설명 누락
    notes = {}
    try:
        notes = json.load(open(os.path.join(DATA, "notes", "companies.json"), encoding="utf-8"))
    except (OSError, ValueError) as e:
        errors.append(f"companies.json을 읽을 수 없음: {e}")
    miss = []
    for key in ("features", "top40", "gainers", "losers", "mega"):
        for r in (board or {}).get(key) or []:
            if not (notes.get(r["t"]) or {}).get("desc") and r["t"] not in miss:
                miss.append(r["t"])
    if miss:
        warns.append("회사 설명 없음: " + ", ".join(miss))

    # 단정적 표현 · 뜬구름 표현
    for p, s in walk_strings(cm):
        for w in STRONG:
            if w in s:
                warns.append(f"{p}: '{w}' — 단정적 지시/표기 금지 표현")
        for w in VAGUE:
            if w in s:
                warns.append(f"{p}: '{w}' — 뜬구름 표현, 숫자 기준과 행동으로 바꿀 것")

    # 코멘트 관점: 핵심·심리·유동성 코멘트에 매매 권유 문장 금지, 과거 성적은 접음
    for p, s in walk_strings(cm):
        if not PTS.match(p):
            continue
        m = ADVICE.search(s)
        if m:
            errors.append(f"{p}: '{m.group(0).strip()}' — 코멘트에 매매 권유 금지(무엇을 볼까·무슨 뜻인가로, 판단은 Bridge Brief)")
        for w in PAST:
            if w in s:
                warns.append(f"{p}: '{w}' — 코멘트에서 과거 성적 이야기는 접음(오늘 볼 숫자·문턱과 그 뜻으로)")
                break
        if "트렌드캐치" in s:
            warns.append(f"{p}: '트렌드캐치' — 새 글은 '심리'로")
        # 12/9 14:30 석스님 "그 수치를 다시 한번 그대로 읽어줄거면 의미가 없어.. 칸만 아까움": 코멘트는 해석만
        if "문턱" in s:
            errors.append(f"{p}: '문턱' — 내부 말 금지, '이 선을 넘으면 …' 식 뜻으로")
        if p.endswith(".t") or p.endswith(".h"):
            nn = count_nums(s)
            ss = max(1, len(sentences(s)))
            if (p.endswith(".h") and nn >= 2) or (p.endswith(".t") and nn > ss):
                errors.append(f"{p}: 숫자 {nn}개 — 화면에 보이는 숫자를 되읽지 말고 뜻만(문장당 숫자 1개 이하, 제목은 1개 이하)")
            if s.startswith("오늘 볼 숫자"):
                errors.append(f"{p}: '오늘 볼 숫자는 …' 되읽기 시작 금지 — 뜻부터")

    # 12/11 외부 검수 — 화면 글에 치환 안 된 내부 표식(⟦…⟧ 자리표·{{…}}·단독 n숫자)이 남으면 발행 못 하게 막는다
    # (12/10 '앞으로 이렇게 되면' 첫 문장에 ⟦r:유동성/값|1⟧가 그대로 나간 사고). `_`로 시작하는 칸(_num 원본)은 화면 밖이라 제외.
    for p, s in walk_strings(cm):
        m = re.search(r"⟦|⟧|\{\{|\}\}|(?<![A-Za-z0-9_])n\d{1,3}(?![A-Za-z0-9가-힣])", s)
        if m:
            errors.append(f"{p}: 치환 안 된 내부 표식 '{m.group(0)}' — 화면에 그대로 나가는 글입니다(numbind render로 채우거나 값으로 고칠 것) '{s[max(0, m.start() - 12): m.end() + 14]}'")
    # 숫자 대조 — 12/9 14:30 석스님 "일간지가 수치를 틀리면 답이 없다"(허브 일감 수치-코드화-전수):
    # 화면 숫자 칸(SCREEN_NUM)에서 자료 묶음에 없는 숫자 = 오류(판을 내보내기 전에 고침), 다른 글 칸은 경고.
    unverified, unv_screen = [], []
    if brief:
        pool = set(walk_numbers(brief)) | set(walk_numbers(board or {}))
        for p, s in walk_strings(cm):
            if p in ("date", "author") or p.startswith("revised"):
                continue
            for x, d, pos in nums_in(s):
                if not matches(x, d, pool):
                    ctx = s[max(0, pos - 14): pos + 16].replace("\n", " ")
                    unverified.append(f"{p}: {x:g} … '{ctx}'")
                    if SCREEN_NUM.match(p):
                        unv_screen.append(f"{p}: {x:g} … '{ctx}'")
    for u in unv_screen:
        errors.append(f"화면 숫자 칸에 자료 묶음에 없는 숫자 — {u} (자료에 있는 값으로 고치거나 빼기, 숫자판 값이면 numbind 자리표)")
    if unverified:
        warns.append(f"자료 묶음에서 찾지 못한 숫자 {len(unverified)}개 (화면 숫자 칸 {len(unv_screen)}개는 오류 — 나머지는 근거 확인)")
    if not cm.get("_num"):
        warns.append("숫자 자리표 없음 — 저장 전에 python3 scripts/numbind.py bind <날짜> (숫자판 숫자를 코드 칸으로 묶음, 늦은 최종값이 오면 코드가 다시 채움)")
    # 문장 가독성 · 문단 모양
    rd, rsum = readability(cm)
    if rd:
        warns.append(f"가독성 경고 {len(rd)}건 (readability 목록 — 문장을 나누거나 다듬어 모두 고칠 것)")
    rep = {"ok": not errors, "file": os.path.relpath(path, ROOT), "errors": errors, "warnings": warns, "unverified_numbers": unverified,
           "readability": rd, "readability_summary": rsum}
    if tidied is not None:
        rep["tidy_fixed_fields"] = tidied
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
