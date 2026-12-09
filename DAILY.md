# Seoks 매일 아침 작업 절차 (Claude 예약 작업용)

한국 시각 **화~토 05:56**에 시작한다(미국 월~금 정규장 마감분, 서머타임과 관계없이 같은 시각). 컴퓨터는 필요 없다(클라우드 실행). (통합 계획 2-1절은 이 작업을 계정 A의 06:12 예약으로 옮기려 했으나, 06:12 시작으로는 06:30 발간도 빠듯하므로 05:56 시작을 지킨다 — STATUS.md에 적음.)
**숫자 수집(collect.py·analyze.py)은 GitHub 작업 keys-work의 `auto`가 한다.** 시간 예약(화~토 06:05부터 여러 번)과 이 작업이 시작하자마자 보내는 깨우기(`wait_collect.py kick`) 중 먼저 온 쪽이 한 번 하고, 나머지는 몇 초 만에 건너뛴다. Claude 예약이 사용 한도에 걸려도 시간 예약이 숫자를 갱신한다.
**목표: 06:30 숫자판(코드), 06:40 해석 덧붙임 — 단, 최신 수치가 먼저.** (선생님 지시 2026-11-28 "무조건 발행되게"·"6시 30분으로 정하자" → **2026-12-09 석스님 "수치 받는 방식을 레이어로 만들어두고 이거 이 시간까지 안들어오면 다음..이런식으로 해서 무조건 최신 데이터를 채우고 일간지든 주간지든 내보내..시간에 쫓겨서 과거 데이터 내보내지 말고..그걸 봐야 할 이유가 없어"**.) 숫자판·해석은 **`python3 scripts/fresh_gate.py`가 `ok`일 때** 내보낸다. `hold`면 정시라도 내보내지 않고 수치 레이어(아래 0-1)를 다음 단계로 넘기며 채운 뒤 바로 올린다. 마지막 시각 07:00(`final`)에도 못 채우면 그때만 내보내되 그 지표는 '확인 중'으로만 쓴다. 아래 시각표가 이 파일의 다른 모든 시각보다 우선한다.

> **0-1. 수치 레이어 (2026-12-09 — 규칙 원본 허브 `core/data/FRESH.md`, 레이어 표는 `scripts/fresh_gate.py` LAYERS)** — 오늘 있어야 할 웹 지표(`usday.py`의 `due`: 공포탐욕·풋콜·AAII·신용잔고)는 이 순서로 채운다. 앞 레이어가 그 시각까지 못 채우면 다음 레이어로 넘어가고, 앞 레이어도 계속 열어 둔다.
> | 시각(KST) | 레이어 | 누가 · 무엇 |
> |---|---|---|
> | 06:13~06:26 | ① 서버 자동 | 제미나이 06:13 정기 보고(시트 「수치 조사_gemini」) → 서버 `gemini-sheet-sync`(06:13 회차는 오늘 줄이 생길 때까지 1분마다) → `seoks-fresh-merge`가 `data/manual.json`에 새 날짜만 → keys-work-signal 재계산. Cboe 풋콜은 원출처가 먼저 |
> | 06:16~ | ② 아침 세션 — 시트 직접 | `fresh_gate.py`가 `hold`면 **이 예약이 구글 시트 연결(`mcp__Google_Sheets__get_values`, 시트 id `1A87drnPjcDJtBT1ryaOjOO0WYATT8yKmNwr9hdQGNbA`, 범위 `일별 기록!A1:O`)로 오늘 수집일자 줄을 직접 읽어** `scripts/put_value.py`로 넣는다(서버가 늦거나 막혔을 때). 시트 기준일이 `due`보다 새거나 같을 때만 |
> | 06:20~ | ③ 아침 세션 — 기사·원출처 검색 | 3단계 1)의 출처 목록(공포탐욕은 CNN 값을 숫자로 인용한 기사, 풋콜은 Cboe·YCharts …) → `put_value.py` |
> | 06:30~ | ④ 선생님께 바로 알림 | PushNotification "<지표>(<기준일>) 아직 — 값을 주시면 바로 반영" + ②③을 5분마다 다시 |
> | 07:00 | 마지막(`final`) | 그래도 없으면(원천이 아직 발표 전 등) 내보내되 그 지표는 해석에 '확인 중'으로만 — **지난 값을 오늘 값처럼 쓰지 않는다**. 들어오는 대로 수정판 |
> - 값이 들어오면 `put_value.py`(또는 서버 자동)가 manual.json을 바꾸고 keys-work-signal이 점수를 다시 계산한다 → `git pull` 뒤 `fresh_gate.py`가 `ok`면 다음 단계로.
> - 자료 묶음(5단계)·Fable(6단계)은 **관문 `ok` 뒤에** 시작한다. 06:15에 `hold`면 ②를 먼저 하고(1~2분), 그래도 `hold`면 Fable에 "<지표>는 확인 중 — 오늘 값이 오면 그 문장만 고침"이라 알리고 시작한다(값이 오면 같은 Fable에 그 문장만 고치게 함).

> **신호 미룸 편지(O-hq-18, 2026-11-29)**: 06:40 해석까지 푸시한 뒤(발행 전에는 읽지도 않음) 허브 `core/signal/seoks/inbox/*.md` 중 `미룸:` 줄이 있는 편지를 이 절차 안에서 처리하고, 편지에 `처리: <날짜 시각> 현황판 아침 예약` 한 줄을 더해 `inbox/done/`으로 `git mv`, 회신은 `core/signal/hq/inbox/`(급함: 다음 정기)에 한 장. 규칙은 허브 `core/signal/README.md` 6절(겹침 규칙). 미룸 편지가 없으면 아무것도 하지 않는다.
> **지휘 본부에 묻거나 요청할 때(O-hq-신호알림, 2026-11-29 선생님 "급한건 즉시라고 표기하라고")**: 허브 `core/signal/hq/inbox/`에 편지 한 장(틀은 허브 `core/signal/README.md` 2절). 급한 일은 반드시 `급함: 즉시`(서버가 신호 수신기를 바로 깨워 몇 분 안에 처리, 선생님 휴대폰에 한 줄 알림), 나머지는 `급함: 다음 정기`(실행기 정기 12:17·21:17이 줍는다). 회신·보고는 `다음 정기`. 키·개인 정보·보유 종목은 쓰지 않는다(비공개 내용은 seoks-ledger `mail/<앱>/`에 두고 경로만).

