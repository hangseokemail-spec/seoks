"""팩터 종합 판정 — 증시현황판의 목적은 '증시 방향(사기·기다리기·줄이기)을 미리 맞히는 것'입니다.
논문·자료에서 찾은 후보(팩터 도서관)와 이미 등록된 팩터를 다섯 가지로 따져 한 표로 정리합니다(선생님 지시 2026-11-23).

python3 scripts/factor_judge.py run     → data/raw/factor_judge.json, 도서관 후보마다 'judge' 요약 (오늘 시험실 결과가 없으면 먼저 시험실을 돌림)
python3 scripts/factor_judge.py show    → 판정표만 출력
python3 scripts/factor_judge.py check   → 도서관 점검(새 후보 정의가 맞는지, 근거 논문 키가 있는지) — 월간 논문 조사로 후보를 보탠 뒤 run 전에

다섯 가지 질문
  ① 무료로 얻을 수 있나: 출처가 FRED 공개 자료·네이버 공개 시세·공식 기관 CSV·저장소 자체 계산뿐인가(유료·열쇠 필수·스크래핑 요약값은 안 됨).
  ② 규칙적으로 얻을 수 있나: 자료가 3년 이상 있고, 관측 간격이 일정하며(95% 간격 ≤ 중앙값의 3배 또는 중앙값+7일), 지금도 나오는가(마지막 관측이 오래됨 기준 안).
  ③ 앞날을 맞히나: 시험실(factor_lab.py) 결과로 열 가지 점검 — 설계(논문) 방향, 크기, 앞·뒤 절반, 2020년 제외, 최근, 나스닥100,
     우연 아님(날짜 밀기 p), 여러 후보 감안(q), VIX 몫을 빼도 남는 정보, 급락 앞 경고. 등급: 강함 / 보통 / 약함 / 반대.
  ④ 지금 현황판에 넣을 수 있나: 관찰 등록 여부, 겹침(지금 지표와 0.7 미만), 2023년 이후 점수 52주 이상, 풍향계에 섞어도 나빠지지 않는가.
  ⑤ 넣는다면 가중치는: 지금 VIX 점수가 받는 몫을 잣대로, '새 정보'의 크기만큼(아래 식). 처음에는 목표의 절반에서 시작하고 단계 한도 안.
     목표(풍향계 안 몫) = VIX의 풍향계 몫 × (새 정보 IC ÷ VIX 장기 13주 IC) × (1 − 겹침²) × 믿음
       새 정보 IC = min(13주 IC, VIX 몫을 뺀 13주 IC), 믿음 = 앞·뒤 절반·2020 제외·최근·나스닥100·우연 아님 중 통과 비율
     그룹 가중치 = 풍향계 안 몫 ÷ (트렌드캐치면 심리 비중, 유동성이면 유동성 비중)
판정은 위원회(넣기·빼기·등록)와 결정 모델(기존 가중치)의 참고 자료입니다. 결정은 그분들이 합니다.
"""
import datetime as dt
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import factors as FA  # noqa: E402
import factor_lab as LAB  # noqa: E402
import sources as SRC  # noqa: E402

ROOT = FA.ROOT
OUT = os.path.join(ROOT, "data", "raw", "factor_judge.json")
WFILE = os.path.join(ROOT, "data", "weights.json")
PURPOSE = "증시현황판의 목적은 증시 방향(사기·기다리기·줄이기)을 미리 맞히는 것입니다. 모든 판정은 이 목적에 비추어 봅니다."

FREE = {"fred": "FRED 공개 자료(열쇠 없이 CSV로도 받음)", "naver": "네이버 공개 시세(해외 선물·ETF 종가)",
        "naver_index": "네이버 공개 지수 종가", "csv": "공식 기관 공개 CSV", "hist": "저장소에 매일 쌓는 자체 계산"}
P_OK, Q_OK, RESID_OK, OVER_MAX, WEEKS_MIN = 0.10, 0.20, 0.03, 0.70, 52


def today():
    return dt.datetime.now(LAB.KST).date().isoformat()


def r2(x):
    return None if x is None else round(float(x), 2)


# ---------------------------------------------------------------- ① 무료
def legs(src):
    t = src.get("type")
    if t == "fred":
        return [{"src": "fred", "id": src["id"]}]
    if t == "fred_ratio":
        return [{"src": "fred", "id": src["num"]}, {"src": "fred", "id": src["den"]}]
    if t == "mix":
        return [x for x in (src.get("num"), src.get("den")) if x]
    if t == "calc":
        return list(SRC.CALC_LEGS[src["name"]][0])
    if t == "hist":
        return [{"src": "hist", "file": src.get("file")}]
    return [{"src": t or "?"}]


