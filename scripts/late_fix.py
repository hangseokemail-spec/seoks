"""06:20 숫자판 다시 만들기 뒤 해석의 VIX·10년물 숫자 맞추기 (허브 주문 O-hq-12월2일준비 ③, 2026-12-01).

12/1 사고: 06:05 숫자판은 VIX 마감 직후 값(21.82, 최종 21.96)과 FRED 이틀 전 10년물(4.85)을 실었다. 이제 서버 06:20 회차가
VIX 최종값(16:15 ET)·야후 ^TNX 그날 종가로 숫자판을 다시 만든다(actions_run.py auto의 refresh). 그런데 Fable은 06:15 자료 묶음
(data/raw/brief_<날짜>.json)으로 해석을 쓰므로, 해석 안의 옛 숫자를 새 숫자판 값으로 코드가 바꾼다(문장은 그대로 — 숫자만).

  python3 scripts/late_fix.py <미국 날짜>        # 8-b 해석 푸시 직전, git pull 뒤
바꾼 것은 화면에 그대로 나간다(해석을 올리기 전이라 수정판 아님). 등락 방향이 바뀌면 바꾸지 않고 알려 준다(문장은 Fable 몫).
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
WORDS = {"vix": ("VIX", "공포지수", "변동성"), "us10y": ("10년물", "10년 만기", "국채 금리", "국채금리")}


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def walk(x, fn):
    if isinstance(x, dict):
        return {k: walk(v, fn) for k, v in x.items()}
    if isinstance(x, list):
        return [walk(v, fn) for v in x]
    if isinstance(x, str):
        return fn(x)
    return x


def sub(s, old, new, words, unit=""):
    if not any(w in s for w in words):
        return s
    return re.sub(r"(?<![\d.,])" + re.escape(old) + (r"(?![\d])" if not unit else re.escape(unit)), new + unit, s)


def main(date):
    try:
        brief = jl(os.path.join(DATA, "raw", f"brief_{date}.json"))
        board = jl(os.path.join(DATA, "board", f"{date}.json"))
    except FileNotFoundError as e:
        print(json.dumps({"ok": True, "skip": f"파일 없음: {os.path.basename(e.filename)}"}, ensure_ascii=False))
        return 0
    bi = ((brief.get("현황판") or {}).get("지수")) or {}
    ni = board.get("indices") or {}
    reps, warn = [], []
    o, n = bi.get("vix") or {}, ni.get("vix") or {}
    if o.get("종가") is not None and n.get("close") is not None and f"{o['종가']:.2f}" != f"{n['close']:.2f}":
        reps.append(("vix", f"{o['종가']:.2f}", f"{n['close']:.2f}", ""))
        if o.get("등락%") is not None and n.get("chg") is not None:
            if (o["등락%"] > 0) == (n["chg"] > 0):
                reps.append(("vix", f"{abs(o['등락%']):.2f}", f"{abs(n['chg']):.2f}", "%"))
            else:
                warn.append(f"VIX 등락 방향이 바뀜({o['등락%']:+.2f}% → {n['chg']:+.2f}%) — 해당 문장은 Fable에 고치게 한다")
    o, n = bi.get("us10y") or {}, ni.get("us10y") or {}
    if o.get("금리%") is not None and n.get("close") is not None and f"{o['금리%']:.2f}" != f"{n['close']:.2f}":
        reps.append(("us10y", f"{o['금리%']:.2f}", f"{n['close']:.2f}", ""))
        if o.get("전일대비_bp") is not None and n.get("chg_bp") is not None and o["전일대비_bp"] != n["chg_bp"]:
            warn.append(f"10년물 하루 변화 {o['전일대비_bp']:+g}bp → {n['chg_bp']:+g}bp — bp 숫자가 해석에 있으면 확인")
    if not reps:
        print(json.dumps({"ok": True, "changed": 0, "warn": warn, "note": "자료 묶음과 새 숫자판의 VIX·10년물이 같음"}, ensure_ascii=False))
        return 0
    a = (ni.get("us10y") or {}).get("asof") or ""
    ud = f"{int(a[5:7])}/{int(a[8:10])}" if len(a) == 10 and "us10y" in {r[0] for r in reps} else ""
    cp = os.path.join(DATA, "comments", f"{date}.json")
    count = {"n": 0}

    def fix(s):
        t = s
        for k, old, new, unit in reps:
            t = sub(t, old, new, WORDS[k], unit)
        if ud and any(w in t for w in WORDS["us10y"]):   # '4.92%(11/25 기준)'처럼 숫자 바로 뒤 기준일도 새 관측일로
            t = re.sub(r"(?<![\d.])(" + re.escape(f"{ni['us10y']['close']:.2f}") + r"%?\s*[(（]\s*)\d{1,2}/\d{1,2}", r"\g<1>" + ud, t)
        if t != s:
            count["n"] += 1
        return t
    if os.path.exists(cp):
        c = jl(cp)
        c2 = walk(c, fix)
        with open(cp, "w", encoding="utf-8") as f:
            json.dump(c2, f, ensure_ascii=False, indent=1)
    # 자료 묶음도 새 값으로(check_comments.py 숫자 대조가 새 숫자를 '못 찾은 숫자'로 보지 않게)
    if "vix" in {r[0] for r in reps}:
        bi["vix"].update({"종가": ni["vix"]["close"], "등락%": ni["vix"].get("chg")})
    if "us10y" in {r[0] for r in reps}:
        bi["us10y"].update({"금리%": ni["us10y"]["close"], "전일대비_bp": ni["us10y"].get("chg_bp"), "기준일": ni["us10y"].get("asof")})
    with open(os.path.join(DATA, "raw", f"brief_{date}.json"), "w", encoding="utf-8") as f:
        json.dump(brief, f, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": True, "changed": count["n"], "rules": [f"{k} {a}{u}→{b}{u}" for k, a, b, u in reps], "warn": warn}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1]))
