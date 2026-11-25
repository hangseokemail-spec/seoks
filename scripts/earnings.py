"""대표 신고가 종목의 최근 실적 저장소 (선생님 지시 2026-11-26: "최근 실적은 확인된 자료가 없다고 하지 말고 간단하게 검색해서 적어줘").

한 번 찾은 실적은 data/notes/earnings.json에 남겨 두고, 다음 분기 실적이 나올 때까지(발표일로부터 100일) 다시 검색하지 않는다.

  python3 scripts/earnings.py need <날짜>    → 오늘 대표 신고가 중 실적을 새로 찾아야 할 종목(저장된 실적이 없거나 100일 넘음)
  python3 scripts/earnings.py save <날짜>    → data/raw/research_<날짜>.json 의 earnings 를 저장소에 합침
  python3 scripts/earnings.py show <티커…>   → 저장된 실적 보기

저장 형식(티커마다):
  {"period": "2026년 3분기(9월 마감)", "date": "2026-11-05"(실적 발표일), "facts": ["매출 56.0억 달러(+4%)", "조정 EPS 2.71달러(+9%)", "연간 전망 유지"],
   "src": "회사 실적 발표 · Reuters", "url": "…", "checked": "2026-11-26"(확인한 날)}
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
STORE = os.path.join(ROOT, "data", "notes", "earnings.json")
STALE_DAYS = 100


def load_store():
    try:
        return json.load(open(STORE, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_store(s):
    os.makedirs(os.path.dirname(STORE), exist_ok=True)
    with open(STORE, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(s.items())), f, ensure_ascii=False, indent=1)
        f.write("\n")


def features(date):
    try:
        b = json.load(open(os.path.join(ROOT, "data", "board", f"{date}.json"), encoding="utf-8"))
        return [f["t"] for f in b.get("features") or []]
    except (OSError, ValueError):
        return []


def fresh(e, date):
    """저장된 실적이 아직 최신인가: 발표일로부터 100일 안이면 다음 분기 실적 전으로 본다.
    발표일을 모르는 기록(지난 해설에서 옮긴 것)은 확인한 날로부터 30일까지만 쓴다."""
    if not e.get("facts"):
        return False
    try:
        if e.get("date"):
            return (dt.date.fromisoformat(date) - dt.date.fromisoformat(str(e["date"])[:10])).days <= STALE_DAYS
        return (dt.date.fromisoformat(date) - dt.date.fromisoformat(str(e.get("checked"))[:10])).days <= 30
    except (ValueError, TypeError):
        return False


def for_brief(date, research=None):
    """자료 묶음용: 오늘 대표 신고가의 실적(오늘 조사 → 저장소 순)과 아직 없는 종목."""
    s = load_store()
    r = (research or {}).get("earnings") or {}
    out, missing = {}, []
    for t in features(date):
        if t in r and (r[t].get("facts")):
            out[t] = r[t]
        elif t in s and fresh(s[t], date):
            out[t] = s[t]
        else:
            missing.append(t)
    return out, missing


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "need":
        date = a[1]
        s = load_store()
        need = [t for t in features(date) if not (t in s and fresh(s[t], date))]
        print(json.dumps({"date": date, "찾을_종목": need, "저장된_종목": [t for t in features(date) if t not in need]}, ensure_ascii=False))
    elif a[0] == "save":
        date = a[1]
        p = os.path.join(ROOT, "data", "raw", f"research_{date}.json")
        r = json.load(open(p, encoding="utf-8")).get("earnings") or {}
        s = load_store()
        n = 0
        for t, e in r.items():
            if not isinstance(e, dict) or not e.get("facts"):
                continue
            e = dict(e)
            e.setdefault("checked", date)
            s[t] = e
            n += 1
        save_store(s)
        print(json.dumps({"saved": n, "store": len(s)}, ensure_ascii=False))
    elif a[0] == "show":
        s = load_store()
        print(json.dumps({t: s.get(t) for t in a[1:]}, ensure_ascii=False, indent=1))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