def gate_free(f, extra=None):
    out, ok = [], True
    for lg in legs(f["source"]):
        s = lg.get("src")
        if s in FREE:
            nm = SRC.leg_name(lg) if s != "hist" else f"data/hist/{lg.get('file')}"
            if s == "csv":
                nm = lg.get("url", "").split("/")[2] if "//" in lg.get("url", "") else lg.get("url")
            out.append(f"{nm} — {FREE[s]}")
        else:
            ok = False
            out.append(f"{s}: 무료 공개 출처로 확인되지 않음")
    acc = (extra or {}).get("access")
    if acc and acc.get("무료") is False:
        ok = False
        out.append("도서관 메모: " + str(acc.get("메모", "유료/제한")))
    return {"통과": ok, "출처": out, "열쇠": "필요 없음" if ok else "확인 필요"}


# ---------------------------------------------------------------- ② 정기
def cadence(med):
    return "매일" if med <= 3 else "매주" if med <= 8 else "매월" if med <= 40 else "분기" if med <= 100 else "드묾"


def gate_regular(o, f, reg):
    g = o.get("규칙성")
    if not g:
        return {"통과": False, "이유": o.get("오류") or "자료를 받지 못함"}
    med, p95 = g["간격_중앙값(일)"], g["간격_95%(일)"]
    chk = {"3년 이상": g["년"] >= 3,
           "간격 일정": p95 <= max(3 * med, med + 7),
           "지금도 나옴": g["마지막_뒤_지난날"] <= (f.get("stale_days") or 7) + 3}
    if reg and (reg.get("fetch") or {}).get("ok") is False:
        chk["저장소 받기 성공"] = False
    return {"통과": all(chk.values()), "점검": chk, "주기": cadence(med), "기간": f"{g['시작']}~{g['마지막']} ({g['년']}년)",
            "장기_시험": g["시작"] <= "2012-12-31", "공개_지연(일)": f.get("lag_days"), "마지막_뒤_지난날": g["마지막_뒤_지난날"]}


# ---------------------------------------------------------------- ③ 예측력
def gate_predict(o):
    I = o.get("IC") or {}
    a13, a4, n13 = I.get("spx_13주") or {}, I.get("spx_4주") or {}, I.get("ndx_13주") or {}
    v = a13.get("ic")
    if v is None:
        return {"등급": "자료 부족", "점수": 0, "점검": {}}
    pos = lambda x: None if x is None else x > 0  # noqa: E731
    rv = (o.get("장기_VIX점수와") or {}).get("VIX몫_뺀_13주IC")
    cr = o.get("급락_13주안_10%") or {}
    sell, buy = cr.get("매도쪽(1~2점)일때%"), cr.get("매수쪽(4~5점)일때%")
    chk = {"논문·설계 방향대로(13주 IC>0)": v > 0,
           "크기(13주 IC ≥ 0.10)": v >= 0.10,
           "앞·뒤 절반 같은 방향": bool(pos(a13.get("앞절반")) and pos(a13.get("뒤절반"))),
           "2020 빼도 같은 방향": bool(pos(a13.get("2020빼고"))),
           "최근(2023-09~) 같은 방향": pos(a13.get("최근")),
           "나스닥100도 같은 방향": bool(pos(n13.get("ic"))),
           f"우연 아님(날짜 밀기 p ≤ {P_OK})": None if a13.get("밀기_p") is None else a13["밀기_p"] <= P_OK,
           f"여러 후보 감안(q ≤ {Q_OK})": None if a13.get("q") is None else a13["q"] <= Q_OK,
           f"VIX 몫 빼도 남음(≥ {RESID_OK})": None if rv is None else rv >= RESID_OK,
           "급락 앞 경고(매도 쪽일 때 급락이 더 잦음)": None if sell is None or buy is None else sell > buy}
    ks = list(chk)
    core = [chk[ks[2]], chk[ks[3]], chk[ks[5]]]
    if v <= -0.10 and (a13.get("앞절반") or 0) < 0 and (a13.get("뒤절반") or 0) < 0:
        grade = "반대"
    elif v >= 0.10 and all(core) and chk[ks[4]] is not False and chk[ks[6]] and chk[ks[8]] is not False:
        grade = "강함"
    elif v >= 0.05 and chk[ks[2]] and chk[ks[3]]:
        grade = "보통"
    else:
        grade = "약함"
    trust_keys = [ks[2], ks[3], ks[4], ks[5], ks[6]]
    tv = [chk[k] for k in trust_keys if chk[k] is not None]
    return {"등급": grade, "점수": sum(1 for x in chk.values() if x), "만점": sum(1 for x in chk.values() if x is not None), "점검": chk,
            "13주IC": v, "4주IC": a4.get("ic"), "밀기_p": a13.get("밀기_p"), "q": a13.get("q"), "VIX몫_뺀_13주IC": rv,
            "믿음": round(sum(tv) / len(tv), 2) if tv else 0.0,
            "급락_매도쪽%": sell, "급락_매수쪽%": buy, "신호성적_13주": o.get("신호성적_13주")}


