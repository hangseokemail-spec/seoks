# Seoks 증시현황판

매일 아침 미국 증시를 정리하는 현황판입니다. https://hangseokemail-spec.github.io/seoks/

- **증시현황판**: 3대 지수, 시장 Breadth, 52주 신고가 업종 분포, 대표 신고가 8선(BM·실적·포인트·주의)
- **트렌드캐치**: 시장 심리 9개 지표 → 1~5점 → 가중평균 (광기·과열·중립·불안·공포)
- **유동성**: 유동성 11개 지표 → 1~5점 → 가중평균 (풍부·우호·중립·긴축·경색)
- 날짜 칩·달력으로 과거 보기, 모든 수치는 눌러서 계산 방법 확인, 나스닥100·S&P500·코스피와의 상관

## 구조
- `liq12.html` — 「유동성 12지표 × 나스닥100」 차트 페이지(https://seoks.app/seoks/liq12.html, O-seoks-12지표차트): 열 때마다 `data/series.json`을 직접 읽어 11지표 `lq_<키>`+SOFR−IORB `mm_sofr_iorb`에 나스닥100을 겹쳐 그림(외부 라이브러리 없음). 유동성 탭 '12개 지표' 줄의 링크로 연다 — 따로 갱신할 일 없음
- `.github/workflows/keys-work.yml` + `scripts/actions_run.py` — 열쇠가 필요한 일. **매일 수집(`auto`)은 아침 작업의 깨우기(`.github/triggers/auto`)나 시간 예약(화~토 06:05부터 여러 번) 중 먼저 온 쪽이 한 번**, `data/manual.json`이 푸시되면 점수만 다시 계산(`recalc`), 그 밖에 알림·열쇠 확인·새 팩터 받기는 `.github/triggers/<일>` 신호로
- `scripts/toss_shadow.py` — 토스·한투 자료(허브 `core/toss/read.py`로만)의 그림자 기록 → `data/shadow/toss_kis.jsonl`(미국 거래일 한 줄, 계산 결과만 — 기록만, 점수에 안 씀). `auto`가 수집 뒤 부른다
- `scripts/wait_collect.py` — 아침 작업이 수집을 깨우고(`kick`) 결과를 기다림
- `scripts/put_value.py` — 선생님이 알려 준 웹 지표 값을 manual.json에 넣고 푸시(점수 자동 재계산). 예 `python3 scripts/put_value.py fg 2026-11-27 20`
- `scripts/fg_auto.py` — CNN 공포탐욕 자동(서버 작업 seoks-fg, 매일 18:15·21:15·23:45 KST, 키 없음): CNN을 직접 열지 않고 Benzinga 공개 RSS의 장 요약 기사(CNN 값 인용)만 읽어 manual.json의 빈 날짜를 채움. 기사가 미국 마감 약 11시간 뒤라 06:20 숫자판에는 전날 값, 그날 값은 Gemini 손 입력이 예비(2026-12-01 지휘 본부 O-hq-12월1일판단)
- `scripts/collect.py` — finviz Elite, 네이버 증권, FRED에서 수집해 `data/`에 JSON 생성 (키는 환경변수, 저장소에 없음)
- `scripts/liq2.py` — 유동성 2판(한국 2026-12-03 판부터 공식): 6지표 60거래일 변화의 3년 백분위 평균 → 1~5(평균판 12/3~, 이중 백분위판은 그림자 `lq2_v3`). collect.py가 불러 `lq2`·`lq2_<지표>`·`s_lq2_<지표>`·`lq2_pct`, 공식 `lq`(전환일부터 2판), 옛 판 `lq_old`를 쓴다. 시험 결과 `data/factors/liq2_test_2026-12-02.json`
- `scripts/analyze.py` — 지표별 예측력(선행·후행) 분석 → `data/analysis.json`
- `data/manual.json` — 웹에서 확인하는 지표(CNN F&G, AAII, Cboe Put/Call, FINRA 신용융자)
- `data/comments/` — 매일 Claude가 쓰는 코멘트 (해석·편집 = Claude Fable)
- `DAILY.md` — 매일 아침 Claude 예약 작업 절차 (수집·계산·검사·커밋·알림 = Claude Opus 5.5, 해석·편집 = Claude Fable)
- `FABLE.md` — 해석·편집 담당(Fable) 지침
- `scripts/brief.py` — Fable에게 넘길 자료 묶음(`data/raw/brief_<날짜>.json`, 커밋 안 됨)
- `scripts/check_comments.py` — 코멘트 형식·숫자 대조 검사
- `scripts/late_fix.py` — 8-b 직전, 해석 속 VIX·10년물 숫자를 06:20 다시 만든 숫자판 값으로(문장은 그대로, O-hq-12월2일준비 ③)
- `scripts/export_db.py` — 날짜별 기록 DB `data/db.csv` (구글 시트 'Seoks 날짜별 기록'이 IMPORTDATA로 읽음)
- `GUIDE.md` — 작업 지침서 개요(원칙·역할·일정·지침서 갱신 규칙). `scripts/guide_export.py`가 GUIDE·DAILY·FABLE·WEIGHTS와 현재 가중치를 한 문서로 묶어 구글 드라이브 'AI › 증시현황판'에 올림(바뀔 때마다 새 판, 이전 판은 '지난 판' 폴더). 기록은 `data/guide_sync.json`
- `data/factors.json` · `scripts/factors.py` — 새 팩터 등록부(관찰 → 사용 → 뺌)와 계산(공개 지연 반영, 최근 3년 위치 5등분 점수, 장기 성적). 원자료는 GitHub 작업 factors·매일 수집이 FRED에서 받음(`data/factors/`, 장기 지수 `data/hist/index_long.json`)
- `scripts/committee.py` — 새 팩터 위원회(Fable 2 · Opus 3): 근거(brief) → 1라운드 제안 → 안건(items) → 2라운드 투표 → 합의 집계(tally). WEIGHTS.md 8절
- `scripts/usday.py` — 아침 작업의 미국 날짜·휴장(Seoks 통합 휴장일 표 core/calendar.json, 조기 폐장 포함)·웹 지표 중 오늘 있어야 할 값(due)과 빠진 값(missing). DAILY.md 1·3단계
- `data/weights.json` — 지표 가중치와 풍향계 심리·유동성 비중의 버전 기록(적용 시작일별). 매주 일요일 점검(주간은 점검·그림자만, 바꾸기는 매달 첫 일요일 한 번 λ=n÷(n+20)만큼, 지표 넣고 빼기는 분기 — 선생님 결정 2026-11-28) — **가장 최신 Claude 모델**(지금 Fable 5.2)이 결정, Opus가 적용
- `scripts/weights.py` — 가중치 버전을 읽어 종합 점수·풍향계 계산 (collect.py·wind.py·brief.py가 사용)
- `scripts/weights_eval.py` / `WEIGHTS.md` — 가중치 점검: 근거 자료(brief: 풍향계 방향 적중 점검 + 지표별 관계) → 결정 모델이 후보 시험·결정 → Opus가 그대로 적용(apply)
- `scripts/backfill_sp500_ma.py` — S&P500 50·200일선 위 비율 과거값(2017~)을 구성종목 일봉으로 계산 (한 번만 실행)
- `apps-script/Code.gs` — 구글 시트 기록·구독자 메일

공개 데이터를 자동으로 모아 계산한 참고 자료이며 투자 권유가 아닙니다.

## 가중치 잠금 (2026-12-02 선생님 요청)
- 풍향계 화면의 '가중치 점검' 카드는 비밀번호를 넣어야 보인다. 비밀번호 원문은 어디에도 두지 않고, `assets/app.js`의 `WLOCK`에 PBKDF2(SHA-256, 21만 번) 솔트·해시만 둔다. 맞으면 이 기기(localStorage `seoks-wlock-v1`) 또는 이번 창(sessionStorage)에 기억하고, 카드의 '잠그기'로 다시 잠근다.
- 비밀번호를 바꿀 때: `python3 -c "import hashlib,os,base64;s=os.urandom(16);print(base64.b64encode(s).decode(),base64.b64encode(hashlib.pbkdf2_hmac('sha256',b'새비밀번호',s,210000)).decode())"`로 솔트·해시를 만들어 `WLOCK`만 바꾸고 `index.html`의 `app.js?v=` 꼬리표를 올린다(해시가 바뀌면 기억해 둔 기기도 다시 묻는다).
- 화면 가림막이다: 원자료 `data/weights.json`·`data/shadow/`·`WEIGHTS.md`는 공개 저장소에 그대로 있다. 원자료까지 숨기려면 가중치 파일을 비공개 저장소(seoks-ledger)로 옮기고 수집 액션이 거기서 읽게 해야 한다(지휘 본부 판단).