> **06:30·06:40 시각표 (2026-11-28 리모델링판)** — 정한 시각까지 안 된 일은 기다리지 않고 다음으로 간다.
> | 시각(KST) | 할 일 |
> |---|---|
> | 05:56 | 1단계 준비(clone·usday) → **곧바로 `python3 scripts/wait_collect.py kick`**(수집 깨우기, 마감 5분 뒤 06:05에 자동 시작) |
> | 05:58~06:15 | 3단계 웹 지표 = 0-1 수치 레이어(①은 서버가 06:13부터 자동 — 제미나이 06:13 보고). 06:15·06:16에 `fresh_gate.py` → `hold`면 ② 시트 직접 읽기 |
> | 06:05~06:14 | 4단계 웹 사실 조사·실적 저장소 (마감 뒤 기사) — 3단계와 번갈아 |
> | **06:10** | `python3 scripts/wait_collect.py 240` — 현황판이 없으면 `kick` 한 번 더 하고 계속 진행(숫자는 수집이 끝나는 대로 올라감) |
> | **06:15** | `fresh_gate.py` → `ok`면 5단계 자료 묶음 → 6단계 Fable 시작(**06:34 마감**). `hold`면 0-1 ②를 먼저(위 0-1 마지막 줄) |
> | 06:20 | (서버, 할 일 없음) keys-work-auto 06:20 회차가 **숫자판을 한 번 다시 만든다** — VIX 최종값(16:15 ET, 겨울 06:15 KST)·10년물 야후 ^TNX 그날 종가(asof = 실제 관측일). 06:05 숫자판이 VIX 최종값 전이라서다(12/1 VIX 21.82 → 최종 21.96, 10년물 FRED 이틀 전 4.85 — 허브 주문 O-hq-12월2일준비 ③). 06:23 무렵 커밋 |
> | 06:25 | (12/9 없앰 — 예전 '공포·탐욕 굳힘(전날 값으로 정시 발간)'은 석스님 지시로 폐지. 공포탐욕도 0-1 수치 레이어로 그날 값을 채운다) |
> | **06:28:30** | **8-a 숫자판 푸시 — `fresh_gate.py`가 `ok`일 때**(`hold`면 0-1 레이어를 계속하고 `ok`가 되는 즉시, 늦어도 07:00 `final`) — `git pull --rebase --autostash`(06:20 다시 만든 숫자판 받기) → `export_db.py` → 해설 없이 data 저장·푸시 → 9단계 알림(풍향계 점수·구간·wind.verdict는 코드 값) |
> | **06:35** | 7단계 검사. 반송은 06:36까지 보낼 수 있을 때 한 번(2분 안), 아니면 그대로 |
> | **06:38:30** | **8-b 해석 푸시**(8-a 뒤 — 8-a가 늦으면 같이 늦어짐) — `python3 scripts/late_fix.py <날짜>`(해석 속 **숫자판 숫자 전부**(지수·시장체력·신고가 수·섹터·산업·종목 등락)를 06:20 숫자판 값으로 — 문장은 그대로, 12/2 허브 신호 편지로 넓힘) → 코멘트 저장·푸시(06:40 공개) |
> | 06:40 | 사이트 반영 확인(GitHub Pages 1분 안팎) → 9-1·10·11단계 |
> - (12/9 바뀜) 공포·탐욕(fg)도 다른 웹 지표와 같이 0-1 수치 레이어를 따른다 — 제미나이가 06:13에 그날(미국 마감) 값을 보고한다.
- 웹 지표가 06:30까지 안 차면 **그 자리에서 곧바로 선생님께 PushNotification**(0-1 ④, 선생님 지시 2026-11-28 06:48 "만에 하나 못 찾은 지표가 있으면 바로 나한테 알리고.. 값주면 바로 반영하면 되니까")을 보내고, 판은 **관문이 `ok`가 될 때까지 내보내지 않는다**(12/9 석스님 — 지난 값으로 정시 발간 안 함, 마지막 07:00). 선생님이 값을 주시면 `scripts/put_value.py`로 바로 반영(3단계 4).
> - 숫자판(8-a)은 해석을 기다리지 않는다(다만 수치 관문은 기다린다). Fable이 06:34까지 안 끝나면 06:37까지만 더 기다리고, 그래도 없으면 해석 칸은 '해석 준비 중'으로 두고, 끝나는 대로 덧붙여 올린 뒤 판 머리에 「수정판 HH:MM — 해석 덧붙임」을 단다(아래 '수정판').
> - **수정판(선생님 결정 2026-11-28)**: 마감 뒤 늦게 온 정보(늦은 웹 지표·Gemini 대조 불일치·속보)로 고치면 그날 반영하고, 그날 코멘트 JSON 맨 위에 `"revised": [{"at": "HH:MM", "what": "무엇을 고쳤나"}]`를 더해 판 머리에 「수정판 HH:MM — 무엇을 고쳤나」 한 줄을 붙인다(원판 숫자·문장은 git 기록에 남김). 같은 원천 때문에 수정판이 한 주 2번 넘으면 허브 core/STATUS.md 현황판 줄에 적고 수집 시각·예비 원천을 고친다.
> - 미국 서머타임 기간(마감이 한국 05:00)에도 시각표는 그대로 둔다 — 그만큼 더 여유가 생길 뿐이다.
API 키(FINVIZ_AUTH, FRED_KEY, ONESIGNAL_KEY)는 **GitHub 비밀값**에만 있다. 예약 작업 세션은 키를 갖지 않는다. 키가 필요한 일(수집·알림)은 `.github/triggers/<일>` 파일을 푸시해 **GitHub 작업(keys-work)**에 맡긴다. 키를 파일·커밋·메시지에 절대 쓰지 않는다.

**GitHub 작업 맡기는 법** (세 곳에서 쓴다):
```
cd /home/claude/seoks && git pull -q --rebase
echo "<인자> $(date -u +%FT%TZ)" > .github/triggers/<일>      # 일 = notify | check (collect는 2단계의 마지막 수단일 때만)
T=$(date -u +%FT%TZ); git add -A && git commit -qm "<일>" && git -c push.negotiate=true push -q
python3 scripts/wait_job.py "$T" 420     # 끝날 때까지 한 번의 명령으로 기다림(15초마다 조용히 확인, 끝나면 한 줄만 출력)
git pull -q --rebase                     # 결과를 받는다
```
- **기다리기는 `wait_job.py` 한 번으로 한다(효율화 2026-11-26).** 30초마다 직접 확인하지 않는다 — 확인할 때마다 대화 전체를 다시 읽어 토큰이 든다. `wait_job.py`는 맡긴 시각 뒤에 시작된 keys-work 작업만 보므로 사이트 배포 작업과 헷갈리지 않는다. `{"끝남": false}`면 한 번 더 같은 명령으로 기다린다.

