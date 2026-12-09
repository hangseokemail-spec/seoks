"""환율·원자재·코인 차트 데이터베이스 — 원/달러·WTI·금·비트코인 일봉을 data/db/에 쌓는다(키 없음, 야후 일봉).

지휘 본부 주문 O-paper-지표차트(선생님 지시 2026-11-29 11:29 "원달러, 금, 비트코인에 차트 안붙었어. 확인하고 붙여. 앞으로도 계속"):
Seok's Paper 매크로 탭 지표 칸이 이 네 파일로 '차트 ›'를 연다(news/assets/app.js SEOKS 표 usdkrw·wti·gold·btc).

python3 scripts/macro_db.py          매일(서버 작업 seoks-macro-db): 파일이 없으면 2010년부터, 있으면 최근 3개월만 받아
                                     겹치는 날은 새 값으로 고치고 새 날만 붙인다(마지막 하루는 장중 값일 수 있어 다음 실행이 고친다).
python3 scripts/macro_db.py check    네 파일·목록이 맞는지 검사(인터넷 안 씀)

시세는 허브 core/data/prices.py(공동 시세 풀)로 먼저 읽는다 — 풀에 없거나 묵었으면(stale) 아래 fetch()로 야후에서 직접(대비).
(O-hq-공동시세풀-2, 2026-12-09 B 실행기: 그림자 12/5·12/8 네 종목 diff 0) 풀은 끝난 봉만 있어 오늘 장중 값은 넣지 않는다.

날짜는 신문 수집(news-data tools/collect_markets.py hist)과 같게 야후 봉 시각을 한국 시간 날짜로 바꾼 것.
목록(catalog.json)에는 group "macro"로 올린다. chartdb.py build가 목록을 새로 써도 macro 줄은 남긴다.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from chartdb import DB, KST, jload, jsave, now, rv  # noqa: E402

# 열쇠: (야후 기호, 이름, 소수 자리) — news/assets/app.js SEOKS·news-data tools/seoks_series.py SERIES와 같게
SERIES = {
    "usdkrw": ("KRW=X", "원/달러 환율", 2),
    "wti": ("CL=F", "WTI 유가", 2),
    "gold": ("GC=F", "금 선물", 1),
    "btc": ("BTC-USD", "비트코인", 0),
}
START = "2010-01-01"


def fetch(sym, since):
    p1 = int(dt.datetime.fromisoformat(since).replace(tzinfo=dt.timezone.utc).timestamp())
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1={p1}&period2={int(time.time()) + 86400}&interval=1d"
    err = None
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (seoks-macro-db)"})
            with urllib.request.urlopen(req, timeout=30) as r:
                j = json.loads(r.read().decode("utf-8"))
            res = j["chart"]["result"][0]
            ts, cl = res.get("timestamp") or [], res["indicators"]["quote"][0].get("close") or []
            out = {}
            for t, c in zip(ts, cl):
                c = rv(c, 4)
                if c is not None:
                    out[dt.datetime.fromtimestamp(t, KST).strftime("%Y-%m-%d")] = c
            return sorted(out.items())
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3 * (i + 1))
    raise OSError(f"{sym} 야후 일봉 못 받음: {err}")


def hub():
    for b in (os.environ.get("RUNNER_HUB"), os.path.join(ROOT, "..", "hangseokemail-spec.github.io"), os.path.join(ROOT, "..", "hub")):
        if b and os.path.isdir(os.path.join(b, "core", "data")):
            return os.path.abspath(b)
    return None


_P = None


def prices_mod():
    """허브 core/data/prices.py — 서버 풀이 있을 때만(없으면 None → 직접 받기)."""
    global _P
    if _P is None:
        _P = False
        h = hub()
        if h:
            p = os.path.join(h, "core", "data")
            if p not in sys.path:
                sys.path.insert(0, p)
            try:
                import prices as P  # noqa: E402
                _P = P if P.pool_dir() else False
            except Exception:  # noqa: BLE001
                _P = False
    return _P or None


def fetch_pool(sym, since):
    """공동 시세 풀 일봉 → [(날짜, 종가)]. 풀이 없거나 이 종목이 없거나 묵었으면 None(그때는 fetch로)."""
    P = prices_mod()
    if not P:
        return None
    try:
        r = P.get_daily([sym], since=since, app="wind", allow_fetch=False)
        b = r.get(sym)
        if not b or getattr(b, "stale", True) or sym in r.meta.get("stale", []):
            return None
        out = [(x["date"], rv(x.get("close"), 4)) for x in b if x.get("close") is not None]
        return [x for x in out if x[1] is not None] or None
    except Exception:  # noqa: BLE001
        return None


def entry(key, obj):
    sym, name, nd = SERIES[key]
    return {"group": "macro", "file": f"data/db/{key}.json", "first": obj["d"][0], "last": obj["d"][-1],
            "n": len(obj["d"]), "s": False, "name": name, "sym": sym, "src": "야후 일봉(키 없음)"}


def update():
    cat = jload(os.path.join(DB, "catalog.json"))
    if not cat:
        sys.exit("catalog.json이 없습니다 — 먼저 chartdb.py build")
    out, fails, src = {}, [], {}
    for key, (sym, name, nd) in SERIES.items():
        path = os.path.join(DB, f"{key}.json")
        obj = jload(path)
        since = START if not obj or not obj.get("d") else (dt.date.fromisoformat(obj["d"][-1]) - dt.timedelta(days=92)).isoformat()
        rows = None
        if obj and obj.get("d"):  # 처음 쌓을 때(2010~)는 풀(90일 보관)로 안 되니 직접
            rows = fetch_pool(sym, (dt.date.fromisoformat(obj["d"][-1]) - dt.timedelta(days=30)).isoformat())
        src[key] = "풀" if rows else "직접"
        try:
            rows = rows or fetch(sym, since)
        except OSError as e:
            fails.append(str(e))
            continue
        if not rows:
            fails.append(f"{sym}: 빈 응답")
            continue
        old = dict(zip(obj["d"], obj["v"])) if obj else {}
        new = dict(old)
        new.update(rows)
        changed = sum(1 for d, v in rows if old.get(d) != v)
        if changed or not obj:
            ds = sorted(new)
            obj = {"key": key, "group": "macro", "name": name, "sym": sym, "d": ds, "v": [new[d] for d in ds], "updated": now()}
            jsave(path, obj)
        cat.setdefault("series", {})[key] = entry(key, obj)
        out[key] = {"바뀐 날": changed, "마지막": f"{obj['d'][-1]} {obj['v'][-1]}", "개수": len(obj["d"])}
    if out:
        cat["updated"] = now()
        jsave(os.path.join(DB, "catalog.json"), cat)
    print(json.dumps({"환율·원자재·코인 DB": out, "실패": fails or "없음", "받은 곳": src}, ensure_ascii=False))
    return 1 if fails and not out else 0


def check():
    cat = jload(os.path.join(DB, "catalog.json"), {}) or {}
    errs = []
    for key in SERIES:
        e = (cat.get("series") or {}).get(key)
        o = jload(os.path.join(DB, f"{key}.json"))
        if not e or not o:
            errs.append(f"{key}: 목록이나 파일 없음")
            continue
        if len(o["d"]) != len(o["v"]) or o["d"] != sorted(set(o["d"])):
            errs.append(f"{key}: 날짜·값 길이나 순서 문제")
        if e["n"] != len(o["d"]) or e["last"] != o["d"][-1]:
            errs.append(f"{key}: 목록과 파일이 다름")
        age = (dt.datetime.now(KST).date() - dt.date.fromisoformat(o["d"][-1])).days
        if age > 5:
            errs.append(f"{key}: 마지막 값이 {age}일 전({o['d'][-1]})")
    print(json.dumps({"오류": errs or "없음"}, ensure_ascii=False))
    return 1 if errs else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(check() if a and a[0] == "check" else update())
