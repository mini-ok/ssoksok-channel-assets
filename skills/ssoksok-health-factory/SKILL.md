---
name: "ssoksok-health-factory"
description: "쏙쏙 건강백과 유튜브 영상(숏폼+롱폼) 제작 워크플로. 예약 실행 또는 '쏙쏙 건강백과 영상 만들어줘' 요청 시 사용."
---

# 쏙쏙 건강백과 · Tiny Body Co. 영상 공장

채널 2개: 한국어 **쏙쏙 건강백과**, 영어 **Tiny Body Co.** (슬로건 "Meet the tiny team keeping you alive."). 귀엽고 직관적인 2D 모션그래픽 건강 정보, 재미있되 믿을 만하게, 모든 영상은 유머로 끝낸다. 한 번 실행 = 주제 1개 → **롱폼 한국어 1 + 롱폼 영어 1 (각 90~120초, 최대 3분, 1920x1080) + 숏폼 1~2개씩 한·영 (40~50초, 1080x1920)**. 숏폼은 롱폼 장면·오디오를 재사용하되 단독으로 이해되게 만들고, 끝에 유머를 넣으며 '본편 보러가기' 광고 문구는 쓰지 않는다. 화면 태그에 회차 번호(#N)를 쓰지 않고 채널 이름만 쓴다. 유튜브 업로드는 하지 않는다(전달만). 코드는 `ssoksok-engine-code`, 캐릭터·대본 예시는 `ssoksok-example-episodes`에 있으니 먼저 읽는다.

## 0. 절대 규칙
- 숫자·출처를 지어내지 않는다. 수치는 공신력 있는 출처(WHO, CDC, FDA, NIH, 질병관리청, 학회, 대형 병원·대학)에서 WebFetch로 확인하고 2곳 이상 교차 확인되지 않으면 영상에서 한계를 말한다. 못 연 원문은 업로드 자료의 '사실 확인 메모'에 적는다.
- 진단·치료 권유, 약 용량, 치료 효과 단정, 공포 조장 금지. 마지막에 '일반 정보이며 의학적 조언이 아닙니다' 고지.
- 사용자 이메일 등 개인정보를 외부로 보내지 않는다.
- 막대·게이지에 근거 없는 수치를 그리지 않는다.

## 1. 세계관과 캐릭터
'몸속 회사 / tiny body company': 뇌 팀장(밀크티 구름 머리, 살구빛 피부, 안경, 넥타이 없음)과 장기 직원들. 승인된 9종은 chars.py(예시 스킬)에 있고 그대로 쓴다. 새 캐릭터를 임의로 바꾸지 않는다. 눈동자·커피잔 마스코트 같은 옛 방식은 폐기.

## 2. 환경 준비 (새 세션마다)
```bash
pip install --break-system-packages skia-python sherpa-onnx scipy numpy pillow
mkdir -p /home/claude/models && cd /home/claude/models
curl -sSL -O https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/sherpa-onnx-supertonic-tts-int8-2026-03-06.tar.bz2
curl -sSL -O https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-zipformer-korean-2024-06-24.tar.bz2
curl -sSL -O https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-moonshine-tiny-en-int8.tar.bz2
for f in *.tar.bz2; do tar xjf $f; done
ls /usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc
```
엔진 스킬의 파일들을 `/home/claude/shorts-health/`에 쓴다. 다운로드가 막히면 TTS 없이 진행하지 말고 중단 보고.

## 3. 주제 고르기
주제 인덱스 = (2026-10-24 이후 지난 일수 × 2) + 슬롯(오전 실행 0, 저녁 실행 1; KST 09시대=0, 19시대=1). 이미 만든 주제(메모리 /areas/ 참고)는 건너뛴다. 시범 주제 '뇌 팀장 vs 카페인'은 완료. 후보: 손 씻기(CDC/WHO) · 물 8잔의 진실 · 거북목 · 낮잠 길이 · 비타민D · 블루라이트 안경 · 자외선 차단제 · 나트륨(WHO) · 하루 걸음 수 · 오래 앉기 · 칫솔질과 치실 · 자기 전 스마트폰 · 아침 식사 · 식후 걷기 · 환기 · 해열제 오해 · 미세먼지 · 스트레칭 · 오메가3 · 설탕(WHO) · 베개 높이 · 이어폰 음량 · 감기와 비타민C · 키보드 자세 · 소변 색 · 코골이 · 식이섬유 · 두통 신호. 소진되면 새로 만든다.

## 4. 조사 → 대본
1. WebSearch/WebFetch로 사실표(수치·단위·출처 URL).
2. 한국어 롱폼 대본 먼저: 후크 → 핵심 사실 → 기관 출처 말하기 → 실천 1개 → 한계/개인차 → 유머 마무리. 영어는 직역이 아니라 같은 장면에 맞춘 자연스러운 대본.
3. 숏폼은 롱폼 조각 중 후크+핵심+유머만 골라 단독 완결(40~50초).
4. 조각: `dict(id, scene, tts, disp)`. 숫자는 한글 읽기, 기관명은 띄어 쓰기. 한 줄 약 16자, 2줄 권장.

## 5. 음성
나레이션 속도: 한국어 1.25, 영어 1.2 (Supertonic 2 int8, steps 8). ASR 왕복 CER > 0.25 조각은 표기 수정 후 재생성(예: '반감기'가 '방관기'로 들리면 표기를 바꾼다). 구글 Chirp3 HD Despina는 사용자 승인 전까지 쓰지 않는다(texttospeech.googleapis.com 접근 가능한 환경에서 샘플 시험은 가능). 영어 음성은 미정.

## 6. 렌더와 검증
에피소드 폴더에 shared.py(대본·장면), ko_long/en_long/ko_sA/ko_sB/en_sA/en_sB 구성은 예시 스킬 참고. preview로 대표 프레임을 PIL 시트로 묶어 Read로 직접 본다: 자막 잘림·겹침, 글자 깨짐, 수치·출처 일치. ffprobe로 길이·해상도, 라우드니스 약 -14 LUFS. 렌더는 nohup 백그라운드 + until 루프 대기. `pkill -f` 금지.

## 7. 전달
SendUserFile로 mp4 전부와 한·영 업로드 자료 md(제목 후보 3개 추천 표시, 썸네일 문구 3단어 이하, 설명란+고지문, 출처 URL, 태그, 사실 확인 메모)를 보낸다. 업로드는 사용자가 한다. 마지막에 두세 문장 요약.

## 8. 막혔을 때
네트워크 실패, 출처 없음, 렌더 실패 시 억지로 만들지 말고 막힌 점과 다음 방법을 한국어로 짧게 보고.