# 14주차 검증 기록

검증일 2026년 11월 27일 · macOS arm64 · 학생용 Python 3.11.14

| 항목 | 확인 범위 |
|---|---|
| 01번 Notebook | 새 커널에서 코드 셀 6개 실행. 800개 동일 도착 일정, 모델 대상 400건, 3개 시나리오 비교와 CSV 저장. 비허용 요청 모델 시도 0건. |
| 02번 Notebook | 로컬 Ollama와 Langfuse 연동으로 새 커널에서 코드 셀 7개 실행. 본 측정 요청 12건, 생성 시도 6건, 준비 호출 1건 별도. C01/C02/C03 Trace 서버 재조회. |
| 비용과 시간 | 합성 A/4와 B/4의 제시간 유효 응답 60.75%, B/6은 98%. 로컬 C01 입력 토큰 176 → 119. 소수 로컬 실측은 요청별 사례로 표시. |
| 음성·자막 | 교수 단독 발화에서 뽑은 기준 음성으로 로컬 Qwen3-TTS 합성. 48개 MP3와 WebVTT, 192개 시간 구간을 원고·파일 길이와 대조. 전체 21분 37초, 연속 경로 약 16분 33초. 구간별 한국어 자동 전사로 대표 문장을 점검했습니다. |
| HTML·PDF | HTML 48장, 데스크톱·태블릿·모바일 너비 검사. PDF 한 페이지 한 장표, 48쪽, 실습·과제 링크 포함. |
| 공개 자료 | 합성 내레이션 산출물만 포함. 녹음 원본, 개인 기준 음성과 추출 파일, 실습 결과, 환경 변수는 저장소 배포 대상에서 제외. |

100분은 장표 확인 문제와 자율 실습을 포함한 권장 학습 시간입니다. 합성 모델 가격과 부하의 시뮬레이션은 운영 연동과 실 요금 견적과 구분합니다.

## 재생성과 확인

```sh
python scripts/build_week14_notebooks.py
python scripts/build_week14_html.py
python scripts/verify_week14_audio.py
node scripts/verify_week14_browser.mjs
```

오디오 제작용 환경은 학생용 환경과 분리합니다. 제작 때 Apple Silicon, Python 3.12, MLX-Audio 0.6.8과 [Qwen3-TTS 0.6B Base 변환 모델](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-0.6B-Base-8bit)의 확인된 리비전을 사용했습니다. `scripts/build_week14_audio.py --reference … --transcript … --model …`은 본인이 사용할 수 있는 기준 음성과 일치 원고를 로컬 입력으로 받습니다. 학생은 오디오 생성을 위한 설치 없이 HTML에서 재생합니다.
