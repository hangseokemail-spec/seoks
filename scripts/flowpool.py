"""flowpool — 허브 core/data/pool.py와 이름이 겹치지 않게. 공동 풀 먼저 읽기 (O-hq-Flow신선도, 2026-12-08 석스님 "공통 데이터 저장소에 가장 최신 수치 … 모두 최신 수치 기준으로").

collect.py가 원천(FRED 직접·manual.json 손 입력)을 부르기 전에 허브 공동 풀을 본다. 짝은 data/pool_map.json.
- FRED: 허브 core/data/ledger.py get_series(['fred:<ID>']) — 서버(RUNNER_ROOT/SEOKS_DATA_DIR)에서만 값이 있다.
- 풋콜·신용잔고: 허브 core/series/us_cboe.json·us_margin.json (허브 폴더 없으면 공개 주소)
- VIX 기간구조: 허브 core/data/prices.py get_daily(['^VIX','^VIX3M'], allow_fetch=False) — 서버 풀만, 새로 받지 않음.
규칙: 풀이 더 새것이면 풀, 같은 날이면 풀. 풀이 없거나 실패하면 원래 원천 그대로(수집은 멈추지 않는다).
계산식·가중치는 바꾸지 않는다. 쓴 것은 data/runs/pool_last.json 한 장에 남긴다.
"""
import json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/"
LOG = {}   # 지표 → {src, last, note}


def hub():
    for b in (os.environ.get("RUNNER_HUB"), os.path.join(ROOT, "..", "hangseokemail-spec.github.io"), os.path.join(ROOT, "..", "hub")):
        if b and os.path.isdir(os.path.join(b, "core", "data")):
            return os.path.abspath(b)
    return None


def _mod(name):
    h = hub()
    if not h:
        return None
    p = os.path.join(h, "core", "data")
    if p not in sys.path:
        sys.path.insert(0, p)
    try:
        return __import__(name)
    except Exception as ex:  # noqa: BLE001
        LOG.setdefault("_err", []).append(f"{name} 읽기 실패: {ex}")
        return None