# ---------------------------------------------------------------- ⑤ 가중치 잣대
def scale():
    W = json.load(open(WFILE, encoding="utf-8"))
    v = W["versions"][-1]
    lab = json.load(open(LAB.OUT, encoding="utf-8"))
    vic = ((lab.get("기준선_지금_VIX점수(장기)") or {}).get("13주") or {}).get("ic")
    sent = float(v["wind"]["sent"])
    return {"버전": v["v"], "VIX_가중치%": float(v["tc"]["vix"]), "심리_비중": sent, "유동성_비중": round(1 - sent, 3),
            "VIX_풍향계몫%": round(float(v["tc"]["vix"]) * sent, 2), "VIX_장기_13주IC": vic,
            "그룹_최대": {g: W["rules"][g]["max"] for g in ("tc", "lq")},
            "단계_한도": {W["rules"]["levels"][lv]["이름"]: {"tc": W["rules"]["levels"][lv]["factors"]["add_tc"],
                                                          "lq": W["rules"]["levels"][lv]["factors"]["add_lq"]} for lv in ("weekly", "monthly", "quarterly")},
            "지금_가중치": {"tc": v["tc"], "lq": v["lq"]}}


def weight(o, f, P, S):
    ov = abs((o.get("겹침_최대") or {}).get("상관") or 0)
    ic13 = P.get("13주IC") or 0
    rv = P.get("VIX몫_뺀_13주IC")
    new = max(0.0, min(ic13, rv) if rv is not None else ic13)
    if not S.get("VIX_장기_13주IC") or new <= 0:
        return {"목표%": 0.0, "처음%": 0.0, "새정보_IC": r2(new), "겹침": r2(ov), "믿음": P.get("믿음")}
    share = S["VIX_풍향계몫%"] * new / S["VIX_장기_13주IC"] * (1 - ov ** 2) * (P.get("믿음") or 0)
    g = f["group"]
    tgt = min(share / (S["심리_비중"] if g == "tc" else S["유동성_비중"]), S["그룹_최대"][g])
    start = math.floor(tgt / 2 * 2) / 2              # 목표의 절반, 0.5 단위 내림
    return {"목표%": round(tgt, 2), "처음%": start, "단계별_처음%": {k: min(start, lim[g]) for k, lim in S["단계_한도"].items()},
            "새정보_IC": r2(new), "겹침": r2(ov), "믿음": P.get("믿음"), "풍향계_안_몫%": round(share, 2)}


# ---------------------------------------------------------------- ④ 넣기 자격 + 종합
ORDER = ["넣기 권장", "관찰 등록 권장", "유지", "줄이기 검토", "빼기 검토", "겹침 큼 — 비슷한 지표와 비교", "관찰 계속",
         "관찰 끝 검토", "후보로 둠", "보류(반대)", "출처·정기성 확인 필요", "자료 부족"]


def gate_now(key, o, f, reg, G1, G2, P, Wt, S):
    st = (reg or {}).get("status")
    ov = abs((o.get("겹침_최대") or {}).get("상관") or 0)
    weeks = o.get("2023이후_점수주") or 0
    mix = (((o.get("풍향계에_3%_섞기") or {}).get("13주")) or {}).get("변화")
    chk = {"관찰 등록됨": st in ("watch", "active"), f"겹침 {OVER_MAX} 미만": ov < OVER_MAX,
           f"2023년 이후 점수 {WEEKS_MIN}주 이상": weeks >= WEEKS_MIN, "풍향계에 섞어도 나빠지지 않음": None if mix is None else mix >= -0.005}
    g = P["등급"]
    if not (G1["통과"] and G2["통과"]):
        res = "출처·정기성 확인 필요"
    elif g == "자료 부족":
        res = "자료 부족"
    elif st == "active":
        cur = S["지금_가중치"][f["group"]].get(key)
        res = "유지" if g in ("강함", "보통") else ("줄이기 검토" if g == "약함" else "빼기 검토")
        chk["지금 가중치%"] = cur
    elif st == "watch":
        if g == "강함" and all(v is not False for v in chk.values()):
            res = "넣기 권장"
        elif g == "강함":
            res = "겹침 큼 — 비슷한 지표와 비교" if ov >= OVER_MAX else "관찰 계속"
        elif g == "반대":
            res = "관찰 끝 검토"
        else:
            res = "관찰 계속"
    else:
        res = "관찰 등록 권장" if g in ("강함", "보통") else ("보류(반대)" if g == "반대" else "후보로 둠")
    return res, chk