## 0. 역할 분담 — 해석·편집은 Fable, 실질적인 일은 Opus 5.5

| 단계 | 담당 | 내용 |
|---|---|---|
| 1~5 | **Opus 5.5** (메인 세션) | 준비 · 수집 · 웹 지표 보충 · 웹 사실 조사 · 자료 묶음 |
| 6 | **Fable** (하위 에이전트, `model: "fable"`) | 해석(코멘트 작성) · 편집(다듬기·자체 검사) · 회사 한 줄 설명 — 지침 `FABLE.md` |
| 7~10 | **Opus 5.5** (메인 세션) | 검사 · 저장 · 다른 사람 알림 · 지침서 동기화 · 마지막 메시지 |

- **가중치**(트렌드캐치·유동성 지표 비중, 풍향계 심리·유동성 비중)는 `data/weights.json`이 정하고, 매주 토요일 별도 예약 작업(주간·월간·분기 점검)에서 **가장 최신 Claude 모델(지금 Fable 5.2)만** 결정하고 Opus가 적용한다(`WEIGHTS.md`). 매일 작업에서는 가중치를 건드리지 않는다. 풍향계 식은 brief의 `rules.풍향계_식`을 따른다.
- **작업 지침서**: 지침 파일(`GUIDE.md`·`DAILY.md`·`FABLE.md`·`WEIGHTS.md`)이나 가중치가 바뀌면 구글 드라이브 'AI › 증시현황판' 폴더의 지침서를 새 판으로 바꾼다(`GUIDE.md` 7절). 지침을 고친 세션은 그 자리에서, 매일 작업은 9-1단계에서 확인한다.
- 메인 세션이 Opus 5.5(`claude-opus-5-5`)가 아니면: 2~5단계를 `Agent(model: "opus")` 하나에, 7~9단계를 또 다른 `Agent(model: "opus")` 하나에 맡기고 메인 세션은 순서만 진행한다.
- Opus는 코멘트 **문장 내용**을 쓰거나 고치지 않는다 (7단계의 예외만). 사실(숫자·뉴스·실적)은 Opus가 모으고, 그 사실로 무엇을 말할지는 Fable이 정한다.

## 1. 준비 (1분) — Opus
1. 저장소 연결: `hangseokemail-spec/seoks` (push 권한). `git clone --depth 1 https://github.com/hangseokemail-spec/seoks /home/claude/seoks`
2. `pip install pandas numpy --break-system-packages -q` (없을 때만). 휴장일은 `core/calendar.json`(Seoks 통합 휴장일 표)을 usday.py가 읽는다 — holidays 패키지는 쓰지 않는다(통합 계획 W-H-3).
3. `python3 scripts/usday.py` → 이번 작업의 미국 날짜(`us_date`)·휴장 여부(`trading`)·웹 지표 중 오늘 있어야 할 기준일(`due`)·빠진 지표(`missing`).
   - `trading: false`면 아무것도 커밋하지 않고 "오늘은 미국 휴장" 한 줄로 끝낸다(선생님 지시: 미국장이 쉬면 발간하지 않음).

> **진행 순서 (2026-11-28): 1 → 2a(kick) → 3(웹 지표) → 4(사실 조사) → 2b(결과 확인) → 5 → 6 → 7 → 8 → 9 → 9-1 → 10** — 위 06:30 시각표대로.
> 숫자는 06:05 무렵 수집(auto)이 먼저 올린다. 이때 웹 지표(공포탐욕·풋콜·AAII·신용융자)는 `manual.json`에 있던 가장 최근 값으로 계산되고 화면에 'M/D 기준'으로 표시된다. 3단계에서 오늘 값을 채워 `data/manual.json`만 푸시하면 keys-work가 **저절로 점수만 다시 계산**한다(`recalc` = `collect.py --no-board`). 이 작업은 수집 신호를 보내지 않는다.
> 원칙은 **정해진 시각(06:30 전)에 발간**이다. 값을 끝내 못 찾아 발간을 멈추는 일은 마지막 수단이다(3단계 4) — 이제 멈추는 것은 해설·알림이고, 숫자는 이미 올라가 있다).

## 2. 수집 깨우기(2a)와 결과 확인(2b) — Opus
- **왜 깨우나(2026-11-28)**: GitHub 시간 예약은 몇 시간 늦거나 아예 안 돌 때가 있다(11/27 06:02 예약이 12:29에 돎, 11/28은 06:29까지 시작 안 함 → 발간이 늦어짐). 그래서 시간 예약만 기다리지 않는다.
- **2a (1단계 바로 뒤)**: `python3 scripts/wait_collect.py kick` — 그날 현황판이 없으면 `.github/triggers/auto`를 푸시한다. keys-work `auto`는 미국 휴장이면 건너뛰고, 이미 받았으면 건너뛰고, 마감 5분 뒤(06:05)까지 스스로 기다렸다 수집한다(지수·finviz 날짜가 아직이면 4분 쉬고 최대 3번). 결과 `data/runs/auto_last.json`·`data/runs/collect_last.json`.
- **2b (06:10)**: `python3 scripts/wait_collect.py 240`(30초마다 조용히 `git pull`, 끝나면 한 줄). `"현황판": true`면 정상. `"휴장": true`면 "오늘은 미국 휴장" 한 줄로 끝낸다. 아직이면 `kick`을 한 번 더 하고 5단계로 간다 — 자료 묶음은 06:10 직전에 `git pull` 한 번 더 하고 만든다. 06:12까지도 현황판이 없으면 `echo "--force-board $(date -u +%FT%TZ)" > .github/triggers/collect`를 한 번 맡기고 마지막 메시지에 "수집 늦음 → 직접 맡김" 한 줄.
- **차트 데이터베이스(`data/db/`)는 collect.py가 끝에서 새 날짜 값만 자동으로 붙인다**(`scripts/chartdb.py update`, `log_tail`의 `차트DB_새값`). 따로 할 일이 없고, 지난 값을 다시 받거나 검색하지 않는다. 같은 날 다시 수집하면(웹 지표를 늦게 채운 경우) 그날 값만 고쳐진다. DB가 망가졌을 때만 `python3 scripts/chartdb.py build`로 다시 쌓고 `check`로 확인한다.
- **숫자판 수집도 레이어로(12/9)**: 06:18까지도 현황판이 없으면(서버 실행기가 밀림) 깃허브 예비 작업을 직접 돌린다 — `gh api -X POST repos/hangseokemail-spec/seoks/actions/workflows/keys-work.yml/dispatches -f ref=main -f 'inputs[job]=auto'` → `python3 scripts/wait_job.py <맡긴 UTC 시각> 420`. 동시에 허브 `core/signal/hq/inbox/`에 `급함: 즉시` 편지(서버 확인). 12/9에 서버 keys-work가 06:26까지 안 돌아 이렇게 받음.
- 06:13에도 `log_tail`이 `finviz 날짜와 지수 날짜가 달라 현황판 생략`이면 `echo "--force-board $(date -u +%FT%TZ)"`로 한 번만 다시 맡긴다.
- `result.date`가 `us_date`보다 이르면(휴장 목록에 없는 임시 휴장 등) 더 커밋하지 말고 "오늘은 미국 휴장" 한 줄로 끝낸다.

