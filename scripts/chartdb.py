"""차트 데이터베이스 — 사이트에서 지표를 누르면 나오는 차트의 자료를 한 번 쌓아 두고, 매일은 새 값만 붙입니다.

선생님 지시(2026-11-23): "증시현황판, 트렌드캐치, 유동성 등의 지표에서 정량화가 가능해서 차트로 그려질 수 있는 건 클릭하면
차트로 나오게. 일단 데이터베이스를 구축해두고 새로운 값만 입력받아서 그리게. 매번 검색하지 말고."

python3 scripts/chartdb.py build     처음 한 번(또는 다시 쌓을 때): 저장소 자료 + 지수 장기 이력(네이버 2010-07~, FRED)으로 data/db/ 를 만듦
python3 scripts/chartdb.py update    매일(collect.py 끝에서 자동): series.json·시장 체력 기록·현황판에서 새 날짜만 붙임.
                                     인터넷에서 아무것도 다시 받지 않음. 마지막 날짜 값이 바뀌었으면(같은 날 다시 발간) 그 하루만 고침.
python3 scripts/chartdb.py check     catalog와 파일이 맞는지, 점수 구간이 collect.py와 같은지 검사

파일 (data/db/)
  catalog.json          지표 목록: 키 → {group, file, first, last, n, s(점수 있음), cuts(점수 구간), x(덧붙인 값)}
  <키>.json             {"key", "d": [날짜], "v": [값], "s": [점수 1~5, 있으면], "x": {이름: [값]} (있으면), "updated"}
  sectors.json          {"d": [날짜], "cols": {섹터: [그날 등락률 %]}}
키: board(spx·ixic·dji·ndx·kospi·vix·dxy·us10y, adv·dec·nh·nl·above50·above200·sp500_above50·sp500_above200), tc·tc_<지표>, lq·lq_<지표>
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
DB = os.path.join(DATA, "db")
KST = dt.timezone(dt.timedelta(hours=9))
LONG_START = "2010-01-01"

IDX = {"spx": ".INX", "ixic": ".IXIC", "dji": ".DJI", "ndx": ".NDX", "vix": ".VIX", "dxy": ".DXY"}
BOARD_KEYS = ["spx", "ixic", "dji", "ndx", "kospi", "vix", "dxy", "us10y"]
BREADTH_KEYS = ["adv", "dec", "nh", "nl", "above50", "above200", "sp500_above50", "sp500_above200"]
# 점수 구간 (collect.py의 TC·LQ와 같아야 함 — check 명령이 확인). hi: 값이 클수록 높은 점수, lo: 작을수록 높은 점수
CUTS = {
    "tc_fg": ("hi", [75, 55, 44, 24]), "tc_aaii": ("hi", [30, 20, -20, -30]), "tc_vix": ("lo", [15, 20, 30, 40]),
    "tc_hy": ("lo", [3, 4, 5, 7]), "tc_pc": ("lo", [0.4, 0.5, 1.0, 1.2]), "tc_margin": ("hi", [40, 20, -20, -30]),
    "tc_a200": ("hi", [70, 60, 30, 20]), "tc_rsi": ("hi", [70, 60, 30, 20]), "tc_dev": ("hi", [15, 10, -10, -15]),
    "lq_fed": ("hi", [5, 2, -2, -5]), "lq_nl": ("hi", [8, 3, -3, -8]), "lq_m2": ("hi", [8, 4, 0, -2]),
    "lq_effr": ("lo", [-0.5, -0.1, 0.1, 0.5]), "lq_hy": ("lo", [3, 4, 5, 7]), "lq_dxy": ("lo", [-5, -2, 2, 5]),
    "lq_margin": ("hi", [40, 20, -20, -30]), "lq_bank": ("hi", [10, 5, 0, -3]), "lq_vol": ("hi", [150, 120, 80, 60]),
    "lq_nfci": ("lo", [-0.5, -0.2, 0.2, 0.5]),
    "tc": ("hi", [4.5, 3.5, 2.5, 1.5]), "lq": ("hi", [4.5, 3.5, 2.5, 1.5]),
}
# 원값 열에 덧붙여 보여 줄 값(같은 날짜 기준)
EXTRA = {"lq_y10": {"chg": "lq_y10_chg"}, "lq_nl": {"lv": "lq_nl_level"}, "lq_effr": {"lv": "lq_effr_level"}}
SKIP = {"tc_n", "lq_w", "lq_y10_chg", "lq_nl_level", "lq_effr_level"}


def now():
    return dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")


def jload(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, p)


def rv(x, nd=4):
    if x is None:
        return None
    try:
        if x != x:  # NaN
            return None
    except TypeError:
        return None
    return round(float(x), nd)


def series_cols():
    s = jload(os.path.join(DATA, "series.json"))
    return s["dates"], s["cols"]


def keys_from_series(cols):
    """series.json에서 차트로 만들 키: 지수 8개 + 종합 2개 + tc_/lq_ 원값 열(점수 열 s_… 이 있는 것)."""
    ks = [k for k in BOARD_KEYS if k in cols] + [k for k in ("tc", "lq") if k in cols]
    for k in cols:
        if (k.startswith("tc_") or k.startswith("lq_")) and k not in SKIP and ("s_" + k) in cols:
            ks.append(k)
    return ks


def rows_from_series(key, dates, cols):
    """(날짜, 값, 점수, 덧붙인 값 dict) — 값이 있는 날만."""
    v = cols.get(key) or []
    s = cols.get("s_" + key)
    ex = EXTRA.get(key, {})
    out = []
    for i, d in enumerate(dates):
        if i >= len(v) or v[i] is None:
            continue
        out.append((d, rv(v[i]), (None if s is None or s[i] is None else int(s[i])), {n: rv((cols.get(c) or [None] * len(dates))[i]) for n, c in ex.items()}))
    return out


def breadth_rows(key):
    bh = jload(os.path.join(DATA, "hist", "breadth.json"), {})
    out = {d: r.get(key) for d, r in bh.items() if r.get(key) is not None}
    if key in ("sp500_above200", "sp500_above50"):
        long = jload(os.path.join(DATA, "hist", "sp500_a200.json" if key == "sp500_above200" else "sp500_a50.json"), {})
        for d, x in long.items():
            if x is not None:
                out[d] = x                          # 긴 기록(2017~)이 같은 날 값을 정함 — 화면 그래프와 같게
    return sorted((d, rv(x, 2), None, {}) for d, x in out.items())


def sector_rows():
    bdir = os.path.join(DATA, "board")
    out = []
    for f in sorted(os.listdir(bdir)) if os.path.isdir(bdir) else []:
        b = jload(os.path.join(bdir, f), {})
        sp = b.get("sector_perf") or []
        if sp:
            out.append((f[:-5], {x["name"]: rv(x.get("chg"), 2) for x in sp}))
    return out


def file_of(key):
    return os.path.join(DB, f"{key}.json")


def write_series(key, group, rows):
    obj = {"key": key, "group": group, "d": [r[0] for r in rows], "v": [r[1] for r in rows], "updated": now()}
    if any(r[2] is not None for r in rows):
        obj["s"] = [r[2] for r in rows]
    names = sorted({n for r in rows for n in r[3]})
    if names:
        obj["x"] = {n: [r[3].get(n) for r in rows] for n in names}
    jsave(file_of(key), obj)
    return obj


def cat_entry(key, group, obj):
    e = {"group": group, "file": f"data/db/{key}.json", "first": obj["d"][0] if obj["d"] else None,
         "last": obj["d"][-1] if obj["d"] else None, "n": len(obj["d"]), "s": "s" in obj}
    if key in CUTS:
        e["cuts"] = {"dir": CUTS[key][0], "at": CUTS[key][1]}
    if obj.get("x"):
        e["x"] = list(obj["x"])
    return e


def group_of(key):
    return "tc" if key == "tc" or key.startswith("tc_") else "lq" if key == "lq" or key.startswith("lq_") else "board"


# ---------------------------------------------------------------- 처음 쌓기
def long_history():
    """지수 장기 이력(처음 한 번만): 네이버 해외지수 2010-07~, 코스피 네이버, 미 10년물 FRED."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import sources as SRC
    out = {}
    for k, code in IDX.items():
        try:
            s = SRC.naver_chart("index", code)
            out[k] = {f"{d:%Y-%m-%d}": rv(x) for d, x in s.items()}
        except Exception as ex:  # noqa: BLE001
            print(f"! {k} 장기 이력 실패: {ex}", file=sys.stderr)
    try:
        import re
        x = SRC.http("https://fchart.stock.naver.com/sise.nhn?symbol=KOSPI&timeframe=day&count=4500&requestType=0").decode("euc-kr")
        out["kospi"] = {f"{a[:4]}-{a[4:6]}-{a[6:]}": rv(float(b)) for a, b in re.findall(r'data="(\d{8})\|[^|]*\|[^|]*\|[^|]*\|([^|]*)\|', x) if a >= "20100101"}
    except Exception as ex:  # noqa: BLE001
        print(f"! 코스피 장기 이력 실패: {ex}", file=sys.stderr)
    try:
        s = SRC.fred("DGS10", LONG_START)
        out["us10y"] = {f"{d:%Y-%m-%d}": rv(x) for d, x in s.items()}
    except Exception as ex:  # noqa: BLE001
        print(f"! 10년물 장기 이력 실패: {ex}", file=sys.stderr)
    return out


