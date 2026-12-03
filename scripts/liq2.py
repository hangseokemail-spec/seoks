"""유동성 축 2판(2026-12-03~, 선생님 지시 2026-12-02 "안 움직이면 의미가 없으니 지표를 바꾸자").

지금 돈이 풀리는 쪽으로 가나 조이는 쪽으로 가나를 60거래일(약 3개월) 변화로 본다.
지표 6개(모두 FRED, 매일·매주, 무료) — 부호는 '돈이 풀리는 쪽 = +':
  credit  Baa−10년 스프레드 60일 변화(−)        Gilchrist·Zakrajšek(2012, AER)
  fci     시카고 연준 NFCI 60일 변화(−)          Adrian·Boyarchenko·Giannone(2019, AER)
  dollar  광의 달러지수 60일 변화율(−)           Avdjiev·Du·Koch·Shin(2019, AER: Insights)
  pol2y   2년물 60일 변화(−)                     Bernanke·Kuttner(2005), Cieslak·Pang(2021)
  netliq  연준 자산−TGA−역레포 60일 변화율(+)    연준 대차대조표 유동성
  y10     10년물 60일 변화(−)
점수(평균판, 2026-12-03 O-seoks-유동성2판평균 — 선생님 12/3 08:49 승인): 지표마다 최근 3년(756영업일) 백분위 → 6개(4개 이상) 평균 m → 1 + 4 × m/100.
  (12/2까지 쓴 '이중 백분위'판 = 평균 m을 다시 3년 백분위로 바꿔 1~5 — 3년 중 4.9%의 날이 1.0 바닥에 붙어 지표가 엇갈려도 0이 됐다.
   그림자 열 lq2_v3로 계속 계산. lq2_pct = 평균 m의 최근 3년 백분위 — 극단 꼬리표(5 이하 '3년 최저권', 95 이상 '3년 최고권')에만 쓴다.)
  평균판 시험(같은 잣대, 허브 core/factors/liq2_avg_test_2026-12-03.json): 방향 관문 통과(2009~ NDX 60일 +0.21, 2023-09~ S&P500 60일 +0.25),
  하루 움직임 1.46→0.76점(1판 0.57), 2023-09~ 범위 1.99~4.69(바닥 1.0 붙음 8.9% → 0%).
지표별 화면 점수 s_lq2_<키> = 1 + 4 × 그 지표 백분위/100 (소수 첫째 자리).
시험(2026-12-02 지휘 본부, 허브 기록): 2009~ NDX 20·60일 뒤 순위상관 +0.13·+0.19, 2023-09~ S&P500 +0.14·+0.31
(옛 판 2023-09~ −0.16·−0.29), 풍향계 기여 하루 움직임 1.36점(옛 0.57), 20일 범위 9.3점(옛 3.0).
"""
import numpy as np
import pandas as pd

SERIES = ["BAA10Y", "NFCI", "DTWEXBGS", "DGS2", "DGS10", "WALCL", "WTREGEN", "RRPONTSYD"]
LAG = {"BAA10Y": 1, "NFCI": 5, "DTWEXBGS": 7, "DGS2": 1, "DGS10": 1, "WALCL": 1, "WTREGEN": 1, "RRPONTSYD": 0}
SWITCH = "2026-12-02"   # 이 시리즈 날짜(미국 장 날짜)부터 공식 유동성 = 2판 — 한국 12/3(목) 아침 판 = 미국 12/2 장. 12/1(한국 12/2 판)까지 발행값은 그대로
START = "2012-01-01"     # 60일 변화 + 3년 백분위 + 3년 재백분위에 필요한 여유
H = 60                   # 변화 기간(영업일)
WIN, MINP = 756, 252     # 3년 백분위 창
KEYS = ["credit", "fci", "dollar", "pol2y", "netliq", "y10"]
LABELS = {"credit": "신용 스프레드 3개월 변화", "fci": "금융여건(NFCI) 3개월 변화", "dollar": "달러 3개월 변화",
          "pol2y": "2년물 금리 3개월 변화", "netliq": "연준 순유동성 3개월 변화", "y10": "10년물 금리 3개월 변화"}