## 3. 웹 지표 보충 (3분) — Opus → `data/manual.json`
원칙: **매일 나오지 않는 값은 나온 날 반영하고, 그 전까지는 가장 최근 발표값을 그대로 쓴다** (화면에 기준일이 자동 표시됨).
**오늘 채울 값** = 1단계 `usday.py`의 `missing`(지표별 `due` 기준일보다 오래된 것). `missing`이 비어 있으면 3단계는 건너뛴다(장중 값을 마감 값으로 바꾸는 일만 할 수 있으면 한다). **이미 `manual.json`·차트 DB에 있는 지난 값은 다시 검색하지 않는다**(선생님 지시 2026-11-23: "매번 검색하지 말고").
> **12/9부터 0-1 수치 레이어가 이 3단계를 대신한다** — 아래 1)~4)는 레이어 ②③④에서 쓰는 출처 목록이다.
> **서버가 자동(2026-12-08 O-hq-수치자동, 석스님 "제미나이가 매일 재깍재깍 올려주고 잇어. 이거 받아")**: 허브 서버 작업 `gemini-sheet-sync`(매일 06:12·06:40·10:20·18:20·22:20)가 '수치 조사_gemini' 시트(fg·pc·margin·aaii)와 Cboe 일별 풋콜(원출처, 시트보다 먼저)을 풀 `core/series/us_sentiment.json`·`us_cboe.json`에 넣고, 수집(`scripts/flowpool.merge_manual`)이 **manual.json보다 새 날짜만** 자동으로 더한다(손 입력은 덮지 않음 — 같은 날 값이 다르면 `data/runs/pool_last.json` `_warn`에 한 줄). **그래서 시트를 손으로 읽어 옮기지 않는다.** 아래 1)~4)는 화면(`missing`)에 그날 값이 여전히 비어 있을 때만 손으로 한다.

순서 (선생님 지시 2026-11-21): **1) 자체 조사**로 찾고 → 공포탐욕·풋콜·신용융자 중 못 찾은 것은 **2) 구글 드라이브 '수치 조사_gemini'** 시트 → 그래도 없는 값은 **3) 조사 범위를 넓혀 다시** 찾고 → 정말 못 찾을 때만 **4) 선생님께 알리고 발간을 멈춘다.**

**1) 자체 조사 — 값이 빠지지 않게 지표마다 출처를 여러 곳 둔다.** 아래 순서대로 시도하고, 한 곳이 안 열리면 같은 주소를 다시 열지 말고 바로 다음 출처로 넘어간다. 검색은 한 번에 병렬로.
- **주소는 먼저 웹검색으로 찾고, 검색 결과에 나온 주소를 그대로 연다.** 예약 작업에서 직접 만든 주소(예: Cboe `?dt=<날짜>`)는 승인 대기로 막힌다(11/20에 Cboe·YCharts가 이렇게 막힘).
- 사이트가 자동 읽기를 거부하면(CNN 등) 다른 도구·브라우저·다른 AI로 우회하지 않는다. curl로 봇 차단을 우회하지 않는다. 남의 화면을 그대로 옮겨 보여 주는 복사 사이트(미러)도 쓰지 않는다. 그 값을 보도한 기사, 공식 통계, 데이터 제공사를 쓴다.
- 웹페이지를 여는 하위 에이전트(web-fetch)가 사용 한도 오류를 내면 `model: "opus"`로 다시 띄운다.
- **fg** (CNN 공포탐욕, 매일): CNN 페이지는 직접 열지 않는다. CNN 값을 숫자로 인용한 기사를 찾는다. 검색어 예: `"Fear & Greed" index <Month D> <YYYY>`, `"CNN Fear & Greed" falls OR rises`.
  1. Benzinga 장 요약 ("At a current reading of N ... on <요일>")
  2. TokenPost 투자 뉴스 ("CNN Fear & Greed Index Falls to N" — 11/20 확인)
  3. 그 밖에 CNN 값을 숫자로 인용한 경제 기사 (CNBC·Yahoo Finance·MarketWatch·Fox Business·Investopedia·Finwire 등)
  기사 날짜·요일로 기준 날짜를 정해 `{"date": "<미국 날짜>", "value": N, "src": "<매체> (CNN Fear & Greed 인용[, 장중])"}` 추가. 장중 값이면 src에 '장중'을 적고, 같은 날짜의 마감 값을 찾으면 그것으로 바꾼다. 같은 날짜가 이미 있으면 건너뛴다.
- **pc** (Cboe 전체 풋콜비율, 매일, 하루 늦게 공개):
  1. YCharts `CBOE Total Put/Call Ratio` (ycharts.com/indicators/total_putcall_ratio) — 날짜별 표가 있어 빠진 날도 채울 수 있다 (11/20 확인)
  2. Cboe 일간 통계 페이지 (검색 결과 주소)
  3. thetrading.tools put-call-ratio (Cboe 원자료, 하루~며칠 늦음)
  어제 값이 아직 없으면 나와 있는 가장 최근 날짜까지 채운다. `{"date": "<미국 날짜>", "value": x.xx, "src": "<출처> (Cboe 원자료)"}`