def build(with_long=True):
    dates, cols = series_cols()
    cat = {"_안내": "차트 데이터베이스 목록. scripts/chartdb.py가 만들고 매일 새 값만 붙입니다(인터넷에서 다시 받지 않음).",
           "built": now(), "updated": now(), "series": {}}
    long = long_history() if with_long else {}
    for key in keys_from_series(cols):
        rows = rows_from_series(key, dates, cols)
        if key in long:
            have = {r[0] for r in rows}
            first = rows[0][0] if rows else "9999"
            rows = sorted([(d, x, None, {}) for d, x in long[key].items() if x is not None and d < first and d not in have] + rows)
        obj = write_series(key, group_of(key), rows)
        cat["series"][key] = cat_entry(key, group_of(key), obj)
    for key in BREADTH_KEYS:
        rows = breadth_rows(key)
        if rows:
            obj = write_series(key, "board", rows)
            cat["series"][key] = cat_entry(key, "board", obj)
    sec = sector_rows()
    if sec:
        names = sorted({n for _, r in sec for n in r})
        jsave(os.path.join(DB, "sectors.json"), {"key": "sectors", "d": [d for d, _ in sec], "cols": {n: [r.get(n) for _, r in sec] for n in names}, "updated": now()})
        cat["series"]["sectors"] = {"group": "board", "file": "data/db/sectors.json", "first": sec[0][0], "last": sec[-1][0], "n": len(sec), "s": False, "multi": True}
    old = jload(os.path.join(DB, "catalog.json"), {}) or {}
    for k, e in (old.get("series") or {}).items():   # 원/달러·WTI·금·비트코인(scripts/macro_db.py, group macro)은 남긴다
        if e.get("group") == "macro" and k not in cat["series"]:
            cat["series"][k] = e
    jsave(os.path.join(DB, "catalog.json"), cat)
    print(json.dumps({"built": len(cat["series"]), "keys": sorted(cat["series"])}, ensure_ascii=False))


