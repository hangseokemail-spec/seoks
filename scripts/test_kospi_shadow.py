#!/usr/bin/env python3
"""코스피 비교 기록이 공식 근거에 새지 않는지(12/22 다9) — python3 scripts/test_kospi_shadow.py
비교를 켠 판·끈 판·일부러 실패시킨 판의 weights_brief.json이 글자까지 같아야 한다. 임시 폴더에만 쓴다."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weights_eval as E  # noqa: E402

real = E.kospi_shadow
lv = "quarterly"
with tempfile.TemporaryDirectory() as t:
    def brief(name, fn, path):
        E.RAW, E.KOSPI_SHADOW, E.kospi_shadow = os.path.join(t, name), path, fn
        E.cmd_brief(lv)
        return open(os.path.join(E.RAW, "weights_brief.json"), encoding="utf-8").read()
    good = os.path.join(t, "s", "k.jsonl")
    open(os.path.join(t, "막힘"), "w").close()
    on, off = brief("on", real, good), brief("off", lambda *a: None, good)
    bad = brief("bad", real, os.path.join(t, "막힘", "k.jsonl"))   # 폴더 자리에 파일 — 쓰기 실패
    assert on == off == bad, "비교 기록이 공식 근거를 바꿈"
    assert "kospi_next" not in on and "kospi_same" not in on
    rows = [json.loads(x) for x in open(good, encoding="utf-8")]
    assert len(rows) == 1 and rows[0]["오류"] is None and rows[0]["값"]["풍향계_next_60"]["n주_같은표본"] > 20
    df = E.load_df()
    assert E.fwd(df.drop(columns="kospi_next"), "kospi", 20, "next").isna().all(), "열이 없으면 빈칸"
    assert E.KOSPI_ENTRY == "same" and E.fwd(df, "kospi", 20).equals(E.fwd(df, "kospi", 20, "same"))
print("코스피 비교 격리 시험 통과")