- **aaii** (목요일 발표): 강세%, 약세%, spread=강세−약세. date는 발표일(목). 구글 시트에 없는 값이라 출처를 넓게 둔다.
  1. AAII 공식 Sentiment Survey 페이지
  2. YCharts `US Investor Sentiment, % Bullish` · `% Bearish` (날짜별 표)
  3. 결과를 인용한 기사 (검색어 `AAII sentiment survey <Month D>`, `AAII bullish bearish <Month D>` — Investing.com·MarketWatch·Seeking Alpha·Yahoo Finance·Nasdaq.com 등)
  4. 한국어 기사 (검색어 `AAII 투자심리 <M월 D일>` — 연합인포맥스·뉴스핌·한경 등)
- **margin** (신용융자, 월 1회, 다음 달 셋째 주 공개):
  1. FINRA 공식 Margin Statistics (finra.org/investors/margin-statistics) — 백만 달러 정확값. 1년 전 같은 달 값도 표에 있어 전년비를 직접 계산한다 (11/20 확인)
  2. YCharts `finra_margin_debt` (전년비 표기값 있음)
  3. thetrading.tools margin-debt (FINRA 원자료, 조 단위 반올림)
  최신 월이 manual.json의 마지막 월보다 새로우면 `{"month": "YYYY-MM", "value": 백만달러, "yoy": 전년비%, "src": "<출처>"}` 추가.

**2) 자체 조사로 못 찾은 지표는 구글 드라이브 '수치 조사_gemini'에서 확인한다.** (시트에 AAII(Bull·Bear·기준일) 칸이 생기면 AAII도 여기서 읽는다 — 머리글 이름으로 찾는다.) 'AI › 증시현황판' 폴더(id `1Naz2cTUd4SCknOTXroSLgvujROrxPRpU`)의 구글 시트 '수치 조사_gemini'(id `1A87drnPjcDJtBT1ryaOjOO0WYATT8yKmNwr9hdQGNbA`), '일별 기록' 탭. 매일 오전 6시경 한 줄씩 기록된다. 구글 드라이브 `read_file_content`로 읽는다.
- 열: 수집일자(KST) · Fear & Greed 지수·등급·기준일(ET) · Total Put/Call · Equity Put/Call · Put/Call 기준일(ET) · Margin Debt 당월 잔액($M) · 전년동월 잔액($M) · YoY · 기준월 · 비고.
- 수집일자가 오늘(KST)인 줄에서 필요한 칸만 쓴다: fg = 지수(date = F&G 기준일), pc = Total Put/Call(date = Put/Call 기준일), margin = 당월 잔액·YoY(month = 기준월). src는 `"수치 조사_gemini (구글 드라이브)"`. 기준일이 manual.json의 마지막 값보다 새로울 때만 넣는다.
- 오늘 줄이 아직 없으면(06:00경 기록) 3)을 하면서 **2분마다 다시 확인한다(06:15까지 — 06:30 시각표)**. 그 사이 생기면 그 값을 쓴다. 06:15가 지나면 기다리지 않는다.

**3) 조사 범위를 넓혀 다시 찾는다.** 2)까지 와도 빠진 값(특히 시트에 없는 AAII)은
- 위 목록에서 아직 안 연 출처를 모두 연다. 검색어를 바꿔(영어·한국어, `Nov 20`·`November 20, 2026`·`11/20` 같은 날짜 표기, 지표의 다른 이름) 최소 2번 더 찾는다.
- 그날 값을 숫자로 인용한 기사·데이터 제공사·공식 통계면 쓸 수 있다(src에 매체 이름, 장중이면 '장중'). 기준일이 `due`와 맞아야 한다.
- 2)의 시트를 마지막으로 한 번 더 본다.

**4) 06:30까지 못 찾으면 — 그 자리에서 바로 알리고, 관문이 `ok`가 될 때까지 판을 내보내지 않는다(12/9 석스님 "시간에 쫓겨서 과거 데이터 내보내지 말고" — 예전 '06:15 알림 뒤 지난 값으로 정시 발간'을 바꿈, 마지막 07:00 `final`).** 아래 '정시 발간'·'M/D 값으로' 문구는 07:00 `final`일 때만 해당한다.
- **06:15 즉시** `PushNotification`(200자 안, 기다리지 않음):
  `Seoks <M/D> — <지표>(<기준일>) 못 찾음. <M/D> 값으로 06:30 정시 발간합니다. 값을 이 대화에 답장하거나 '수치 조사_gemini' 시트에 적어 주시면 바로 반영합니다`
- 그대로 4단계로 간다. 해설은 그 지표를 가장 최근 값으로 다루게 Fable에 "<지표>는 <M/D> 값(오늘 값 확인 중)"이라고 알린다. 06:28:30 숫자판 정시 푸시, 알림 끝에 "<지표> 값 확인 중". 값이 나중에 오면 반영하고 '수정판'을 단다.
- 발간 뒤 08:00까지 2)의 시트와 3)의 출처를 15분마다 다시 본다(선생님 답장이 오면 그것이 먼저).
- **값이 오면 바로 반영(1분)**: `python3 scripts/put_value.py <fg|pc|aaii|margin> <기준일·월> <값…> [--src "출처"]` → 출력된 `wait_job.py` 명령으로 recalc(점수 다시 계산)를 기다림 → `git pull` → 해설에 그 지표를 말한 문장이 있으면 같은 Fable(없으면 새로)에 그 부분만 고치게 하고 `check_comments.py` → 8단계처럼 저장·푸시. 다른 사람 알림은 다시 보내지 않는다. 다른 대화(이 프로젝트의 어느 채팅이든)에서 선생님이 값을 주셔도 같은 방법으로 반영한다.
- finviz는 요청이 많으면 일시 차단되므로 collect.py 외에 finviz를 따로 호출하지 않는다.

**5) 채운 값으로 점수 다시 계산 — `data/manual.json`만 푸시한다(수집 신호 없음).** 3단계에서 manual.json을 바꿨을 때만:
```
cd /home/claude/seoks && git pull -q --rebase
T=$(date -u +%FT%TZ); git add data/manual.json && git commit -qm "웹 지표 <날짜>" && git -c push.negotiate=true push -q
python3 scripts/wait_job.py "$T" 420     # keys-work가 manual.json 변경을 보고 recalc(collect.py --no-board)를 돈다
git pull -q --rebase
```
`data/runs/collect_last.json`의 `args`가 `["--no-board"]`이고 `result.date`가 오늘 미국 날짜면 정상. manual.json을 바꾸지 않았으면(빠진 값 없음) 이 단계는 건너뛴다.

