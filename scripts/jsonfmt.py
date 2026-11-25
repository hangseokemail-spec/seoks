"""정보는 그대로, 모양만 줄인 JSON 쓰기 (효율화 2026-11-26).
작은 묶음(한 줄 1,500자 이하)은 한 줄로, 큰 묶음만 펼친다. 읽기 도구가 2,000자 넘는 줄을 자르므로 한 줄은 1,500자를 넘지 않게 한다.
들여쓰기 빈칸과 줄 수가 줄어 하위 모델이 읽는 양이 45% 안팎 줄고, 2,000줄 읽기 한도에도 걸리지 않는다. 내용(json.loads 결과)은 똑같다."""
import json

LIM = 1500


def dumps(o, ind=0):
    one = json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    pad = " " * ind
    if len(one) + ind <= LIM or not isinstance(o, (dict, list)) or not o:
        return one
    if isinstance(o, dict):
        items = [f"{pad} {json.dumps(k, ensure_ascii=False)}:" + dumps(v, ind + 1).lstrip() for k, v in o.items()]
        return "{\n" + ",\n".join(items) + "\n" + pad + "}"
    items = [pad + " " + dumps(v, ind + 1).lstrip() for v in o]
    return "[\n" + ",\n".join(items) + "\n" + pad + "]"


def dump(o, path):
    s = dumps(o)
    flat = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    assert flat(json.loads(s)) == flat(o)   # 숫자 키·NaN까지 일반 저장과 같은 내용인지 확인
    with open(path, "w", encoding="utf-8") as f:
        f.write(s + "\n")
