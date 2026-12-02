# 증시 풍향계(seoks) — 이 저장소에서 일하는 Claude에게

https://hangseokemail-spec.github.io/seoks/ — 생각의 층 ② '정량 수치로 매크로 변화 찾기'. 맡는 곳: claude.ai 계정 A 프로젝트 「증시 풍향계」.
통합 계획은 허브 저장소 hangseokemail-spec/hangseokemail-spec.github.io 의 core/REMODEL.md(우선)와 core/PLAN.md. 이 앱 주문은 허브 core/orders/seoks.md, 상태는 core/STATUS.md 현황판 줄(그 줄만 고친다).

## 먼저 읽을 것
- `DAILY.md` — 매일 아침 작업(화~토 05:56 시작, **06:28:30 숫자판 푸시 → 06:30 공개, 06:40 해석**)
- `WEIGHTS.md` — 가중치 점검(매주 일요일 10:47): 주간은 점검·그림자만, 바꾸기는 매달 첫 일요일 한 번 ±0.05 이하(λ = n÷(n+20), 관문 셋), 지표 넣고 빼기는 분기(선생님 확인)
- `GUIDE.md`(원칙·역할·일정), `FABLE.md`(해석 담당 지침), `README.md`(파일 구조)

## 꼭 지킬 것
- 한국어로만 — 보고·진행 설명·커밋 메시지·하위 에이전트 지시까지.
- 키·비밀번호·보유 종목은 어디에도 쓰지 않는다(키는 GitHub 비밀값에만, 키가 필요한 일은 `.github/triggers/<일>`로 keys-work 액션에).
- 올리기 전 `git pull --rebase`(keys-work 액션이 하루 몇 번 data를 커밋). 신원 `hangseokemail-spec` / `hangseokemail-spec@users.noreply.github.com`.
- 마감이 먼저. 늦게 온 정보로 고치면 그날 반영하고 판 머리에 「수정판 HH:MM — 무엇을 고쳤나」(코멘트 JSON `revised`).
- 가중치·규칙을 바꾸는 판단은 허브 core/decisions/APP_DECIDE.md 순서(채점 → 권고 읽기 → 미리 적는 예측 → decision 줄 먼저 푸시 → 그림자).
- **코멘트는 '무엇을 볼까 → 무슨 뜻인가 → 해석'**(2026-12-02 선생님, 주문 O-seoks-코멘트관점): 핵심·심리·유동성 코멘트에 매매 권유 문장·과거 성적은 쓰지 않는다(판단은 Bridge Brief 한 곳, Bridge Wind 탭이 이 화면을 보여 줌). 총평·종합의견·판단 보조는 비워도 된다. 자세한 것은 FABLE.md 맨 위 ★절, 검사는 check_comments.py.
- 위험 바늘 R은 매일 움직인다. 꼭지·바닥 날짜를 맞힌다고 말하지 않는다. 투자 권유가 아니라는 고지를 지킨다.
- **토스·한투 자료는 허브 `core/toss/read.py`로만 읽는다**(허브 공지 2026-11-29 17:35, 선생님 지시 "투자 앱에 전체적으로 공지해") — 토스증권·한국투자증권을 직접 부르지 않고 키를 묻지 않는다. 1단계는 `scripts/toss_shadow.py`가 `auto` 수집 뒤 원/달러 교차 확인(토스 fx vs 야후, 0.5%)·순 신고가(한투)·개미 온도계(토스 고객 상위 20)·국내 신용÷예탁(한투)을 `data/shadow/toss_kis.jsonl`에 **기록만**(점수·가중치·화면에 안 씀). 없으면 원래 원천 그대로, 공개에는 계산 결과만·출처 "토스증권"·"한국투자증권". 그림자 팩터 심사(2단계)는 지휘 본부 공통 지표(signals.json) 편지 뒤 WEIGHTS.md 규칙대로.
- 새 거시 팩터는 Seoks 검증실의 매달 심사를 거쳐 허브 core/series에 등록된 것만 시험실에 넣는다.
- 작업이 끝나면 허브 core/ops/README.md대로 토큰·외부 API를 적는다.
- 문제를 말할 때는 대안을 함께. 선생님께 일을 넘기지 않는다(로그인·비밀값만 예외).
- 지침 파일이나 가중치가 바뀌면 구글 드라이브 'AI › 증시현황판' 지침서를 새 판으로(GUIDE.md 7절).