# ---------------------------------------------------------------- 매일: 새 값만
def merge(obj, rows):
    """rows 중 마지막 날짜보다 새 날만 붙이고, 마지막 날짜와 같은 날은 값이 바뀌었으면 고친다. 바뀐 줄 수를 돌려준다."""
    d = obj["d"]
    last = d[-1] if d else ""
    n = 0
    for r in rows:
        if r[0] < last:
            continue
        if r[0] == last and d:
            i = len(d) - 1
            if obj["v"][i] != r[1] or ("s" in obj and obj["s"][i] != r[2]) or any(obj.get("x", {}).get(k, [None])[i] != v for k, v in r[3].items()):
                obj["v"][i] = r[1]
                if "s" in obj:
                    obj["s"][i] = r[2]
                for k, v in r[3].items():
                    obj.setdefault("x", {}).setdefault(k, [None] * len(d))[i] = v
                n += 1
            continue
        d.append(r[0])
        obj["v"].append(r[1])
        if "s" in obj or r[2] is not None:
            obj.setdefault("s", [None] * (len(d) - 1)).append(r[2])
        for k in set(obj.get("x", {})) | set(r[3]):
            obj.setdefault("x", {}).setdefault(k, [None] * (len(d) - 1)).append(r[3].get(k))
        n += 1
    return n


