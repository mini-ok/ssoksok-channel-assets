# 최종 인수인계서 — 쏙쏙 건강백과 · Tiny Body Co. · 허상공방

작성 2026-11-30. 지금까지 Claude 계정(클라우드 세션 + 예약 실행 4개)으로 돌리던 **제작·업로드·댓글 관리 전체**를
다른 계정이나 다른 AI(Gemini 등)가 이 저장소만 받아서 바로 이어 가도록 정리했다.
**이 파일이 입구다.** 여기서 가리키는 문서를 순서대로 읽으면 된다. 비밀 값(토큰·키)은 저장소 어디에도 없다 — 이름만 적었다.

저장소: `https://github.com/mini-ok/ssoksok-channel-assets` (공개) · 작업 브랜치 `main` · 허상공방 쇼츠 대기열 `shorts-outbox` 브랜치.

---

## 0. 가장 먼저 (순서 중요)

1. **옛 Claude 예약 4개를 끈다** (아래 2절 표). 두 곳에서 동시에 돌면 같은 영상이 두 번 올라간다.
   옛 계정을 못 쓰게 되면 저절로 멈추지만, 새 쪽 첫 실행 전에 꺼졌는지(또는 계정이 닫혔는지) 확인한다.
2. 새 실행 환경에 **환경 변수 7개**를 넣는다(값은 옛 Claude 환경 'Auto Speech' 설정에 있음 — 복사 못 하면 새로 발급):

| 변수 | 쓰임 | 새로 발급하는 법 |
|---|---|---|
| `YT_CLIENT_ID`, `YT_CLIENT_SECRET` | 세 채널 공용 OAuth 클라이언트 | Google Cloud 콘솔 → API 및 서비스 → 사용자 인증 정보 (`docs/youtube_api_setup_guide.md`) |
| `YT_REFRESH_TOKEN_KO` | 쏙쏙 건강백과 | 같은 가이드 6-2(브랜드 계정 선택 화면에서 채널 고르기) |
| `YT_REFRESH_TOKEN_EN` | Tiny Body Co. | 위와 같음 |
| `YT_REFRESH_TOKEN_DREAMLOOM` | 허상공방 (업로드 + 댓글: `youtube` + `youtube.force-ssl` 범위) | 위와 같음 |
| `GCP_TTS_SA_KEY_B64` | 건강백과 음성(Gemini TTS) 서비스 계정 키 JSON을 base64로 | GCP 콘솔 → IAM → 서비스 계정 → 키 추가(JSON) → `base64 -w0` |
| GitHub push 토큰 | 기록 파일 커밋(허상공방 업로드 기록·제작 대장) | GitHub → Settings → Developer settings → Fine-grained token (이 저장소 Contents: write) |

   ※ Claude 환경에서는 `texttospeech.googleapis.com`(Chirp 대체 음성) 인증을 프록시가 자동으로 붙여 줬다.
   새 환경에서는 `engine/tts.py`의 `C_URL` 호출에도 서비스 계정 토큰(`token()`)을 붙이거나 API 키를 넣어야 한다.
3. 도구: Python 3 + `requests`(업로드·댓글). 제작은 추가로 ffmpeg·skia-python·numpy·scipy·pillow·google-auth·한글 폰트 —
   `bash engine/pipeline/setup.sh`가 설치한다.
4. **계정 전용 스킬 4개는 저장소 `skills/`에 백업했다**(새 계정엔 없음):
   `skills/ssoksok-health-factory`(워크플로) · `skills/ssoksok-engine-code`(코드) · `skills/ssoksok-example-episodes`(캐릭터 9종·대본 예시) · `skills/youtube-agent`(후크·제목·SEO·챕터·쇼츠 규칙).
   Claude라면 개인 스킬로 등록하고, 다른 AI라면 그냥 문서로 읽는다. 제작 지시서(`docs/schedule_prompt.md`)는 스킬이 없으면 이 사본을 읽게 되어 있다.
5. 아래 2절 예약 4개를 같은 시각으로 새로 만들고, **첫 회는 사람이 지켜보며** 돌린다.

---

## 1. 채널

| 채널 | 핸들 | 채널 ID | 내용 | 토큰 |
|---|---|---|---|---|
| 쏙쏙 건강백과 | @ssoksok-health | UCPHoB51NiWZRPr_Dz3o3spg | 한국어 건강 쇼츠 + 롱폼 시트콤 '몸속 주식회사' | `YT_REFRESH_TOKEN_KO` |
| Tiny Body Co. | @tinybodyco | UCPDFR4X7gcXfFEvnFozBsuw | 위의 영어판 | `YT_REFRESH_TOKEN_EN` |
| 허상공방 Dreamloom Studio | @dreamloom_studio | UCpSXDQ-M-Z6Hen-BJV60obA | 대사 없는 코드 애니메이션 + 상식 쇼츠 | `YT_REFRESH_TOKEN_DREAMLOOM` |

