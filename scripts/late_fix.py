"""06:20 숫자판 다시 만들기 뒤 해석 속 숫자를 새 숫자판 값으로 맞추기.

처음(O-hq-12월2일준비 ③, 2026-12-01)은 VIX·10년물만 맞췄다. 12/2 아침 06:20 refresh가 VIX뿐 아니라 시장체력(오른·내린 종목,
50일·200일선 위 비율, 신고가·신저가 수)·달러인덱스·신고가 수·대표 신고가 목록까지 바꿔 해석 숫자 21개가 어긋났다(수정판 06:39).
그래서 이제 **자료 묶음에 들어간 숫자판 숫자 전부**를 새 숫자판과 대조한다(허브 신호 편지 20261202-0645 — 제안 A).

- 옛 값의 출처는 둘: 첫 숫자판 사본 `data/raw/brief_<날짜>.board.json`(brief.py가 그날 처음 묶을 때 읽은 숫자판을 한 번 남김 —
  Fable이 실제로 읽은 값)과 지금 자료 묶음 `brief_<날짜>.json`의 현황판. 자료 묶음을 06:20 뒤에 다시 만들어도(12/2 06:21처럼) 첫 값으로 대조한다.
- 바꾸는 범위(숫자판 칸): 지수 8개(종가·등락%·10년물 금리·bp), 시장체력(오른·내린 종목 수, 50일·200일선 위 %, 신고가·신저가 수),
  신고가 수·S&P 500 신고가 수, 섹터 등락·상승 비율, 강한·약한 산업 등락, 신고가 TOP40 섹터 분포(개수·%), 종목 등락%(강세·약세·시총 상위·
  신고가 TOP40·대표 신고가·산업 대표 종목). **그 지표·섹터·산업·티커 이름이 든 문장 안에서만**, 개수는 '개·종목·곳·건' 앞, 비율·등락은 '%' 앞만.
  숫자판 밖 숫자(유동성·트렌드캐치 자료 등)는 06:20에 바뀌지 않으므로 대상이 아니다.
- 등락 방향이 바뀐 등락%·bp는 바꾸지 않고 warn(문장은 Fable 몫). 대표 신고가 목록 차이도 warn(종목 설명은 새로 쓸 수 없음).
- 바꾼 뒤 지금 자료 묶음도 새 값으로 고친다(check_comments.py 숫자 대조가 새 숫자를 '못 찾은 숫자'로 보지 않게).

  python3 scripts/late_fix.py <미국 날짜>        # 8-b 해석 푸시 직전, git pull 뒤
바꾼 것은 화면에 그대로 나간다(해석을 올리기 전이라 수정판 아님).
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

IDX_WORDS = {
    "spx": ("S&P", "에스앤피", "S＆P"), "ixic": ("나스닥",), "dji": ("다우",), "ndx": ("나스닥100", "나스닥 100"),
    "kospi": ("코스피",), "vix": ("VIX", "공포지수", "변동성"), "dxy": ("달러인덱스", "달러 인덱스", "달러지수", "DXY", "달러"),
    "us10y": ("10년물", "10년 만기", "국채 금리", "국채금리"),
}
# 시장체력(board.breadth) 칸: (단위, 문맥 낱말)
BREADTH = {
    "adv": ("cnt", ("오른", "올랐", "상승")), "dec": ("cnt", ("내린", "내렸", "하락")),
    "nh": ("cnt", ("신고가",)), "nl": ("cnt", ("신저가",)),
    "above50": ("pct", ("50일",)), "above200": ("pct", ("200일",)),
    "sp500_above50": ("pct", ("50일",)), "sp500_above200": ("pct", ("200일",)),
}
CNT_UNIT = r"(?=\s*(?:개|종목|곳|건))"
PCT_UNIT = r"(?=\s*%)"
BP_UNIT = r"(?=\s*bp)"


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def walk(x, fn):
    if isinstance(x, dict):
        return {k: (v if k == "_num" else walk(v, fn)) for k, v in x.items()}   # 자리표 원본은 numbind 몫
    if isinstance(x, list):
        return [walk(v, fn) for v in x]
    if isinstance(x, str):
        return fn(x)
    return x


def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def forms_float(o, n, decs=(2, 1)):
    """같은 모양(소수 자리·쉼표)으로 옛 값 → 새 값 짝들."""
    out = []
    for d in decs:
        for c in ("", ","):
            a, b = format(o, f"{c}.{d}f"), format(n, f"{c}.{d}f")
            if a != b:
                out.append((a, b))
    return out


def forms_int(o, n):
    o, n = int(round(o)), int(round(n))
    if o == n:
        return []
    return [(format(o, ","), format(n, ",")), (str(o), str(n))]


def sign_ok(o, n):
    return o == 0 or n == 0 or (o > 0) == (n > 0)


def build_rules(old, board, ko=None):
    """old·board = 숫자판 두 벌(같은 모양). 반환: 규칙 [(옛 글자, 새 글자, 뒤 조건, 문맥 낱말, 이름)], warn."""
    rules, warn = [], []
    ko = ko or {}
    oi, ni = old.get("indices") or {}, board.get("indices") or {}
    for k, words in IDX_WORDS.items():
        o, n = oi.get(k) or {}, ni.get(k) or {}
        if not o or not n:
            continue
        oc, nc = num(o.get("close")), num(n.get("close"))
        if oc is not None and nc is not None:
            for a, b in forms_float(oc, nc, (3, 2, 1) if k == "dxy" else (2,)):   # 달러인덱스는 104.762·104.76·104.8 다 쓴다
                rules.append((a, b, "", words, k))
        if k == "us10y":
            ob, nb = num(o.get("chg_bp")), num(n.get("chg_bp"))
            if ob is not None and nb is not None and ob != nb:
                if sign_ok(ob, nb):
                    rules.append((f"{abs(ob):g}", f"{abs(nb):g}", BP_UNIT, words, "us10y_bp"))
                else:
                    warn.append(f"10년물 하루 변화 방향이 바뀜({ob:+g}bp → {nb:+g}bp) — bp 숫자가 든 문장은 Fable에 고치게 한다")
            continue
        og, ng = num(o.get("chg")), num(n.get("chg"))
        if og is not None and ng is not None and f"{og:.2f}" != f"{ng:.2f}":
            if sign_ok(og, ng):
                for a, b in forms_float(abs(og), abs(ng)):
                    rules.append((a, b, PCT_UNIT, words, k + "_chg"))
            else:
                warn.append(f"{k} 등락 방향이 바뀜({og:+.2f}% → {ng:+.2f}%) — 해당 문장은 Fable에 고치게 한다")
    ob, nb = old.get("breadth") or {}, board.get("breadth") or {}
    for key, (kind, words) in BREADTH.items():
        o, n = num(ob.get(key)), num(nb.get(key))
        if o is None or n is None:
            continue
        if kind == "cnt":
            for a, b in forms_int(o, n):
                rules.append((a, b, CNT_UNIT, words, "breadth." + key))
        else:
            for a, b in forms_float(o, n, (1,)):
                rules.append((a, b, PCT_UNIT, words, "breadth." + key))
    for nk in ("nh_total", "nh_sp500"):
        o, n = num(old.get(nk)), num(board.get(nk))
        if o is not None and n is not None:
            for a, b in forms_int(o, n):
                rules.append((a, b, CNT_UNIT, ("신고가",), nk))

    def chg_rule(o, n, words, name, decs=(2, 1)):
        o, n = num(o), num(n)
        if o is None or n is None or f"{o:.2f}" == f"{n:.2f}":
            return
        if sign_ok(o, n):
            for a, b in forms_float(abs(o), abs(n), decs):
                rules.append((a, b, PCT_UNIT, words, name))
        else:
            warn.append(f"{name} 등락 방향이 바뀜({o:+.2f}% → {n:+.2f}%) — 해당 문장은 Fable에 고치게 한다")

    # 섹터 등락(이름) · 강한·약한 산업(영문·한글 이름) · 신고가 TOP40 섹터 분포(이름: 개수·%)
    def by(lst, key="name"):
        return {r.get(key): r for r in lst or [] if isinstance(r, dict) and r.get(key)}
    os_, ns_ = by(old.get("sector_perf")), by(board.get("sector_perf"))
    for nm, n in ns_.items():
        o = os_.get(nm)
        if o:
            chg_rule(o.get("chg"), n.get("chg"), (nm,), "sector." + nm)
            ou, nu = num(o.get("up_pct")), num(n.get("up_pct"))
            if ou is not None and nu is not None:
                for a, b in forms_float(ou, nu, (1,)):
                    rules.append((a, b, PCT_UNIT, (nm,), "sector_up." + nm))
    for key in ("ind_top", "ind_bottom"):
        oo, nn = by(old.get(key)), by(board.get(key))
        for nm, n in nn.items():
            o = oo.get(nm)
            if o:
                chg_rule(o.get("chg"), n.get("chg"), tuple(w for w in (nm, ko.get(nm)) if w), "ind." + nm)
    os_, ns_ = by(old.get("sectors")), by(board.get("sectors"))
    for nm, n in ns_.items():
        o = os_.get(nm)
        if o:
            for a, b in forms_int(num(o.get("count")) or 0, num(n.get("count")) or 0):
                rules.append((a, b, CNT_UNIT, (nm,), "nh_sectors." + nm))
            oc, nc = num(o.get("pct")), num(n.get("pct"))
            if oc is not None and nc is not None:
                for a, b in forms_float(oc, nc, (1, 0)):   # '16개(40%)'처럼 정수로도 쓴다
                    rules.append((a, b, PCT_UNIT, (nm,), "nh_sectors." + nm))

    # 종목 등락%(강세주·약세주·시총 상위·신고가 TOP40·대표 신고가·신고가 목록·산업 대표 종목) — 그 티커가 든 문장에서만
    def tick_chg(bd):
        m = {}
        for key in ("gainers", "losers", "mega", "top40", "features", "nh_list"):
            for r in bd.get(key) or []:
                if isinstance(r, dict) and r.get("t") and num(r.get("chg")) is not None:
                    m.setdefault(r["t"], r["chg"])
        for key in ("ind_top", "ind_bottom"):
            for r in bd.get(key) or []:
                for x in (r.get("tops") or []) if isinstance(r, dict) else []:
                    if isinstance(x, dict) and x.get("t") and num(x.get("chg")) is not None:
                        m.setdefault(x["t"], x["chg"])
        return m
    ot, nt = tick_chg(old), tick_chg(board)
    for t, n in nt.items():
        if t in ot:
            chg_rule(ot[t], n, ("@T:" + t,), "tick." + t)
    # 대표 신고가 목록 차이(바꾸지 않고 알림)
    of = [r.get("t") for r in old.get("features") or [] if isinstance(r, dict)]
    nf = [r.get("t") for r in board.get("features") or [] if isinstance(r, dict)]
    if of and nf and of != nf:
        gone, new = [t for t in of if t not in nf], [t for t in nf if t not in of]
        if gone or new:
            warn.append(f"대표 신고가 목록이 바뀜 — 빠짐 {','.join(gone) or '없음'} · 새로 {','.join(new) or '없음'}"
                        " (빠진 종목 문단은 Fable에 고치게 하거나 수정판으로)")
    return rules, warn


def brief_as_board(hb):
    """첫 숫자판 사본이 없을 때: 자료 묶음 '현황판'을 숫자판 모양으로(지수·시장체력·신고가 수·섹터·산업만)."""
    ind = {}
    for k, e in (hb.get("지수") or {}).items():
        ind[k] = {"close": e.get("금리%"), "chg_bp": e.get("전일대비_bp")} if k == "us10y" else {"close": e.get("종가"), "chg": e.get("등락%")}
    tk = lambda lst: [{"t": r.get("t"), "chg": r.get("등락%")} for r in lst or [] if isinstance(r, dict)]
    return {"indices": ind, "breadth": hb.get("시장체력") or {}, "nh_total": hb.get("신고가_수"), "nh_sp500": hb.get("신고가_S&P500_수"),
            "sector_perf": hb.get("섹터_등락"), "ind_top": hb.get("강한_산업"), "ind_bottom": hb.get("약한_산업"),
            "sectors": hb.get("신고가_TOP40_섹터분포"), "gainers": tk(hb.get("S&P500_강세주")), "losers": tk(hb.get("S&P500_약세주")),
            "mega": tk(hb.get("시총_상위")), "top40": tk(hb.get("신고가_TOP40")), "features": tk(hb.get("대표_신고가"))}


def has(p, w):
    if w.startswith("@T:"):
        return re.search(r"(?<![A-Za-z])" + re.escape(w[3:]) + r"(?![A-Za-z])", p) is not None
    return w in p


SENT = re.compile(r"(?<=[.!?。…])(\s+)")


def apply(s, rules, hit):
    """문장마다, 그 지표 낱말이 든 문장에서만 옛 숫자 → 새 숫자(한 번에 — 바꾼 숫자를 다시 바꾸지 않음)."""
    parts = SENT.split(s)
    out = []
    for p in parts:
        if not p.strip():
            out.append(p)
            continue
        live = [r for r in rules if any(has(p, w) for w in r[3])]
        if not live:
            out.append(p)
            continue
        toks = {}
        t = p
        for i, (a, b, after, _w, name) in enumerate(live):
            pat = r"(?<![\d.,])" + re.escape(a) + r"(?![\d])" + after
            tok = f"\x00{i}\x00"
            t2 = re.sub(pat, tok, t)
            if t2 != t:
                toks[tok] = b
                hit.add(name)
                t = t2
        for tok, b in toks.items():
            t = t.replace(tok, b)
        out.append(t)
    return "".join(out)


def update_brief(brief, board):
    hb = brief.get("현황판") or {}
    bi, ni = hb.get("지수") or {}, board.get("indices") or {}
    for k, e in bi.items():
        n = ni.get(k) or {}
        if not n:
            continue
        if k == "us10y":
            e.update({"금리%": n.get("close"), "전일대비_bp": n.get("chg_bp")})
        else:
            e.update({"종가": n.get("close"), "등락%": n.get("chg")})
        if n.get("asof"):
            e["기준일"] = n["asof"]
    if board.get("breadth"):
        hb["시장체력"] = board["breadth"]
    hb["신고가_수"], hb["신고가_S&P500_수"] = board.get("nh_total"), board.get("nh_sp500")
    brief["late_fix_새숫자판"] = board   # check_comments.py 숫자 대조가 새 숫자를 찾게(묶음 안 숫자 전부가 대조 대상)


def main(date):
    raw = os.path.join(DATA, "raw")
    try:
        brief = jl(os.path.join(raw, f"brief_{date}.json"))
        board = jl(os.path.join(DATA, "board", f"{date}.json"))
    except FileNotFoundError as e:
        print(json.dumps({"ok": True, "skip": f"파일 없음: {os.path.basename(e.filename)}"}, ensure_ascii=False))
        return 0
    # 12/19 허브 O-hq-편지묶음-1219 ⑤(편지 20261217-0635): 06:20 숫자판·재계산 뒤 자료 묶음(r: 자리표 원천 — 풍향계·유동성 값)을 먼저 새로 만든다.
    # 옛 묶음 그대로 render하면 해석에 풍향계 46.0(새 값 47.0)이 남았다. 첫 숫자판 사본(brief_<날짜>.board.json)은 brief.py가 덮지 않아 옛 값 대조는 그대로.
    try:
        import subprocess
        rb = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "brief.py"), date],
                            cwd=ROOT, capture_output=True, text=True, timeout=180)
        if rb.returncode == 0:
            brief = jl(os.path.join(raw, f"brief_{date}.json"))
    except Exception:  # noqa: BLE001 — 못 만들면 옛 묶음으로 계속
        pass
    # 12/9 수치 코드화: 자리표로 묶인 칸(numbind.py, 코멘트 `_num`)은 코드가 새 숫자판으로 먼저 다시 채운다 — 아래 글 고치기는 나머지만
    nbr = None
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import numbind
        nbr = numbind.render(date, note=None)
    except Exception as e:  # noqa: BLE001 — 자리표가 없거나 깨져도 아래 옛 방식은 돈다
        nbr = {"ok": False, "error": f"{type(e).__name__}: {e}"[:200]}
    olds = []
    sp = os.path.join(raw, f"brief_{date}.board.json")
    if os.path.exists(sp):
        try:
            olds.append(("첫 숫자판", jl(sp)))
        except ValueError:
            pass
    hb = brief.get("현황판") or {}
    olds.append(("지금 묶음", brief_as_board(hb)))
    ko = {r.get("name"): r.get("한글") for key in ("강한_산업", "약한_산업") for r in hb.get(key) or [] if isinstance(r, dict) and r.get("한글")}
    rules, warn, seen = [], [], set()
    for _src, old in olds:
        r, w = build_rules(old, board, ko)
        for x in r:
            key = x[:3] + (x[4],)
            if key not in seen:
                seen.add(key)
                rules.append(x)
        for m in w:
            if m not in warn:
                warn.append(m)
    if not rules:
        print(json.dumps({"ok": True, "changed": 0, "warn": warn, "numbind_render": (nbr or {}).get("changed"),
                          "note": f"자료 묶음({'·'.join(s for s, _ in olds)})과 새 숫자판의 숫자가 같음"}, ensure_ascii=False))
        return 0
    ni = board.get("indices") or {}
    a = (ni.get("us10y") or {}).get("asof") or ""
    ud = f"{int(a[5:7])}/{int(a[8:10])}" if len(a) == 10 and any(r[4] == "us10y" for r in rules) else ""
    cp = os.path.join(DATA, "comments", f"{date}.json")
    count, hit = {"n": 0}, set()

    def fix(s):
        t = apply(s, rules, hit)
        if ud and any(w in t for w in IDX_WORDS["us10y"]):   # '4.92%(11/25 기준)'처럼 숫자 바로 뒤 기준일도 새 관측일로
            t = re.sub(r"(?<![\d.])(" + re.escape(f"{ni['us10y']['close']:.2f}") + r"%?\s*[(（]\s*)\d{1,2}/\d{1,2}", r"\g<1>" + ud, t)
        if t != s:
            count["n"] += 1
        return t
    left = []
    if os.path.exists(cp):
        c = jl(cp)
        c2 = walk(c, fix)
        with open(cp, "w", encoding="utf-8") as f:
            json.dump(c2, f, ensure_ascii=False, indent=1)
        # 바꾸지 못한 옛 숫자(종목을 한글 이름으로만 쓴 문장 등) — 해석에 그대로 남아 있으면 알림(사람·Fable이 확인)
        text = json.dumps(c2, ensure_ascii=False)
        for a, b, after, _w, name in rules:
            if name in hit or not after:
                continue
            if re.search(r"(?<![\d.,])" + re.escape(a) + r"(?![\d])" + after, text):
                m = f"{name.replace('tick.', '')} {a}→{b}"
                if m not in left:
                    left.append(m)
    if left:
        warn.append("못 바꾼 옛 숫자가 해석에 남음(문장에 이름이 없어 자동으로 못 바꿈 — 같은 값인지 보고 고치기): " + " · ".join(left[:12]))
    update_brief(brief, board)
    with open(os.path.join(raw, f"brief_{date}.json"), "w", encoding="utf-8") as f:
        json.dump(brief, f, ensure_ascii=False, indent=1)
    nbb = None
    if nbr is not None and "numbind" in sys.modules and count["n"]:
        try:   # 글 고치기가 바꾼 칸은 자리표를 다시 묶어 둔다(다음 render가 '바뀐 칸'으로 건너뛰지 않게)
            nbb = {k: v for k, v in sys.modules["numbind"].bind(date).items() if k in ("ok", "fields", "bound")}
        except Exception as e:  # noqa: BLE001
            nbb = {"ok": False, "error": f"{type(e).__name__}: {e}"[:200]}
    print(json.dumps({"ok": True, "changed": count["n"], "fields": sorted(hit),
                      "rules": len(rules), "sources": [s for s, _ in olds], "warn": warn,
                      "numbind": {"render": {k: nbr.get(k) for k in ("changed", "stale", "missing", "error") if nbr and k in nbr}, "rebind": nbb}},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1]))
