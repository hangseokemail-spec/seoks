"""풍향계 그림자 기록 — 키움 폭·순유동성 일별판·VIX 기간 구조·사건 확률 (기록만 — 점수·가중치·화면 그대로).

주문 O-seoks-키움폭 · O-seoks-무료원천그림자 (2026-12-09 B 실행기, 서버 작업 seoks-shadow-free 화~토 08:52, 토큰 0).
원천(키움·재무부·Kalshi·Polymarket·야후·FRED)은 직접 부르지 않는다 — 허브 파일·공동 풀만 읽는다(scripts/flowpool.py).
    data/shadow/kiwoom_breadth.jsonl  키움 미국 신고가·신저가 개수 vs 풍향계 Finviz nh/nl (허브 core/data/kiwoom/us.json)
    data/shadow/netliq_daily.jsonl    순유동성 주간판(WALCL−WTREGEN−RRP) vs 일별판(TGA 자리에 허브 core/series/tga_daily.json)
    data/shadow/vix_term.jsonl        ^VIX÷^VIX3M · ^VIX9D÷^VIX · ^VIX÷^VIX6M (허브 core/data/prices.py 풀, allow_fetch=False)
    data/shadow/event_odds.jsonl      다음 FOMC·경기침체·CPI 확률(Kalshi·Polymarket, flags) (허브 core/series/event_odds.json)
하루 한 줄(같은 날 다시 돌면 그 줄을 바꿈). 재료가 없으면 그 칸을 비우고 note에 까닭.
python3 scripts/shadow_free.py          네 파일에 오늘 한 줄
python3 scripts/shadow_free.py lead     일별판이 주간판보다 평균 며칠 앞서는지(최근 1년, 허브 tga_daily 날짜와 수요일 WTREGEN 날짜로)
"""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flowpool as FP  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "shadow")
KST = dt.timezone(dt.timedelta(hours=9))
H = 60          # liq2.py와 같은 60영업일 변화
PUB_LAG = 2     # 한국 아침에 쓸 수 있는 날: TGA(DTS) T → 다음 영업일 16시(ET) 공개 → 한국 T+2 아침 · WTREGEN 수요일 → 목 16:30(ET) → 한국 금 아침


def now():
    return dt.datetime.now(KST)


def put(name, row):
    """하루 한 줄 — 같은 day면 바꿔 씀."""
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    lines = []
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            lines = [x for x in f.read().splitlines() if x.strip()]
    lines = [x for x in lines if json.loads(x).get("day") != row["day"]]
    lines.append(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
    tmp = p + ".tmp"   # 원자 쓰기(12/9 두 번째 시각)
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, p)


def last_db(key):
    """풍향계 data/db/<key>.json 마지막 (날짜, 값)."""
    try:
        with open(os.path.join(ROOT, "data", "db", key + ".json"), encoding="utf-8") as f:
            j = json.load(f)
        d = json.loads(j["d"]) if isinstance(j["d"], str) else j["d"]
        v = json.loads(j["v"]) if isinstance(j["v"], str) else j["v"]
        return d[-1], v[-1]
    except Exception:  # noqa: BLE001
        return None, None


# ① 키움 폭 ─────────────────────────────────────
def kiwoom_breadth(day):
    k = FP.hub_json("core/data/kiwoom/us.json") or {}
    s = k.get("summary") or {}
    kc = s.get("kiwoom") or {}
    nh_d, nh = last_db("nh")
    nl_d, nl = last_db("nl")
    row = {"day": day, "kiwoom_asof": k.get("asof"), "kiwoom_made": k.get("made"),
           "wind_d": nh_d, "wind_nh": nh, "wind_nl": nl,
           "kiwoom_nh": kc.get("nh"), "kiwoom_nl": kc.get("nl")}
    if row["kiwoom_nh"] is not None and nh is not None:
        row["diff_nh"] = row["kiwoom_nh"] - nh
    if row["kiwoom_nl"] is not None and nl is not None:
        row["diff_nl"] = row["kiwoom_nl"] - nl
    if not kc:
        row["note"] = "키움 미국 순위 TR(usa24100·usa24101) 정기 실행 꺼짐 — 본문 칸 미확인(core/data/kiwoom_trs.json). 풍향계 값만 쌓음"
    put("kiwoom_breadth.jsonl", row)
    return row