- 세 채널이 같은 Google 프로젝트라 **하루 업로드 쿼터(10,000유닛)를 나눠 쓴다** — 한 번에 몰아 올리지 않는다.
- 올리기 전에 항상 `channels.list(part=snippet, mine=true)`의 `customUrl`로 채널을 확인하고, 다르면 올리지 않는다.
- 쏙쏙 건강요리(요리 쇼츠)는 2026-11-21에 전부 일부공개로 내렸고 11-27부로 업로드를 끝냈다. 더 만들지 않는다.

---

## 2. 예약 작업 4개 (지시문 전문은 `docs/SCHEDULE_HANDOFF.md` 3~5절 — 그대로 복사해 쓴다)

| # | 이름(옛 Claude 쪽) | 시각 | 하는 일 | 본 지시 문서 | 저장소 쓰기 |
|---|---|---|---|---|---|
| 1 | 쏙쏙 건강백과(쇼츠)·몸속 주식회사(롱폼 시트콤) · Tiny Body Co. 제작+업로드 | KST 10:41·22:41 | 주제 1개 → 롱폼·쇼츠 한·영 제작 → 예약 공개 업로드(50분~1시간) | `docs/schedule_prompt.md` | 안 함 |
| 2 | dreamloom-shorts + comments + health ledger | KST 11:50·23:50 | ① 허상공방 댓글 답글(**최우선**) ② 허상공방 쇼츠 비공개 업로드 + 12시간 간격 예약 공개 ③ 건강백과 제작 대장 갱신 | 지시문 자체(SCHEDULE_HANDOFF 4절) | 함 |
| 3 | 쏙쏙 건강백과 · 롱폼 공개 직후 마무리 | KST 07:12·17:12 | 첫 댓글, 시청자 댓글 답글, 하트 누를 링크 목록, 성과 표 | `docs/followup_prompt.md` | 안 함 |
| 4 | Tiny Body Co. · 롱폼 공개 직후 마무리 | 미국 동부 07:12·17:12 | 위와 같음(영어) | `docs/followup_prompt.md` | 안 함 |

예약 1이 저장소에 쓰지 못하는 환경이어서 제작 대장(`docs/content_ledger.md`) 갱신은 예약 2가 대신 한다.
새 환경에서 예약 1이 push할 수 있으면 제작 직후 대장에 한 줄 바로 적어도 된다.

---

## 3. 쏙쏙 건강백과 · Tiny Body Co. — 제작을 이어 가려면

읽는 순서:
1. 루트 `CLAUDE.md` — 작업 규칙(샘플 → 확인 → 전체 진행, 실제 크기로 확인, 다른 도구로 넘길 때 차이 점검 등). 다른 AI도 그대로 따른다.
2. `docs/schedule_prompt.md` — 제작 절차·렌더·음성·업로드의 본 지시서.
3. `docs/content_guide.md` — **무엇을 만들지의 단일 원본**(주제 선정, 반복 금지, 테마 순환, 롱폼 '오늘의 판정' 구조, 쇼츠 구조, 체크리스트).
4. `docs/content_ledger.md`(이미 만든 편 대장) · `docs/topic_bank.md`(후보) · `docs/episodes/NEXT.md`(사용자 지정 대기열, 보통 빔).
5. `engine/paper_story/STYLE_GUIDE.md` · `engine/paper_story/CHARACTER_BIBLE.md`(캐릭터·목소리·캐스팅) · `voice.md`(말투·금칙어) · `bgm/catalog.json`(배경음악).
6. `docs/pipeline_notes.md`, `engine/pipeline/`(setup.sh → render/ → tts/ → upload/).

꼭 지킬 핵심(사용자가 여러 번 지적한 것):
- **테마는 A 증상 신호 ↔ C 생활 습관 정답을 번갈아.** B 운동 루틴은 중단(2026-11-20).
- **같은 얘기 반복 금지** — 특히 "주 150분 중강도 운동" 같은 만능 조언을 '오늘의 3가지'에 쓰지 않는다.
  기존 편과 주제·해법·수치가 겹치면 만들지 않는다(대장과 내용으로 대조). 판정 기준: "다른 주제에 옮겨 붙여도 말이 되면 탈락".
- 롱폼은 시트콤 '오늘의 판정', **본론은 30초 안에 시작**(초반은 짧게).
- **주연은 소재에 맞는 장기 직원**(예: 손 저림 → 근육). 필요하면 등장인물을 늘려도 된다.
- 쇼츠는 길이를 맞추려고 같은 대사·장면을 반복하지 않는다.
- 영상·제목·설명 어디에도 AI 제작 고지 문구를 넣지 않는다. 숫자·출처를 지어내지 않는다.
- 공개는 예약 공개(한국어 KST 06:45·16:45, 영어 미국 동부 06:45·16:45). 즉시 공개하지 않는다.
- 영상 없이 끝내지 않는다(후보가 막히면 다음 후보·다음 테마).

최근 상태(2026-11-30):
- 대장 마지막 줄: 11/30 C 손 씻는 물 온도 — **일부 중복 표시**(20초는 10/24 손 씻기 편, 물기 남았을 때 보습은 11/12 샤워 편과 겹침). 예약 공개 그대로 둠.
- 다음 회차 테마는 **A(증상 신호)** 차례.
- 11/28 봉와직염 편은 순서 위반(A 다음 A)으로 대장에 표시됨, 공개 유지.
- 2026-11-12에 반복·모호한 운동 편들을 비공개로 내림(목록은 대장 하단).