## 4. 웹 사실 조사 (2~3분) — Opus → `data/raw/research_<날짜>.json`
**전체 지침 '조사 중복 금지'(12/5 선생님)**: 이미 받은 자료(collect 결과·brief.py·사건풀·소화 카드)에 출처와 함께 있는 사실은 다시 찾지 않는다. 해석은 하지 않고 **확인된 사실만** 짧게 적는다 (한국어, 숫자 포함, 출처·주소 필수). 검색은 한 번에 병렬로.
먼저 `python3 scripts/brief.py` 를 한 번 실행해 오늘 대표 신고가·강세주·약세주와 `대표_신고가_이전코멘트`를 확인한다.
**기사도 출처를 여러 곳 둔다.** 한 매체가 안 열리면 같은 내용을 다룬 다른 매체로 바로 넘어간다 (11/20에 CNBC·Investing.com·GuruFocus가 막힘).
- 시장 전체: Reuters (GV Wire·Fidelity 뉴스 등에 실린 글 포함) → AP (Inquirer 등에 실린 글 포함) → Yahoo Finance → Motley Fool·MarketWatch·Investopedia
- 종목 원인: Yahoo Finance → Seeking Alpha 뉴스 → Motley Fool "Why ... stock" → Reuters·AP 기사 안의 종목 언급 → 회사 보도자료
- 실적: 회사 보도자료(Business Wire·PR Newswire 재게재 포함) → SEC 8-K → 실적 기사
- 장중 기사 숫자는 종가로 쓰지 않는다. 지수·종목 종가는 현황판(collect 결과)을 기준으로 한다.
- **news**: 그날(미국 날짜) 시장 전체 흐름 기사 3~6건. 지수 등락의 보도된 이유, 큰 경제지표·연준 발언, 업종 이슈 등 (카드뉴스가 최대 8장이라 재료가 넉넉하면 좋다).
- **movers**: S&P500 강세주·약세주 상위 3개씩과 시총 상위 중 ±3% 이상 움직인 종목 — 그날 날짜 기사로 원인이 확인된 것만. 못 찾으면 넣지 않는다.
- **원인 카드 — 종목·섹터가 움직인 이유는 여기 한 곳에서만 찾는다(허브 주문 O-hq-원인카드, 2026-12-08 화요일 판부터, 선생님 12/5 "이유는 하나니까 한곳에서 한번만 찾고 나눠가지는 걸로")**: 석스 브리프(Chart 탭 '왜 움직였나'·분석)·Paper는 이 카드를 읽기만 하고 다시 찾지 않는다(12/9 석스님 — 옛 이름 Picker·Bridge는 쓰지 않는다).
  1. 허브(없으면 `git clone --depth 1 https://github.com/hangseokemail-spec/hangseokemail-spec.github.io /home/claude/hub`)에서 `python3 core/tools/why_targets.py <us_date> --print` → 대상 목록 `core/data/why/targets/<us_date>.json`(① movers 규칙 ② S&P 500 신고가·신저가 각 최대 15 ③ 규칙 모델(bridge-model) 종목 ±3% ④ 섹터 ETF). 목록 밖 종목은 찾지 않는다.
  2. 대상마다 **한 번씩** 병렬로 위 '종목 원인' 출처 순서대로 찾는다(movers 조사와 같은 검색 — 따로 두 번 하지 않음). 실적 저장소·소화 카드에 출처와 함께 있으면 그대로 쓴다.
  3. 허브 `core/data/why/<us_date>.json`에 카드 한 장(모양은 허브 `core/data/why/README.md`): `items`(t·chg·why 한 문장·src·kind·sure)와 `sectors`. `chg`는 현황판 숫자 그대로, **그날 기사로 원인을 확인한 종목만 카드에 넣는다 — 확인 못 한 종목은 카드에서 뺀다(정보 없는 문장 금지(2026-12-10 석스님 "원인도 모르는 상승을 모릅니다라는 글을 읽어야 할 이유가 없어..정보를 주지 못하는 내용은 첨가할 이유가 없어")). `sure:"추정"`·"뚜렷한 개별 뉴스 없음" 줄은 더 쓰지 않는다.** 허브 신원으로 커밋·`git pull --rebase`·푸시(06:20까지 — 늦어도 06:28:30 숫자판 푸시를 막지 않는다).
  4. `research.movers`는 카드에서 `sure:"확인"`인 movers 대상만 옮겨 적는다(fact = 카드 why, src·url = 카드 src). Fable의 features.why 재료도 이 카드다.
  5. 시간이 모자라면 ④ 섹터를 빼고 카드 `note`에 "섹터는 브리프 Chart 탭 몫"이라 적는다(브리프 Chart 탭이 sectors 없을 때만 직접 찾음). 허브를 못 쓰면 카드는 건너뛰고 movers만 예전대로, 마지막 메시지에 "원인 카드 못 씀" 한 줄.
- **earnings** (선생님 지시 2026-11-26: "최근 실적은 확인된 자료가 없다고 하지 말고 간단하게 검색해서 적어줘"): `python3 scripts/earnings.py need <날짜>`의 `찾을_종목`만 검색한다(실적 저장소 `data/notes/earnings.json`에 발표일 100일 안의 실적이 있는 종목은 다시 찾지 않음). 종목마다 "<티커> quarterly results revenue EPS" 한두 번 검색으로 최근 분기 매출·EPS(전년 대비)·전망을 회사 발표·실적 기사에서 확인해 `facts` 2~3개로 적는다. 다 적은 뒤 `python3 scripts/earnings.py save <날짜>`로 저장소에 합치고, 저장소 파일도 커밋한다. 정말 못 찾은 종목만 notes에 남긴다.
  - **(시험 운영, 2026-11-26부터) 실적 검색은 하위 에이전트에게**: `찾을_종목`이 3개 이상이면 Opus 하위 에이전트(`model: "opus"`) 하나에게 맡긴다. 프롬프트에는 종목 목록, 위 earnings 형식, 실적 출처 순서만 주고(키·비밀값은 절대 넣지 않음), 결과를 `data/raw/earnings_found_<날짜>.json`에 JSON으로 쓰게 한다. 검색 결과 원문이 메인 대화에 쌓이지 않아 토큰이 준다. 메인 Opus는 그 파일의 숫자·출처·주소를 훑어 research의 earnings에 합친 뒤 `earnings.py save`를 돌린다. 결과가 비었거나 출처가 없으면 그 종목만 메인이 직접 검색한다. 마지막 메시지에 "실적 하위 에이전트: N종목, 직접 보충 M종목" 한 줄을 남긴다. 2주쯤 돌려 보고 품질이 그대로면 뉴스 조사로 넓힐지 선생님께 여쭌다.