# ② 순유동성 일별판 ─────────────────────────────
def _asof(series, d, lag):
    """d(날짜) 아침에 쓸 수 있는 마지막 관측 (관측일, 값) — 관측일 + lag일 ≤ d."""
    best = None
    for k in series:
        if k <= d - dt.timedelta(days=lag):
            best = k
        else:
            break
    return (best, series[best]) if best else (None, None)


def _ser(rows):
    return dict(sorted((dt.date.fromisoformat(str(a)[:10]), float(b)) for a, b in rows if b is not None))


def netliq(day):
    tga = FP.hub_json("core/series/tga_daily.json") or {}
    T = _ser(tga.get("rows") or [])
    F = {sid: {dt.date.fromisoformat(k): v for k, v in sorted(FP.fred_pool(sid).items())} for sid in ("WALCL", "WTREGEN", "RRPONTSYD")}
    row = {"day": day}
    if not T or not all(F.values()):
        row["note"] = "재료 없음: " + ", ".join([k for k, v in F.items() if not v] + ([] if T else ["tga_daily"])) + " (공동 풀은 서버에만)"
        put("netliq_daily.jsonl", row)
        return row
    d0 = now().date()
    bd = [d0 - dt.timedelta(days=i) for i in range(0, 200) if (d0 - dt.timedelta(days=i)).weekday() < 5][::-1]

    def val(d):
        w_d, w = _asof(F["WALCL"], d, PUB_LAG)
        g_d, g = _asof(F["WTREGEN"], d, PUB_LAG)
        r_d, r = _asof(F["RRPONTSYD"], d, 1)
        t_d, t = _asof(T, d, PUB_LAG)
        if None in (w, g, t):
            return None
        rr = (r or 0) * 1000  # 역레포만 십억 달러 단위(liq2.py와 같게)
        return {"weekly": w - g - rr, "daily": w - t - rr, "tga_d": t_d, "wtregen_d": g_d, "tga": t, "wtregen": g}

    now_v = val(bd[-1])
    past_v = val(bd[-1 - H]) if len(bd) > H else None
    if not now_v:
        row["note"] = "값 계산 못 함(관측 없음)"
        put("netliq_daily.jsonl", row)
        return row
    row.update({"d": bd[-1].isoformat(), "weekly": round(now_v["weekly"], 1), "daily": round(now_v["daily"], 1),
                "tga": now_v["tga"], "wtregen": now_v["wtregen"],
                "tga_d": now_v["tga_d"].isoformat(), "wtregen_d": now_v["wtregen_d"].isoformat(),
                "lead_days": (now_v["tga_d"] - now_v["wtregen_d"]).days, "unit": "10억 달러"})
    if past_v:
        row["chg60_weekly_pct"] = round((now_v["weekly"] / past_v["weekly"] - 1) * 100, 3)
        row["chg60_daily_pct"] = round((now_v["daily"] / past_v["daily"] - 1) * 100, 3)
    put("netliq_daily.jsonl", row)
    return row


def lead_stats(days=365):
    """최근 days일 평일 아침마다 (쓸 수 있는 TGA 관측일 − 쓸 수 있는 WTREGEN 관측일) 평균. WTREGEN은 매주 수요일 관측."""
    tga = FP.hub_json("core/series/tga_daily.json") or {}
    T = _ser(tga.get("rows") or [])
    if not T:
        return None
    end = max(T) + dt.timedelta(days=PUB_LAG)
    W = {}
    d = min(T)
    while d <= end:
        if d.weekday() == 2:
            W[d] = 0.0
        d += dt.timedelta(days=1)
    out = []
    d = end - dt.timedelta(days=days)
    while d <= end:
        if d.weekday() < 5:
            t_d, _ = _asof(T, d, PUB_LAG)
            g_d, _ = _asof(W, d, PUB_LAG)
            if t_d and g_d:
                out.append((t_d - g_d).days)
        d += dt.timedelta(days=1)
    if not out:
        return None
    return {"n": len(out), "mean": round(sum(out) / len(out), 2), "min": min(out), "max": max(out),
            "from": (end - dt.timedelta(days=days)).isoformat(), "to": end.isoformat()}