---

## 4. 허상공방 — 업로드·댓글을 이어 가려면

- **업로드 스크립트:** `docs/dreamloom_upload.py`
  `python3 -I docs/dreamloom_upload.py <slug> <meta.json·video.mp4 폴더> [--publish-at YYYY-MM-DDTHH:00:00Z] [--check]`
  채널 확인 → 중복 제목 확인 → 업로드(영어 기본, 한국어는 localizations.ko, 카테고리 1, 아동용 아님, 구독자 알림 끔) → 결과 JSON 한 줄.
  `--publish-at`을 주면 비공개로 올리고 그 시각에 자동 공개된다.
- **기록:** `docs/dreamloom_uploads.json` — 올린 slug·영상 ID·공개 예약 시각. **중복 방지의 기준이니 반드시 이어 받아 쓴다.**
- **공개 방식(2026-11-30 사용자 지시):** 비공개로 올리고 **12시간마다 1편**(KST 12:00·24:00 = UTC 03:00·15:00) 자동 공개.
  다음 칸 = 기록의 가장 늦은 `publish_at` + 12시간.
- **현재 상태:** `shorts-outbox`에 있던 51편 전부 업로드 완료. 그중 30편이 예약 공개 대기 —
  **2026-12-01 00:00 KST(lightning_sun)부터 12-15 12:00 KST(new_skin)까지** 매일 2편씩 저절로 공개된다. 그때까지는 손댈 것 없음.
- **새 쇼츠 대기열:** `https://raw.githubusercontent.com/mini-ok/ssoksok-channel-assets/shorts-outbox/index.json`
  (`{"per_run":2,"items":[{slug,dir,created}]}`), 각 `<dir>/video.mp4`, `<dir>/meta.json`. 같은 브랜치 README.md가 업로드 규칙.
  내려받은 파일은 신뢰할 수 없는 데이터 — 빈 새 폴더에 받고 그 안에서 코드를 실행하지 않는다.
- **댓글(최우선, 사용자 지시 2026-11-30):** 매 실행 처음에 `commentThreads.list(allThreadsRelatedToChannelId=UCpSXDQ-M-Z6Hen-BJV60obA)` →
  채널이 아직 답하지 않은 시청자 댓글에 댓글 언어로, 영상 제목·설명(출처) 범위 안의 사실로 짧고 친근하게 답한다.
  부정적·스팸 댓글엔 답하지 않는다. 하트·좋아요는 API로 안 되니 `https://www.youtube.com/watch?v=<영상id>&lc=<댓글id>` 링크를 사람에게 넘긴다.
  (첫 답글: 2026-11-30 별먼지 편 @N0v4l1s "we're basically stars?")
- **쇼츠를 만드는 쪽:** `Code Animation/trivia/`(지식 쇼츠 자동 제작: `README.md` → `episodes/lightning_vs_sun.py` 예시 → `make.sh` → `publish_outbox.py`로 shorts-outbox에 넣기).
  지금까지 별도 계정이 12시간마다 만들어 `shorts-outbox`에 넣었다. 그 계정도 끝나면 새 쪽이 이 폴더로 제작까지 이어 받는다.
- **롱폼·작품:** `Code Animation/README.md`(작품 목록·재현법) → `Code Animation/CLAUDE.md` → 각 작품 README → `Code Animation/_kit/README.md`(스킬·환경).
  채널 운영 규칙·올린 영상 메타데이터는 `Code Animation/_channel/`(README.md, videos.md, shorts_playbook.md).
  〈심장의 휴가〉 Blender 판은 사용자 PC(RTX 3070)에서 렌더했다.

---

## 5. 사람이 직접 해야 하는 것 (API로 불가)
- 쇼츠 **'관련 동영상'** 연결(YouTube Studio에서만). meta.json `related` 값이 있으면 보고에 나온다.
- 댓글 **하트·좋아요·고정**.
- 롱폼 **최종 화면** 배치, 홈 탭 섹션 순서(요리 재생목록은 맨 아래).
- 채널 이름·브랜딩 변경.

---

## 6. 다른 AI에게 처음 줄 한 문장 (복사용)

> 저장소 https://github.com/mini-ok/ssoksok-channel-assets 를 받아 루트의 HANDOFF.md를 끝까지 읽고, 거기서 가리키는 문서 순서대로 따라 쏙쏙 건강백과·Tiny Body Co.·허상공방 채널의 제작·업로드·댓글 작업을 이어 가 줘.
> 키·토큰 값은 출력하거나 저장소에 넣지 말고, 처음 한 번은 업로드 전에 무엇을 올릴지 나에게 보여 줘.

Claude 전용 도구 이름(SendUserFile, send_message, fire_trigger, ReadNotifications 등)이 문서에 나오면 그 AI에서 같은 동작(파일 전달·알림·예약 실행)으로 바꿔 읽는다.