- **notes**: 못 구한 값, 이전 값을 유지한 지표 등.
```json
{
 "date": "<YYYY-MM-DD>",
 "news": [{"fact": "…", "src": "Reuters", "url": "https://…", "pub": "<기사 날짜>"}],
 "movers": {"<티커>": {"fact": "…", "src": "…", "url": "…"}},
 "earnings": {"<티커>": {"period": "2026년 3분기(9월 마감)", "date": "<실적 발표일 YYYY-MM-DD>", "facts": ["3Q 매출 $134억 (+7%), 물량 +5%", "연간 가이던스 상향"], "src": "회사 3Q 실적 발표 (10/21)", "url": "…"}},
 "notes": ["공포탐욕 오늘 값 보도 없음 → 11/5 값 유지"]
}
```

## 5. 자료 묶음 (10초) — Opus
```
python3 scripts/brief.py        # → data/raw/brief_<날짜>.json (research 포함, 커밋 안 됨)
```

## 6. 해석·편집 (06:15 시작 · 06:34 마감) — Fable
하위 에이전트를 **하나** 띄운다 (끝날 때까지 기다림):
```
Agent(subagent_type: "general-purpose", model: "fable", description: "Seoks 해석·편집", run_in_background: false,
      prompt: "당신은 Seoks 증시현황판의 해석·편집 담당입니다. /home/claude/seoks/FABLE.md 를 읽고 그대로 따르세요.
               날짜: <YYYY-MM-DD>. 자료 묶음: /home/claude/seoks/data/raw/brief_<YYYY-MM-DD>.json.
               할 일: data/comments/<YYYY-MM-DD>.json 작성·편집(행동 가이드·시나리오 포함 — 총평·종합의견·결론·판단 보조는 비워도 됨, 카드 4~8장, 맨 위 summary = 가판대 카드 한 문장 — FABLE.md '가판대 카드 요약'), data/notes/companies.json 회사 설명 추가, check_comments.py 자체 검사.
               문단 모양·문장 가독성(FABLE.md 5-1절)을 지키고, 자체 검사의 readability(가독성) 목록을 모두 고치세요.
               독자는 초보입니다. 핵심·심리·유동성 코멘트는 FABLE.md 맨 위 ★절대로 '오늘 무엇을 봐야 하나(숫자·문턱) → 그게 무슨 뜻인가 → 해석'으로 쓰고, 매매 권유 문장과 과거 성적 이야기는 쓰지 마세요(판단은 석스 브리프 몫). 새 글은 '트렌드캐치' 대신 '심리'.
               웹검색은 하지 말고 자료 묶음의 사실·숫자만 쓰세요. 끝나면 FABLE.md 6절 형식으로 짧게 보고하세요.")
```
- 결과 파일: `data/comments/<날짜>.json`, `data/notes/companies.json` (추가분).
- Fable을 쓸 수 없으면(모델 오류 등) Opus가 `FABLE.md`대로 직접 쓰고, 마지막 메시지에 "Fable 사용 불가 → Opus 작성" 한 줄을 붙인다.

## 7. 검사 (1분) — Opus · **문장 가독성 확인 후 발간** (선생님 지시 2026-11-24)
```
python3 scripts/numbind.py bind <날짜>      # 12/9 수치 코드화 — 글 속 숫자판 숫자를 코드 자리표로 묶음(코멘트 `_num`)
python3 scripts/check_comments.py <날짜> --tidy
```
- 화면 숫자 칸(카드·헤드라인·대표 신고가·가이드·시나리오)에 자료 묶음에 없는 숫자 = `errors`(12/9부터 오류). Fable이 자료에 있는 값으로 고치거나 빼게 한다. 06:36까지 못 고치면 Opus가 그 숫자(와 단위)만 문장에서 빼고 올린다 — 숫자를 짐작해 넣지 않는다(06:38:30 푸시 유지). 늦은 최종값은 `late_fix.py`·허브 `fresh-propagate`가 `numbind.py render`로 다시 채운다.
- `--tidy`는 빈칸 모양만 고친다(앞뒤 빈칸·줄바꿈·두 칸 빈칸·문장부호 앞 빈칸). 낱말과 문장은 바꾸지 않는다.
- 결과의 `readability`는 문장 가독성·문단 모양 검사다: 90자 넘는 문장, 한 문장의 괄호 3개·숫자 6개·쉼표 4개 이상, 존댓말이 아닌 끝맺음, 마침표 없는 문단, 같은 끝말 3번 연속, 따옴표 모양 섞임, 빈칸·줄바꿈. `readability_summary`에 문장 수·평균 글자 수가 나온다.
- `errors`가 있거나 `unverified_numbers`·`readability`가 남아 있으면 **SendMessage로 같은 Fable 에이전트에** 검사 결과를 한꺼번에 보내 고치게 한다 (한 번만, **06:36까지 보낼 수 있을 때만, 2분 안에 끝내게** — 06:38:30 해석 푸시는 무조건). 가독성은 "숫자·사실은 그대로 두고 문장만 나누거나 다듬기"로 고치게 한다.
- 다시 고친 뒤에도 가독성 경고가 남으면, 정해진 시각 발간이 우선이므로 그대로 발간하고 마지막 메시지에 "가독성 경고 n건 남김" 한 줄을 붙인다. Opus는 문장을 고쳐 쓰지 않는다.
- 문단의 화면 모양(양쪽 정렬·낱말 안 끊기·줄 간격 통일)은 사이트 스타일(`assets/style.css` 맨 끝 '문단 모양 통일')이 맡는다. 매일 할 일은 없다.
- 그래도 남으면 Opus가 최소한만 손댄다: JSON 형식 오류만 고치고, 근거를 찾을 수 없는 숫자가 든 구절은 지운다(새 문장을 쓰지 않음). 마지막 메시지에 "검사 경고 n건 정리" 한 줄.
- 숫자를 고치기 전에는 Opus가 직접 자료(board·series·research)를 확인한다. 계산값(예: 453÷75≈6배)이 맞으면 그대로 둔다.

