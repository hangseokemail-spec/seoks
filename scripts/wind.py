"""증시 풍향계: 트렌드캐치(거꾸로)와 유동성을 0~100 하나의 숫자로.

풍향계 = 심리 비중 × 심리 바람 + 유동성 비중 × 유동성 바람 (비중은 data/weights.json, 처음 60 : 40)
  심리 바람   = (5 − 트렌드캐치) ÷ 4 × 100   공포일수록 높음 (역발상)
  유동성 바람 = (유동성 − 1) ÷ 4 × 100        돈이 넉넉할수록 높음
→ 정리하면 65 − 15 × 트렌드캐치 + 10 × 유동성 (사분면 '기회' 모서리 100, '위험' 모서리 0)

매일 data/series.json을 읽어 data/wind.json을 만든다:
  값 이력, 구간별 이후 수익률, 지수 대비 선행·후행 순위상관, 검증이 쌓이는 모습(누적 상관)
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weights as WM  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
ZONES = [  # (하한, 이름, 행동 힌트, 색)
    (0, "강한 역풍", "매우 조심", "#ef4444"),
    (30, "역풍", "조심", "#f59e6b"),
    (45, "무풍", "관망", "#94a3b8"),
    (55, "순풍", "우호", "#5fd3b0"),
    (70, "강한 순풍", "적극", "#22c55e"),
]
HS = [5, 10, 20, 40, 60]          # 거래일: 1주·2주·1개월·2개월·3개월
HNAME = {5: "1주", 10: "2주", 20: "1개월", 40: "2개월", 60: "3개월"}


def zone_of(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    z = ZONES[0]
    for zz in ZONES:
        if v >= zz[0]:
            z = zz
    return z[1]


def rnd(x, n=1):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def spearman(a, b):
    m = a.notna() & b.notna()
    if m.sum() < 30:
        return None, int(m.sum())
    return rnd(a[m].corr(b[m], method="spearman"), 3), int(m.sum())


def pct_3y(w, years=3, min_n=250):
    """날짜마다 최근 years년 창 안에서의 백분위(0~100 정수). 창 안 값이 min_n개보다 적으면 None."""
    v = w.astype(float)
    res = []
    for t, x in v.items():
        if pd.isna(x):
            res.append(None)
            continue
        win = v.loc[(v.index > t - pd.DateOffset(years=years)) & (v.index <= t)].dropna()
        if len(win) < min_n:
            res.append(None)
            continue
        res.append(int(round(((win < x).sum() + 0.5 * (win == x).sum()) / len(win) * 100)))
    return res


def build(series_path=None, out_path=None):
    series_path = series_path or os.path.join(DATA, "series.json")
    out_path = out_path or os.path.join(DATA, "wind.json")
    s = json.load(open(series_path, encoding="utf-8"))
    df = pd.DataFrame(s["cols"], index=pd.to_datetime(s["dates"]))
    tc, lq = df["tc"].astype(float), df["lq"].astype(float)
    # 심리·유동성 비중은 data/weights.json 의 버전(적용 시작일별)을 따른다
    Wt = WM.load()
    w, sent, liq, _ = WM.wind_parts(tc, lq, W=Wt)
    start = w.first_valid_index()
    cur = WM.current(Wt)

    out = {"formula": WM.formula(cur)[0], "weights": {"sent": cur["wind"]["sent"], "liq": round(1 - cur["wind"]["sent"], 4)},
           "zones": [{"from": z[0], "name": z[1], "act": z[2], "color": z[3]} for z in ZONES],
           "start": f"{start:%Y-%m-%d}", "end": f"{df.index[-1]:%Y-%m-%d}",
           "dates": [f"{d:%Y-%m-%d}" for d in df.index],
           "w": [rnd(x) for x in w.values], "sent": [rnd(x) for x in sent.values], "liq": [rnd(x) for x in liq.values]}

    # 최근 3년 중 백분위(통합 계획 W-H-1b, 2026-11-26): 그날까지의 최근 3년(달력 기준) 풍향계 값 가운데
    # 그날보다 낮았던 날의 비율(같은 값은 절반). 계산·가중치·구간은 그대로이고 화면에 함께 보여 주는 값일 뿐이다.
    # 기록이 3년이 안 되는 날은 기록 시작 뒤 값으로 계산하고(화면이 '기록 시작 이후'로 표시), 250일보다 짧으면 비운다.
    # 같은 판끼리 비교(2026-12-03 O-seoks-유동성2판평균 ④): 오늘 풍향계(유동성 2판)를 과거 1판 풍향계와 비교하면 다른 판끼리라
    # 바늘이 과장된다(12/2 0). 비교 이력은 과거 날짜도 지금 공식(2판 평균판, series.json lq2)으로 다시 계산한 풍향계다.
    # lq2가 없는 날은 공식 lq로 채운다. 화면의 풍향계 점수(w)는 그대로 — 바뀌는 것은 백분위(방향 바늘)뿐.
    lq_cmp = (df["lq2"].astype(float).fillna(lq) if "lq2" in df else lq)
    w_cmp, _, _, _ = WM.wind_parts(tc, lq_cmp, W=Wt)
    out["pct3y"] = pct_3y(w_cmp)
    out["pct3y_basis"] = "과거도 지금 공식(유동성 2판 평균판)으로 다시 계산한 풍향계 이력과 비교(2026-12-03~)"
    # 유동성 극단 꼬리표(선생님 12/3 "극단적인 값은 애매"): 3년 최저권/최고권 — desk 방향 바늘 note·화면이 그대로 씀
    import liq2 as L2
    p2 = df["lq2_pct"].astype(float) if "lq2_pct" in df else pd.Series(index=df.index, dtype=float)
    on2 = df.index >= pd.Timestamp(L2.SWITCH)   # 공식 유동성이 2판인 날만
    out["liq_ext"] = [L2.ext_tag(None if pd.isna(a) else a, None if pd.isna(b) else b) if o else None
                      for a, b, o in zip(p2.values, lq.values, on2)]
    # 그림자(유동성 2판 전환, 허브 결정 D-seoks-2026-12-02-1): 옛 11지표 유동성(lq_old)으로 같은 식의 풍향계 — review_on(2027-03-03)까지 비교용.
    # lq_old가 없는 옛 날짜는 공식 lq로 채운다. 화면·해석은 공식 w만 쓴다.
    lq_old = (df["lq_old"].astype(float) if "lq_old" in df else lq).fillna(lq)
    w_old, _, _, _ = WM.wind_parts(tc, lq_old, W=Wt)
    out["w_old"] = [rnd(x) for x in w_old.values]
    out["pct_window_years"] = 3
    d = pd.DataFrame({"w": w}).loc[start:]
    stats, lead, track = {}, {}, {}
    for ix in ("spx", "ndx"):
        px = df[ix].astype(float).loc[start:]
        fwd = {h: px.shift(-h) / px - 1 for h in HS}
        past = {h: px / px.shift(h) - 1 for h in HS}
        lead[ix] = {"fwd": {}, "past": {}, "n": {}}
        for h in HS:
            ic, n = spearman(d["w"], fwd[h])
            lead[ix]["fwd"][str(h)] = ic
            lead[ix]["n"][str(h)] = n
            lead[ix]["past"][str(h)] = spearman(d["w"], past[h])[0]
        # 구간별 이후 1개월·3개월
        z = d["w"].map(zone_of)
        stats[ix] = {}
        for h in (20, 60):
            r = {}
            for zz in ZONES:
                m = (z == zz[1]) & fwd[h].notna()
                if m.sum():
                    v = fwd[h][m] * 100
                    r[zz[1]] = {"n": int(m.sum()), "mean": rnd(v.mean(), 2), "win": rnd((v > 0).mean() * 100, 0)}
            m = fwd[h].notna()
            r["전체"] = {"n": int(m.sum()), "mean": rnd(fwd[h][m].mean() * 100, 2), "win": rnd((fwd[h][m] > 0).mean() * 100, 0)}
            stats[ix][str(h)] = r
        # 검증이 쌓이는 모습: 매월 말, 그때까지 결과가 확정된 쌍만으로 계산한 누적 순위상관
        ends = d.index.to_series().groupby(d.index.to_period("M")).max().values
        tr = {"dates": [], "20": [], "60": []}
        for e in ends:
            tr["dates"].append(f"{pd.Timestamp(e):%Y-%m-%d}")
            for h in (20, 60):
                # t+h 거래일이 e 이하인 t만
                pos = d.index.get_loc(pd.Timestamp(e))
                cut = d.index[: max(0, pos - h + 1)]
                ic, n = spearman(d["w"].loc[cut], fwd[h].loc[cut]) if len(cut) else (None, 0)
                tr[str(h)].append(ic if n >= 60 else None)
        track[ix] = tr
    out.update({"stats": stats, "lead": lead, "track": track, "hname": {str(k): v for k, v in HNAME.items()}})

    # 사분면별 이후 3개월 (트렌드캐치 탭·풍향계 탭 판단 보조용)
    q = pd.DataFrame({"tc": tc, "lq": lq}).loc[start:]
    px = df["spx"].astype(float).loc[start:]
    f60 = (px.shift(-60) / px - 1) * 100
    def quad(r):
        if pd.isna(r.tc) or pd.isna(r.lq):
            return None
        return ("과열 주의" if r.tc >= 3 else "기회") if r.lq >= 3 else ("위험" if r.tc >= 3 else "바닥 탐색")
    qq = q.apply(quad, axis=1)
    out["quad"] = {}
    for nm in ("기회", "과열 주의", "위험", "바닥 탐색"):
        m = (qq == nm) & f60.notna()
        out["quad"][nm] = {"n": int(m.sum()), "mean": rnd(f60[m].mean(), 2) if m.sum() else None,
                           "win": rnd((f60[m] > 0).mean() * 100, 0) if m.sum() else None}

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    last = w.dropna()
    return {"date": f"{last.index[-1]:%Y-%m-%d}", "wind": rnd(last.iloc[-1]), "zone": zone_of(last.iloc[-1])}


if __name__ == "__main__":
    print(json.dumps(build(*sys.argv[1:3]), ensure_ascii=False))