def one_line(key, f, res, P, Wt, G2):
    s = f"{f['name']}: {res}"
    if P.get("13주IC") is not None:
        s += f" — 13주 IC {P['13주IC']:+.3f}, 예측력 {P['등급']}({P['점수']}/{P['만점']})"
    if res in ("넣기 권장", "관찰 등록 권장", "겹침 큼 — 비슷한 지표와 비교") and Wt.get("목표%"):
        s += f", 권장 처음 {Wt['처음%']}%p(목표 {Wt['목표%']}%)"
    if res == "유지" and Wt.get("목표%") is not None:
        s += f", 목표 {Wt['목표%']}%"
    if G2.get("주기"):
        s += f", {G2['주기']}·{G2.get('기간', '')}"
    return s


def run():
    lab = json.load(open(LAB.OUT, encoding="utf-8")) if os.path.exists(LAB.OUT) else {}
    if lab.get("date") != today():
        LAB.run(save=True)
        lab = json.load(open(LAB.OUT, encoding="utf-8"))
    lib = json.load(open(LAB.LIB, encoding="utf-8"))
    R = FA.load()
    S = scale()
    rows, full = [], {}
    for key, o in lab.get("results", {}).items():
        reg = R["factors"].get(key)
        cand = lib["candidates"].get(key) or {}
        f = reg or cand.get("def")
        if not f:
            continue
        G1 = gate_free(f, cand)
        G2 = gate_regular(o, f, reg)
        P = gate_predict(o)
        Wt = weight(o, f, P, S)
        res, G4 = gate_now(key, o, f, reg, G1, G2, P, Wt, S)
        full[key] = {"이름": f["name"], "그룹": "트렌드캐치" if f["group"] == "tc" else "유동성", "상태": (reg or {}).get("status") or cand.get("status") or "후보",
                     "근거_논문": [lib["papers"][p]["cite"] for p in cand.get("papers", []) if p in lib["papers"]],
                     "①무료": G1, "②정기": G2, "③예측력": P, "④지금_넣기": {"결론": res, "점검": G4}, "⑤가중치": Wt,
                     "한줄": one_line(key, f, res, P, Wt, G2)}
        rows.append({"키": key, "이름": f["name"], "그룹": full[key]["그룹"], "상태": full[key]["상태"], "결론": res, "예측력": P["등급"],
                     "점수": f"{P['점수']}/{P.get('만점', 0)}", "13주IC": P.get("13주IC"), "밀기_p": P.get("밀기_p"), "q": P.get("q"),
                     "VIX몫_뺀_IC": P.get("VIX몫_뺀_13주IC"), "겹침": Wt.get("겹침"), "무료": G1["통과"], "정기": G2["통과"],
                     "권장_처음%p": Wt.get("처음%") if res in ("넣기 권장", "관찰 등록 권장", "겹침 큼 — 비슷한 지표와 비교") else None,
                     "목표%": Wt.get("목표%")})
    rows.sort(key=lambda r: (ORDER.index(r["결론"]) if r["결론"] in ORDER else 99, -int(r["점수"].split("/")[0]), -(r["13주IC"] or -9)))
    reqs, seen = [], {}
    for x in (lib.get("requests") or []) + (R.get("requests") or []):
        if not isinstance(x, dict) or not x.get("key"):
            continue
        why = x.get("why")
        why = why if isinstance(why, list) else [why] if why else []
        if x["key"] in seen:
            seen[x["key"]]["이유"] += [w for w in why if w not in seen[x["key"]]["이유"]]
            continue
        seen[x["key"]] = {"키": x["key"], "이름": x.get("name") or x["key"], "결론": "출처 필요(무료·정기 출처를 아직 못 찾음)", "이유": why}
        reqs.append(seen[x["key"]])
    out = {"date": today(), "목적": PURPOSE, "방법": __doc__.split("다섯 가지 질문")[1].split("판정은 위원회")[0].strip(),
           "잣대": S, "기준값": {"우연_p": P_OK, "여러후보_q": Q_OK, "VIX몫_남음": RESID_OK, "겹침_최대": OVER_MAX, "2023이후_최소주": WEEKS_MIN},
           "주의": "판정은 참고용입니다. 넣기·빼기·등록은 위원회(Fable 2·Opus 3) 합의로, 기존 지표 가중치는 결정 모델이 단계 한도 안에서 정합니다. "
                   "여러 후보를 시험할수록 우연히 좋아 보이는 것이 생기므로 '우연 아님'과 '여러 후보 감안' 점검을 함께 보세요.",
           "요약": {k: sum(1 for r in rows if r["결론"] == k) for k in ORDER if any(r["결론"] == k for r in rows)},
           "판정표": rows, "출처_필요": reqs, "자세히": full}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, c in lib["candidates"].items():
        if k in full:
            j = full[k]
            c["judge"] = {"date": today(), "결론": j["④지금_넣기"]["결론"], "예측력": j["③예측력"]["등급"], "무료": j["①무료"]["통과"],
                          "정기": j["②정기"]["통과"], "권장_처음%p": j["⑤가중치"].get("처음%"), "목표%": j["⑤가중치"].get("목표%")}
    lib["judge_date"] = today()
    json.dump(lib, open(LAB.LIB, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


def digest(n=12):
    """위원회·결정 모델 근거 파일에 넣을 짧은 요약."""
    if not os.path.exists(OUT):
        return "종합 판정 없음(python3 scripts/factor_judge.py run)"
    o = json.load(open(OUT, encoding="utf-8"))
    top = [r for r in o["판정표"] if r["결론"] in ("넣기 권장", "관찰 등록 권장", "유지", "줄이기 검토", "빼기 검토", "겹침 큼 — 비슷한 지표와 비교", "관찰 끝 검토")]
    return {"date": o["date"], "목적": o["목적"], "방법": o["방법"], "기준값": o["기준값"], "주의": o["주의"], "요약": o["요약"],
            "잣대": {k: o["잣대"][k] for k in ("VIX_가중치%", "VIX_풍향계몫%", "VIX_장기_13주IC", "심리_비중", "단계_한도")},
            "눈여겨볼_것": [o["자세히"][r["키"]]["한줄"] for r in top][:n],
            "판정표": o["판정표"], "출처_필요": o["출처_필요"], "자세한_결과": os.path.relpath(OUT, ROOT)}


def check():
    lib = json.load(open(LAB.LIB, encoding="utf-8"))
    R = FA.load()
    bad = []
    for k, c in lib["candidates"].items():
        if not c.get("def"):
            bad.append(f"{k}: def 없음(출처를 못 찾았으면 requests로)")
            continue
        if k not in R["factors"]:
            bad += [f"{k}: {e}" for e in FA.validate(k, c["def"], R)]
        for p in c.get("papers", []):
            if p not in lib["papers"]:
                bad.append(f"{k}: 논문 키 '{p}'가 papers에 없음")
        if not c.get("papers") and not c.get("note"):
            bad.append(f"{k}: 근거 논문(papers)이나 메모(note)가 없음")
    for p, v in lib["papers"].items():
        for fld in ("cite", "finding"):
            if not v.get(fld):
                bad.append(f"논문 {p}: {fld} 없음")
    print("도서관 점검:", "문제 없음" if not bad else f"{len(bad)}건")
    for b in bad:
        print(" -", b)
    return bad


def show():
    o = json.load(open(OUT, encoding="utf-8"))
    print(o["date"], o["요약"])
    for r in o["판정표"]:
        print(f"{r['키']:10s} {r['결론']:16s} {r['예측력']:4s} {r['점수']:5s} IC13 {r['13주IC']} p {r['밀기_p']} q {r['q']} "
              f"VIX뺀 {r['VIX몫_뺀_IC']} 겹침 {r['겹침']} 무료 {r['무료']} 정기 {r['정기']} 처음 {r['권장_처음%p']} 목표 {r['목표%']} [{r['상태']}] {r['이름']}")
    for x in o["출처_필요"]:
        print(f"{x['키']:10s} {x['결론']} {x['이름']}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("run", "show", "check"):
        sys.exit(__doc__)
    if a[0] == "check":
        sys.exit(1 if check() else 0)
    if a[0] == "run":
        run()
    show()