## 8. 저장 — 8-a 숫자판(06:28:30) · 8-b 해석(06:38:30) — Opus
8-a는 해설 파일이 아직 없어도 한다(코멘트 파일은 `data/raw/`가 아니라 `data/comments/`에 생기므로, 아직 덜 된 코멘트 파일은 8-a에 넣지 않는다 — `git add data ':!data/comments'`).
```
git pull -q --rebase --autostash   # 서버 작업이 먼저 올린 data(06:20 다시 만든 숫자판 포함)를 받는다 — export_db 전에
python3 scripts/export_db.py      # 날짜별 기록 DB(data/db.csv) 갱신 → 구글 시트 'Seoks 날짜별 기록'이 자동으로 읽음
git add data ':!data/comments' && git commit -m "data: <날짜> 숫자판" && git -c push.negotiate=true push      # 8-a
git pull -q --rebase --autostash && python3 scripts/late_fix.py <날짜>   # 8-b 전: 해석 속 숫자판 숫자를 새 숫자판 값으로(바뀐 칸 수·경고 한 줄)
git add data && git commit -m "data: <날짜> 해석" && git pull -q --rebase && git -c push.negotiate=true push    # 8-b
```
- `late_fix.py`가 `warn`에 '등락 방향이 바뀜'을 내면(드묾) 그 문장은 Fable에 한 번 고치게 하거나 정시가 우선이면 그대로 내고 수정판으로 고친다.
- `late_fix.py`는 첫 자료 묶음이 읽은 숫자판(`data/raw/brief_<날짜>.board.json`, brief.py가 그날 처음 묶을 때 한 번 남김)과 06:20 숫자판을 대조한다. 그래서 **자료 묶음은 06:15에 한 번만** 만든다 — 다시 만들어도 대조는 첫 값으로 하지만, Fable이 새 묶음을 다시 읽게 하지는 않는다(12/2 06:21 재생성으로 대조가 '같음'으로 끝난 일).
- `warn`의 '대표 신고가 목록이 바뀜'(새로 들어온 종목)·'못 바꾼 옛 숫자가 해석에 남음'(종목을 한글 이름으로만 쓴 문장 등)은 06:36 전이면 같은 Fable에 그 숫자만 고치게 하고, 아니면 그대로 내고 수정판으로 고친다(판단·점수는 그대로).
(`data/raw/`는 .gitignore 대상이라 자료 묶음·사실 조사 파일은 올라가지 않는다.)
GitHub Pages가 1분 안에 반영한다: https://hangseokemail-spec.github.io/seoks/

## 9. 다른 사람들 휴대폰 알림 (OneSignal 웹 푸시) — Opus가 GitHub 작업에 맡김
`data/notify/latest.json`에 제목·내용을 쓰고(`<...>` 채우기), 위 '맡기는 법'대로 `echo "send $(date -u +%FT%TZ)" > .github/triggers/notify` 와 함께 **한 번만** 푸시한다.
```json
{"date": "<YYYY-MM-DD>", "heading": "Seoks <M/D> 마감", "contents": "풍향계 <n> <구간> · <wind.verdict — 비었으면 wind.headline>",
 "url": "https://hangseokemail-spec.github.io/seoks/"}
```
- 끝나면 `git pull` 후 `data/notify/result.json`을 본다(`status`, `id`, `errors`).
- `errors`가 있으면 재시도하지 말고 마지막 메시지에 "다른 사람 알림 발송 실패: <이유>" 한 줄을 붙인다.
- 구독자가 없으면 "not subscribed" 오류가 오는데, 실패가 아니니 그대로 넘어간다.

## 9-1. 지침서 동기화 (1분) — Opus
알림을 보낸 **뒤에** 한다(발간을 늦추지 않게). `GUIDE.md` 7절 그대로:
```
python3 scripts/guide_export.py build      # "changed": false 면 끝
```
- `"changed": true`면 구글 드라이브 `create_file`(title·parentId=folder_id·contentMimeType "text/html"·base64Content=file_ref) → `prev_doc_id`가 있으면 `update_file`(fileId=prev_doc_id, title=prev_title_new, parentId=old_folder_id) → `python3 scripts/guide_export.py done <새 문서 id>` → `git add data/guide_sync.json && git commit -qm "지침서 동기화" && git pull -q --rebase && git push -q`.
- 이전 판은 지우지 않는다. 구글 드라이브에 닿지 않으면 건너뛰고 마지막 메시지에 "지침서 갱신 못 함" 한 줄.

## 10. 마지막 메시지 (= 선생님 휴대폰 Claude 알림) — Opus
300자 이내, 이 형식 그대로:
```
Seoks <M/D> 마감 | 풍향계 <n> <구간> | S&P <±x.xx%> 나스닥 <±x.xx%> | 트렌드캐치 <x.x> <판단> · 유동성 <x.x> <판단>
총평: <wind.verdict — 비었으면 wind.headline>
조심: <wind.guide.watch>
https://hangseokemail-spec.github.io/seoks/
```
문제가 있었으면(지표 누락, 재시도, 알림 실패, Fable 사용 불가, 가독성 경고 남김, 수정판 등) 한 줄 덧붙인다.

## 11. 측정 기록 (1분) — Opus · 허브 core/ops/README.md (2026-11-28~, 12/5 주간 보고)
알림·마지막 메시지 내용이 정해진 뒤, 허브 저장소(hangseokemail-spec.github.io)에서:
```
python3 core/tools/runlog.py add seoks 아침코멘트 "Fable 해석|fable|<토큰>|<도구 수>|<밀리초>" ["실적 일꾼|opus|…"]   # 일꾼 완료 알림의 subagent_tokens·tool_uses·duration_ms 그대로
python3 core/tools/runlog.py run seoks 아침코멘트 --start <시작 HH:MM> --end <끝 HH:MM> --edition 정식|축소|비상 [--late <분>] [--missing <빠진 숫자 수>]
git -c user.name="hangseokemail-spec" -c user.email="hangseokemail-spec@users.noreply.github.com" commit -qam "측정: seoks 아침 <날짜>" && git pull -q --rebase && git push -q
```
- 외부 API는 코드가 적는다: collect.py가 끝날 때 finviz·FRED·네이버 요청 수를 `data/ops/api_log.jsonl`에 남긴다(주간 보고가 읽음). 주 세션 토큰은 재는 길이 없으니 적지 않는다(추측 숫자 금지). 숫자를 못 받은 일꾼은 건너뛰고 note에 "사용량 없음".
- 허브를 쓸 수 없으면 건너뛰고 마지막 메시지에 "측정 기록 못 함" 한 줄.
