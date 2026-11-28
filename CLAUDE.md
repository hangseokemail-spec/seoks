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
- 위험 바늘 R은 매일 움직인다. 꼭지·바닥 날짜를 맞힌다고 말하지 않는다. 투자 권유가 아니라는 고지를 지킨다.
- 새 거시 팩터는 Seoks 검증실의 매달 심사를 거쳐 허브 core/series에 등록된 것만 시험실에 넣는다.
- 작업이 끝나면 허브 core/ops/README.md대로 토큰·외부 API를 적는다.
- 문제를 말할 때는 대안을 함께. 선생님께 일을 넘기지 않는다(로그인·비밀값만 예외).
- 지침 파일이나 가중치가 바뀌면 구글 드라이브 'AI › 증시현황판' 지침서를 새 판으로(GUIDE.md 7절).