# ③ VIX 기간 구조 ───────────────────────────────
def vix_term(day):
    P = FP._mod("prices")
    row = {"day": day}
    syms = ["^VIX", "^VIX9D", "^VIX3M", "^VIX6M"]
    if not P or not P.pool_dir():
        row["note"] = "공동 시세 풀 없음(서버에서만)"
        put("vix_term.jsonl", row)
        return row
    r = P.get_daily(syms, since=(now().date() - dt.timedelta(days=20)).isoformat(), app="wind", allow_fetch=False)
    c = {s: {x["date"]: x["close"] for x in (r.get(s) or []) if x.get("close")} for s in syms}
    common = sorted(set(c["^VIX"]) & set(c["^VIX3M"]))
    if not common:
        row["note"] = "풀에 ^VIX·^VIX3M 같은 날 없음"
        put("vix_term.jsonl", row)
        return row
    d = common[-1]
    v, v3 = c["^VIX"][d], c["^VIX3M"][d]
    row.update({"d": d, "vix": v, "vix3m": v3, "vix_vix3m": round(v / v3, 4)})
    if d in c["^VIX9D"]:
        row["vix9d"] = c["^VIX9D"][d]
        row["vix9d_vix"] = round(c["^VIX9D"][d] / v, 4)
    if d in c["^VIX6M"]:
        row["vix6m"] = c["^VIX6M"][d]
        row["vix_vix6m"] = round(v / c["^VIX6M"][d], 4)
    row["inverted"] = row["vix_vix3m"] > 1  # 1 넘으면 단기 공포가 장기보다 큼
    stale = (r.meta or {}).get("stale") or []
    if stale:
        row["stale"] = stale
    put("vix_term.jsonl", row)
    return row


# ④ 사건 확률 ───────────────────────────────────
def event_odds(day):
    j = FP.hub_json("core/series/event_odds.json") or {}
    ev = j.get("events") or {}
    row = {"day": day, "made": j.get("made"), "events": {}}
    for k, e in ev.items():
        if not (k.startswith("fomc") or k.startswith("recession") or k.startswith("cpi")):
            continue
        x = {"title": e.get("title")}
        for src in ("kalshi", "polymarket"):
            if isinstance(e.get(src), dict) and e[src].get("p"):
                x[src] = e[src]["p"]
        if e.get("flags"):
            x["flags"] = e["flags"]
        row["events"][k] = x
    if not row["events"]:
        row["note"] = "core/series/event_odds.json 없음·비었음"
    put("event_odds.jsonl", row)
    return row


def main():
    if sys.argv[1:2] == ["lead"]:
        print(json.dumps(lead_stats(), ensure_ascii=False))
        return 0
    day = now().date().isoformat()
    res, errs = {}, []
    for name, fn in (("키움 폭", kiwoom_breadth), ("순유동성 일별판", netliq), ("VIX 기간 구조", vix_term), ("사건 확률", event_odds)):
        try:
            r = fn(day)
            res[name] = r.get("note") or "기록"
        except Exception as ex:  # noqa: BLE001
            errs.append(f"{name}: {ex}")
    print(json.dumps({"풍향계 그림자": res, "실패": errs or "없음", "lead": lead_stats(), "풀": FP.LOG.get("_err", "")}, ensure_ascii=False))
    return 1 if len(errs) == 4 else 0


if __name__ == "__main__":
    sys.exit(main())