def hub_json(rel):
    h = hub()
    try:
        if h and os.path.exists(os.path.join(h, rel)):
            with open(os.path.join(h, rel), encoding="utf-8") as f:
                return json.load(f)
        with urllib.request.urlopen(urllib.request.Request(RAW + rel, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
            return json.loads(r.read())
    except Exception as ex:  # noqa: BLE001
        LOG.setdefault("_err", []).append(f"{rel} 읽기 실패: {ex}")
        return None


def fred_pool(sid):
    """풀의 fred:<sid> → {날짜: 값} (없으면 {})."""
    L = _mod("ledger")
    if not L:
        return {}
    try:
        rows = L.get_series([f"fred:{sid}"]).get(f"fred:{sid}") or []
    except Exception as ex:  # noqa: BLE001
        LOG.setdefault("_err", []).append(f"fred:{sid} 풀 실패: {ex}")
        return {}
    out = {}
    for r in rows:
        try:
            out[str(r["date"])[:10]] = float(r["value"])
        except (TypeError, ValueError, KeyError):
            pass
    return out


POOL_ONLY_H = 5   # feed-macro(06:05·18:05)가 이 시간 안에 성공했으면 풀이 FRED와 같은 판 — 직접 부르지 않는다
_FEED = {}


def feed_fresh():
    """허브 core/data/feeds/status.json feed-macro last_ok가 POOL_ONLY_H 시간 안이면 True (서버에서만 — 풀 값이 서버에만 있음)."""
    if "ok" in _FEED:
        return _FEED["ok"]
    import datetime as dt
    ok = False
    h = hub()
    try:
        if h and _mod("ledger"):
            st = json.load(open(os.path.join(h, "core", "data", "feeds", "status.json"), encoding="utf-8")).get("feed-macro") or {}
            t = dt.datetime.fromisoformat(st.get("last_ok") or "")
            ok = dt.timedelta(0) <= dt.datetime.now(t.tzinfo) - t <= dt.timedelta(hours=POOL_ONLY_H)
            _FEED["last_ok"] = st.get("last_ok")
    except Exception as ex:  # noqa: BLE001
        LOG.setdefault("_err", []).append(f"feed-macro 상태 읽기 실패: {ex}")
    _FEED["ok"] = ok
    return ok


def fred_first(sid, start, direct):
    """풀 먼저(O-hq-Flow신선도 2): feed-macro가 방금(POOL_ONLY_H 안) 돌았고 풀에 start부터 있으면 풀만 — FRED 직접 호출 0.
    아니면 direct(sid, start) 그대로(아침 창·GitHub 작업·풀 미등록 계열). 돌려주는 모양은 collect.fred와 같은 pd.Series."""
    import pandas as pd
    if feed_fresh():
        p = fred_pool(sid)
        if p and min(p) <= start:
            if sid not in LOG.setdefault("_pool_only", []):
                LOG["_pool_only"].append(sid)
            return pd.Series({pd.Timestamp(k): v for k, v in p.items() if k >= start}, dtype=float).sort_index()
    if sid not in LOG.setdefault("_direct", []):
        LOG["_direct"].append(sid)
    return direct(sid, start)


def merge_fred(F):
    """F: {sid: pd.Series} (collect.fred 결과). 풀에 있는 계열은 풀 값을 덮어(같은 날이면 풀) 돌려준다."""
    import pandas as pd
    for sid in list(F):
        p = fred_pool(sid)
        if not p:
            LOG[sid] = {"src": "FRED 직접", "last": _last(F[sid]), "pool": "없음"}
            continue
        ps = pd.Series({pd.Timestamp(k): v for k, v in p.items()}).sort_index()
        base = F[sid].dropna() if F[sid] is not None else pd.Series(dtype=float)
        m = pd.concat([base[~base.index.isin(ps.index)], ps]).sort_index()
        F[sid] = m
        LOG[sid] = {"src": "공동 풀" if _last(ps) >= _last(base) else "FRED 직접(풀이 늦음)",
                    "last": _last(m), "pool_last": _last(ps), "direct_last": _last(base)}
    return F


def _last(s):
    try:
        s = s.dropna()
        return f"{s.index[-1]:%Y-%m-%d}" if len(s) else None
    except Exception:  # noqa: BLE001
        return None


def merge_manual(manual):
    """manual.json 사전에 풀 값을 더한다(같은 날·같은 달이면 풀). 손 입력은 풀에 없는 날만 남는다."""
    c = hub_json("core/series/us_cboe.json")
    if c and c.get("data"):
        pc = {d: (v.get("pc") or {}).get("total") for d, v in c["data"].items()}
        pc = {d: x for d, x in pc.items() if x is not None}
        if pc:
            keep = [i for i in (manual.get("pc") or []) if i.get("date") not in pc]
            manual["pc"] = sorted(keep + [{"date": d, "value": x, "src": "CBOE 일별 옵션 통계(공동 풀 us_cboe)"} for d, x in pc.items()],
                                  key=lambda i: i["date"])
            LOG["pc"] = {"src": "공동 풀 us_cboe", "last": max(pc), "manual_last": max([i["date"] for i in keep] or [""]) or None}
    m = hub_json("core/series/us_margin.json")
    if m and m.get("data"):
        mv = {d[:7]: v.get("debit_mn") for d, v in m["data"].items() if v.get("debit_mn") is not None}
        if mv:
            old = {i["month"]: i for i in (manual.get("margin") or [])}
            top = max(old) if old else ""
            for mon, v in mv.items():
                if mon > top:     # 손 입력보다 새 달만 풀에서 — 지난 달(반올림·발표 전년비)은 그대로 두어 과거 점수를 흔들지 않음
                    old[mon] = {"month": mon, "value": v, "src": "FINRA 신용잔고(공동 풀 us_margin)"}
            manual["margin"] = [old[k] for k in sorted(old)]
            LOG["margin"] = {"src": "공동 풀 us_margin", "last": max(mv)}
    try:
        merge_sentiment(manual)
    except Exception as ex:  # noqa: BLE001
        LOG.setdefault("_err", []).append(f"us_sentiment 합치기 실패(손 입력 그대로): {ex}")
    for k in ("aaii", "fg"):
        it = manual.get(k) or []
        if k not in LOG:
            LOG[k] = {"src": "손 입력(풀 없음)" if k == "aaii" else "fg_auto·손 입력(풀 없음)", "last": max([i["date"] for i in it] or [""]) or None}
    return manual


def _wed_to_thu(d):
    """AAII 시트 기준일(설문 마감 수요일) → manual 날짜(발표 목요일)."""
    import datetime as dt
    x = dt.date.fromisoformat(d)
    return (x + dt.timedelta(days=1)).isoformat() if x.weekday() == 2 else d


def merge_sentiment(manual):
    """허브 core/series/us_sentiment.json(서버 gemini-sheet-sync — 제미나이 시트·Cboe, O-hq-수치자동 12/8).
    손 입력은 덮지 않는다: 손 입력 마지막 날짜보다 새 날짜만 더하고, 같은 날 값이 다르면 경고만(pool_last.json _warn)."""
    S = hub_json("core/series/us_sentiment.json")
    if not S or not S.get("data"):
        return
    D, warn = S["data"], LOG.setdefault("_warn", [])
    src = "수치 조사_gemini 시트(공동 풀 us_sentiment, 서버 자동)"
    # fg
    fg = manual.setdefault("fg", [])
    have = {i["date"]: i for i in fg}
    top = max(have) if have else ""
    add = 0
    for d in sorted(D):
        v = D[d].get("fg")
        if v is None:
            continue
        if d in have:
            if float(have[d].get("value", -1)) != float(v):
                warn.append(f"fg {d}: 손 {have[d].get('value')} ≠ 풀 {v}(손 입력 그대로)")
        elif d > top:
            fg.append({"date": d, "value": int(v) if float(v).is_integer() else v, "src": src}); add += 1
    if add:
        fg.sort(key=lambda i: i["date"])
        LOG["fg"] = {"src": "공동 풀 us_sentiment(+손 입력)", "last": fg[-1]["date"], "pool_last": (S.get("last") or {}).get("fg"), "added": add}
    # aaii(시트 기준일 수 → 목 발표일)
    aa = manual.setdefault("aaii", [])
    have = {i["date"]: i for i in aa}
    top = max(have) if have else ""
    add = 0
    for d in sorted(D):
        a = D[d].get("aaii")
        if not a or a.get("bull") is None or a.get("bear") is None:
            continue
        if d in have or _wed_to_thu(d) in have:
            h = have.get(_wed_to_thu(d)) or have.get(d)
            if abs(float(h.get("bull", 0)) - a["bull"]) > 0.05 or abs(float(h.get("bear", 0)) - a["bear"]) > 0.05:
                warn.append(f"aaii {d}: 손 {h.get('bull')}/{h.get('bear')} ≠ 풀 {a['bull']}/{a['bear']}(손 입력 그대로)")
            continue
        k = _wed_to_thu(d)
        if k > top:
            aa.append({"date": k, "bull": a["bull"], "bear": a["bear"], "spread": round(a["bull"] - a["bear"], 1), "src": src}); add += 1
    if add:
        aa.sort(key=lambda i: i["date"])
        LOG["aaii"] = {"src": "공동 풀 us_sentiment(+손 입력)", "last": aa[-1]["date"], "pool_last": (S.get("last") or {}).get("aaii"), "added": add}
    # pc — us_cboe(원출처)에 없는 날만 시트 값
    pcs = {i["date"]: i for i in (manual.get("pc") or [])}
    top = max(pcs) if pcs else ""
    add = 0
    for d in sorted(D):
        p = D[d].get("pc") or {}
        if p.get("total") is None or d in pcs:
            continue
        if d > top:
            pcs[d] = {"date": d, "value": p["total"], "src": D[d].get("pc_src") or src}; add += 1
    if add:
        manual["pc"] = [pcs[k] for k in sorted(pcs)]
        LOG["pc"] = {**(LOG.get("pc") or {}), "src": "공동 풀 us_cboe·us_sentiment", "last": max(pcs), "sheet_added": add}
    # margin — 손 입력·us_margin보다 새 달만, 전년비는 시트 값(발표 표기) 붙임
    mg = S.get("margin") or {}
    old = {i["month"]: i for i in (manual.get("margin") or [])}
    for mon, v in mg.items():
        if v.get("debit_mn") is None:
            continue
        if mon in old:
            if old[mon].get("yoy") is None and v.get("yoy") is not None and "공동 풀" in str(old[mon].get("src", "")):
                old[mon]["yoy"] = v["yoy"]
            continue
        if mon > (max(old) if old else ""):
            old[mon] = {"month": mon, "value": v["debit_mn"], "yoy": v.get("yoy"), "src": src}
            LOG["margin"] = {"src": "공동 풀 us_sentiment", "last": mon}
    manual["margin"] = [old[k] for k in sorted(old)]


def tnx_last(F_dgs10, dates):
    """10년물 마지막 거래일 한 줄(O-hq-수치자동 3): FRED DGS10에 그날 값이 있으면 FRED, 없으면 공동 시세 풀 ^TNX 그날 종가.
    돌려주는 것: (값, 출처) 또는 None. 과거 줄은 그대로(asof)."""
    import pandas as pd
    d = dates[-1]
    try:
        s = F_dgs10.dropna()
        if d in s.index:
            LOG["us10y_last"] = {"src": "FRED DGS10", "last": f"{d:%Y-%m-%d}"}
            return float(s.loc[d]), "FRED DGS10"
    except Exception:  # noqa: BLE001
        pass
    P = _mod("prices")
    if not P:
        return None
    try:
        if not P.pool_dir():
            return None
        rows = P.get_daily(["^TNX"], since=f"{d - pd.Timedelta(days=10):%Y-%m-%d}", allow_fetch=False).get("^TNX") or []
        for x in rows:
            if str(x.get("date"))[:10] == f"{d:%Y-%m-%d}" and x.get("close"):
                v = float(x["close"])
                v = v / 10 if v > 20 else v   # 옛 야후 ×10 표기 대비
                LOG["us10y_last"] = {"src": "공동 시세 풀 ^TNX", "last": f"{d:%Y-%m-%d}", "value": round(v, 3)}
                return v, "공동 시세 풀 ^TNX"
    except Exception as ex:  # noqa: BLE001
        LOG.setdefault("_err", []).append(f"^TNX 풀 실패(FRED 그대로): {ex}")
    return None


def vix_pair():
    """공동 시세 풀 ^VIX·^VIX3M 종가 → (vix, vix3m) pd.Series. 서버 풀이 없으면 (None, None)."""
    import pandas as pd
    P = _mod("prices")
    if not P:
        return None, None
    try:
        if not P.pool_dir():
            return None, None
        r = P.get_daily(["^VIX", "^VIX3M"], since="2025-01-01", allow_fetch=False)
        s = []
        for t in ("^VIX", "^VIX3M"):
            rows = r.get(t) or []
            s.append(pd.Series({pd.Timestamp(x["date"]): x.get("close") for x in rows if x.get("close")}, dtype=float).sort_index())
        return s[0], s[1]
    except Exception as ex:  # noqa: BLE001
        LOG.setdefault("_err", []).append(f"VIX 풀 실패: {ex}")
        return None, None


def vixts_last(col, dates):
    """vixts 마지막 거래일 한 줄만 풀(야후 같은 날 종가)로 — 원값·관측일을 돌려준다(점수는 collect가 기존 함수로)."""
    v, v3 = vix_pair()
    if v is None or v3 is None or not len(v) or not len(v3):
        return None
    d = dates[-1]
    if d not in v.index or d not in v3.index or not v3.loc[d]:
        LOG["vixts"] = {"src": "FRED(풀에 그날 값 없음)"}
        return None
    x = float(v.loc[d] / v3.loc[d])
    LOG["vixts"] = {"src": "공동 시세 풀 ^VIX÷^VIX3M", "last": f"{d:%Y-%m-%d}", "value": round(x, 4)}
    return x


def save():
    import datetime as dt
    out = {"at": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST"),
           "hub": bool(hub()), "series": LOG}
    p = os.path.join(ROOT, "data", "runs", "pool_last.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


def vixts_patch(FA, key, f, dates, v, sc, ob):
    """factors.series_for 결과(v, sc, ob)의 마지막 줄만 풀 값으로. 점수는 factors의 같은 함수(transformed·scored)로 매긴다."""
    x = vixts_last(None, dates)
    if x is None:
        return v, sc, ob
    try:
        d = dates[-1]
        raw = FA.raw_series(key, f)
        raw.loc[d] = x
        raw = raw.sort_index()
        tr = FA.transformed(f, raw)
        s2 = FA.scored(f, tr, int(f.get("window_days") or 1095), int(f.get("min_n") or 20))
        if d in tr.index and d in s2.index:
            v, sc, ob = v.copy(), sc.copy(), ob.copy()
            v.iloc[-1], sc.iloc[-1], ob.iloc[-1] = tr.loc[d], s2.loc[d], d
    except Exception as ex:  # noqa: BLE001
        LOG.setdefault("_err", []).append(f"vixts 마지막 줄 실패(FRED 그대로): {ex}")
    return v, sc, ob


# 신선도 감시 — 지표마다 '마지막 거래일 대비 허용 일수'(발표 주기·공개 지연 포함). 넘으면 늦음.
#   원천 문제 = 풀도 같은 날에 멈춤 / 연결 문제 = 풀에는 더 새 값이 있는데 풍향계가 못 씀
ALLOW = {"us10y": 4, "hy": 4, "lq_hy": 4, "effr": 4, "vixts": 4, "fg": 4, "pc": 4,
         "aaii": 9, "fed": 9, "nl": 9, "nfci": 14, "bank": 17, "m2": 100, "margin": 85}
BD = {"us10y": 1, "hy": 1, "lq_hy": 1, "effr": 1, "vixts": 0, "fg": 0, "pc": 0}   # 일간 허용 영업일
POOLKEY = {"us10y": "DGS10", "hy": "BAMLH0A0HYM2", "lq_hy": "BAMLH0A0HYM2", "effr": "EFFR", "fed": "WALCL",
           "nl": "WALCL", "m2": "M2SL", "bank": "TOTBKCR", "nfci": "NFCI"}


def fresh(obs, last):
    """obs: {키: 날짜별 관측일 Series}, last: 마지막 거래일. data/runs/flow_fresh.json에 표 한 장."""
    import datetime as dt
    rows, late = {}, []
    for k, lim in ALLOW.items():
        s = obs.get(k)
        try:
            o = s.iloc[-1] if s is not None else None
            o = None if o is None or str(o) in ("NaT", "nan") else o
        except Exception:  # noqa: BLE001
            o = None
        if o is None:
            gap = None
        elif k in BD:      # 일간: 영업일로 센다(주말 빼고) — 같은 날 공개 0일, FRED 하루 늦음 1일
            import numpy as np
            gap = int(np.busday_count(o.date(), last.date()))
            lim = BD[k]
        else:
            gap = (last - o).days
        info = LOG.get(POOLKEY.get(k, k)) or {}
        pl = info.get("pool_last") or (info.get("last") if str(info.get("src", "")).startswith("공동") else None)
        ok = gap is not None and gap <= lim
        why = None
        if not ok:
            why = "연결 문제(풀이 더 새것)" if pl and o is not None and pl > f"{o:%Y-%m-%d}" else "원천 문제(풀·원천 모두 멈춤)"
            late.append(k)
        rows[k] = {"obs": f"{o:%Y-%m-%d}" if o is not None else None, "gap_days": gap, "allow": lim, "ok": ok,
                   "src": info.get("src"), "pool_last": pl, "why": why}
    out = {"at": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST"),
           "last_us_day": f"{last:%Y-%m-%d}", "late": late, "rows": rows,
           "rule": "허용 일수 = 발표 주기 + 공개 지연(FRED 일간은 하루 늦게 올라와 마지막 거래일 전날 값이 정상). 늦으면 허브 신선도 감시가 hq 편지"}
    p = os.path.join(ROOT, "data", "runs", "flow_fresh.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return out


def vix_one():
    """12/12 VIX 한 원천(허브 core/data/VIX.md): 허브 통합 자료실 카드 core/series/vix.json(16:15 ET 정산값·CBOE 공식)
    → ({'YYYY-MM-DD': 종가}, 원천 글) 또는 ({}, None). 카드가 묵었으면 허브 prices.get_daily(정산 기준 같음)로 마지막 날만 보탠다."""
    card = None
    h = hub()
    try:
        if h:
            card = json.load(open(os.path.join(h, "core", "series", "vix.json"), encoding="utf-8"))
        else:
            card = json.loads(urllib.request.urlopen(RAW + "core/series/vix.json", timeout=20).read().decode("utf-8"))
    except Exception as ex:  # noqa: BLE001
        LOG.setdefault("_err", []).append(f"vix.json 읽기 실패: {ex}")
    out = {r[0]: float(r[1]) for r in (card or {}).get("hist", [])}
    src = "허브 VIX 한 원천(" + ((card or {}).get("last") or {}).get("src", "") + ")" if out else None
    P = _mod("prices")
    if P:
        try:
            exp = P.expected_date("^VIX").isoformat()
            if not out or max(out) < exp:
                b = P.get_daily(["^VIX"], since=exp, app="seoks", allow_fetch=True).get("^VIX") or []
                for x in b:
                    if isinstance(x.get("close"), (int, float)) and x["date"] not in out:
                        out[x["date"]] = round(float(x["close"]), 2)
                        src = src or "허브 공동 시세 풀(정산 뒤 값)"
        except Exception as ex:  # noqa: BLE001
            LOG.setdefault("_err", []).append(f"VIX 풀 읽기 실패: {ex}")
    return out, src