def _at(s, idx, lag):
    s = s.dropna().copy()
    s.index = s.index + pd.Timedelta(days=lag)
    s = s[~s.index.duplicated(keep="last")]
    return s.reindex(s.index.union(idx)).ffill().reindex(idx)


def _rpct(x):
    return x.rolling(WIN, min_periods=MINP).rank(pct=True) * 100


def raw_changes(F, end=None):
    """F: {FRED id: Series}. 반환: (영업일 index의 지표별 원값 변화 DataFrame)."""
    end = pd.Timestamp(end) if end is not None else max(s.index.max() for s in F.values()) + pd.Timedelta(days=8)
    bidx = pd.bdate_range(START, end)
    r = {k: _at(F[k], bidx, LAG[k]) for k in SERIES}
    nl = r["WALCL"] - r["WTREGEN"] - r["RRPONTSYD"].fillna(0) * 1000   # 역레포만 십억 달러 단위
    c = pd.DataFrame(index=bidx)
    c["credit"] = -(r["BAA10Y"] - r["BAA10Y"].shift(H))
    c["fci"] = -(r["NFCI"] - r["NFCI"].shift(H))
    c["dollar"] = -(r["DTWEXBGS"] / r["DTWEXBGS"].shift(H) - 1) * 100
    c["pol2y"] = -(r["DGS2"] - r["DGS2"].shift(H)) * 100      # bp
    c["netliq"] = (nl / nl.shift(H) - 1) * 100
    c["y10"] = -(r["DGS10"] - r["DGS10"].shift(H)) * 100       # bp
    return c


def build(F, dates):
    """dates(거래일)에 맞춘 원값·지표 점수·종합 유동성(1~5).
    반환 dict: raw(DataFrame, 부호 뒤집기 전 보기 좋은 값), score(DataFrame s_lq2_*), lq(Series), pct(Series 0~100)."""
    c = raw_changes(F, end=pd.Timestamp(dates[-1]))
    p = c.apply(_rpct)
    m = p.mean(axis=1).where(p.notna().sum(axis=1) >= 4)
    pc = _rpct(m)                 # 평균의 3년 백분위 — 극단 꼬리표용(점수에는 안 씀)
    lq = 1 + 4 * m / 100          # 평균판(공식)
    lq_v3 = 1 + 4 * pc / 100      # 이중 백분위판(12/2까지, 그림자)
    d = pd.DatetimeIndex(dates)
    pick = lambda x: x.reindex(x.index.union(d)).ffill(limit=3).reindex(d)
    show = pd.DataFrame({  # 화면용 원값(돈이 풀리는 쪽 부호를 원래 부호로 되돌림)
        "credit": -c["credit"], "fci": -c["fci"], "dollar": -c["dollar"],
        "pol2y": -c["pol2y"], "netliq": c["netliq"], "y10": -c["y10"]})
    score = pd.DataFrame({f"s_lq2_{k}": np.round(1 + 4 * p[k] / 100, 1) for k in KEYS})
    return {"raw": show.apply(pick), "score": score.apply(pick), "lq": np.round(np.round(pick(lq), 9), 1),
            "pct": pick(pc).round(0), "lq_v3": np.round(np.round(pick(lq_v3), 9), 1)}


def ext_tag(pct, lq=None):
    """극단 꼬리표(선생님 12/3 "극단적인 값은 애매"): 3년 백분위 5 이하·점수 1.0 → '3년 최저권', 95 이상·5.0 → '3년 최고권'."""
    if pct is None and lq is None:
        return None
    if (pct is not None and pct <= 5) or (lq is not None and lq <= 1.0):
        return "3년 최저권"
    if (pct is not None and pct >= 95) or (lq is not None and lq >= 5.0):
        return "3년 최고권"
    return None