def update():
    cat = jload(os.path.join(DB, "catalog.json"))
    if not cat:
        print("차트 DB가 없어 처음부터 쌓습니다(build).")
        return build()
    dates, cols = series_cols()
    changed = {}
    plan = [(k, group_of(k), lambda k=k: rows_from_series(k, dates, cols)) for k in keys_from_series(cols)]
    plan += [(k, "board", lambda k=k: breadth_rows(k)) for k in BREADTH_KEYS]
    for key, group, rows_fn in plan:
        obj = jload(file_of(key))
        if obj is None:                             # 새로 생긴 지표(예: 위원회가 넣은 새 팩터) → 있는 자료로 새 파일
            rows = rows_fn()
            if not rows:
                continue
            obj = write_series(key, group, rows)
            cat["series"][key] = cat_entry(key, group, obj)
            changed[key] = len(rows)
            continue
        rows = rows_fn()
        last = obj["d"][-1] if obj["d"] else ""
        n = merge(obj, [r for r in rows if r[0] >= last])
        if n:
            obj["updated"] = now()
            jsave(file_of(key), obj)
            cat["series"][key] = cat_entry(key, group, obj)
            changed[key] = n
    sec = sector_rows()
    so = jload(os.path.join(DB, "sectors.json"))
    if sec:
        if so is None:
            so = {"key": "sectors", "d": [], "cols": {}}
        n = 0
        for d, r in sec:
            if so["d"] and d < so["d"][-1]:
                continue
            if so["d"] and d == so["d"][-1]:
                i = len(so["d"]) - 1
                for nm, x in r.items():
                    so["cols"].setdefault(nm, [None] * len(so["d"]))[i] = x
                continue
            so["d"].append(d)
            for nm in set(so["cols"]) | set(r):
                so["cols"].setdefault(nm, [None] * (len(so["d"]) - 1)).append(r.get(nm))
            n += 1
        if n:
            so["updated"] = now()
            jsave(os.path.join(DB, "sectors.json"), so)
            cat["series"]["sectors"] = {"group": "board", "file": "data/db/sectors.json", "first": so["d"][0], "last": so["d"][-1], "n": len(so["d"]), "s": False, "multi": True}
            changed["sectors"] = n
    cat["updated"] = now()
    jsave(os.path.join(DB, "catalog.json"), cat)
    print(json.dumps({"차트DB_새값": changed or "없음"}, ensure_ascii=False))
    return changed


# ---------------------------------------------------------------- 검사
def check():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    errs = []
    try:
        import collect as COL
        for k, (dr, at) in CUTS.items():
            if k in ("tc", "lq"):
                continue
            grp, key = k.split("_", 1)
            fn = (COL.TC if grp == "tc" else COL.LQ).get(key)
            if fn is None:
                continue
            for v in [x + e for x in at for e in (-0.01, 0.01)] + [at[0] + 100 if dr == "hi" else at[0] - 100, at[-1] - 100 if dr == "hi" else at[-1] + 100]:
                mine = next((5 - j for j, c in enumerate(at) if (v > c if dr == "hi" else v < c)), 1)
                if fn(v) != mine:
                    errs.append(f"{k}: 값 {v}에서 collect {fn(v)} ≠ chartdb {mine}")
                    break
    except Exception as ex:  # noqa: BLE001
        errs.append(f"collect.py 대조 실패: {ex}")
    cat = jload(os.path.join(DB, "catalog.json"), {})
    for k, e in (cat.get("series") or {}).items():
        o = jload(os.path.join(ROOT, e["file"]))
        if o is None:
            errs.append(f"{k}: 파일 없음")
            continue
        n = len(o["d"])
        if n != e["n"] or (n and (o["d"][0] != e["first"] or o["d"][-1] != e["last"])):
            errs.append(f"{k}: catalog와 파일이 다름")
        if o["d"] != sorted(set(o["d"])):
            errs.append(f"{k}: 날짜 순서·중복 문제")
        for arr in [o.get("v")] + ([o["s"]] if "s" in o else []) + list((o.get("x") or {}).values()) + list((o.get("cols") or {}).values()):
            if arr is not None and len(arr) != n:
                errs.append(f"{k}: 배열 길이 다름")
                break
    print(json.dumps({"오류": errs or "없음", "지표": len(cat.get("series") or {})}, ensure_ascii=False))
    return not errs


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("build", "update", "check"):
        sys.exit(__doc__)
    if a[0] == "build":
        build(with_long="--no-long" not in a)
    elif a[0] == "update":
        update()
    else:
        sys.exit(0 if check() else 1)
