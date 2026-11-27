# 14주차 자율 실습

**01은 합성 로그 분석, 02는 실제 Ollama 실행**입니다. 두 경로 중 하나로 운영 판단을 작성할 수 있습니다. 환경을 이미 갖췄다면 두 경로를 이어 진행해도 됩니다. [30쪽 자율 실습 안내](https://smilesjcha.github.io/llmops-16week/week14/lecture/#slide-30)

13–14주차 통합 과제는 아래와 같은 Python 환경에서 과제 전용 Notebook으로 진행합니다. [과제 안내](https://smilesjcha.github.io/llmops-16week/week14/assignment/) · [과제 Notebook](../assignment/01_operations_review.ipynb)

| Notebook | 시작 조건 | 결과 |
|---|---|---|
| [01 비용·지연·용량](notebooks/01_cost_latency_capacity.ipynb) | Python 3.11, Docker 및 모델 없이 실행 | 같은 도착 일정의 비용·완료 지연·대기열 비교 |
| [02 안전 정책을 적용한 Ollama](notebooks/02_safe_ollama_comparison.ipynb) | Python 3.11, Ollama와 안내된 모델 | 두 프롬프트의 토큰·시간·답변 비교, 선택 Langfuse 화면 |

## VS Code 준비

저장소 전체를 열고 Python·Jupyter 확장을 켭니다. 기존 Python 3.11 `.venv`는 그대로 사용하세요. 환경이 없다면 저장소 루트에서 아래 순서로 준비합니다.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements/week14-lab.txt
python -m pip check
```

Windows PowerShell에서는 환경 생성과 활성화에 `py -3.11 -m venv .venv`, `.\.venv\Scripts\Activate.ps1`를 사용합니다. Notebook의 **Select Kernel → Python 3.11 .venv**를 선택하고 해당 코드 셀을 위에서 아래로 실행합니다.

## 01 · 합성 로그 분석

| 코드 셀 | 확인할 결과 |
|---|---|
| 1 | 같은 도착 일정 800건과 생성 가능 대상 400건. 60–80초 피크. |
| 2 | A/4, B/4, B/6의 동일 요청 ID. 비허용 케이스의 모델 시도 0회. |
| 3 | 총 모델 비용과 유효 답변 천 건당 비용. B/6은 B/4보다 총 모델 비용이 높고 유효 답변당 비용은 낮습니다. |
| 4 | A/4와 B/4의 완료 유효 p95는 1,500ms 이내. 생성 대상 전체 기준 제시간 유효 응답은 모두 60.75%. |
| 5 | B/6의 제시간 유효 응답 98%, 시간 초과 및 대기 만료 0건. 합성 시뮬레이션의 결과입니다. |
| 6 | 슬롯 수를 수정하고 수업용 90% 목표 비교. `week14/lab/reports/simulated_capacity_summary.csv` 생성. |

모델 비용은 백만 입력 토큰당 1 USD, 백만 출력 토큰당 4 USD라는 **가정**입니다. 복제본·상담 인력 비용은 별도입니다. 예약된 슬롯은 재시도 대기 중에도 유지되고, 이미 시작된 모델 작업은 고객의 시간 초과 뒤에도 이어질 수 있다고 가정합니다. B의 품질 유보는 C04 일부에 지정한 합성 사례입니다.

## 02 · 실제 Ollama 비교

Ollama 앱을 켜고 아래 모델이 있는지 확인합니다. 모델이 없을 때 한 번 내려받습니다.

```sh
ollama list
ollama pull qwen2.5:1.5b-instruct
```

Langfuse 화면도 보고 싶다면 기존 Docker 환경을 먼저 시작하고 셀 1의 `ENABLE_LANGFUSE = True`를 설정합니다. [11주차 Docker·로컬 계정 안내](../../week11/lab/langfuse/README.md)

```sh
python week11/lab/langfuse/init_env.py
docker compose -f week11/lab/langfuse/compose.yaml up -d --wait --wait-timeout 300
```

| 코드 셀 | 확인할 결과 |
|---|---|
| 1 | 모델명, 버전, `w14-compare-…` 세션 ID. 기본 반복 1회. |
| 2 | 13주차 권한 정책과 합성 연락처 출력 검사. C02·C06 DENY, C03 REVIEW에서 모델 미호출. |
| 3 | 준비 호출 1건. 로딩 시간과 왕복 시간을 본 측정과 별도로 표시. |
| 4 | 본 측정은 기본 12개 요청과 6회 생성 시도. 반복을 2로 바꾸면 24개 요청과 12회 생성 시도. |
| 5 | 같은 케이스의 A/B별 입력·출력 토큰, 지연, 가정 비용. 오류로 토큰을 받지 못한 행은 결측. |
| 6 | 공개 규정에서 **수령 후 7일·미착용 조건**을 대조. 선택 시 Langfuse 링크와 서버 확인 표. |
| 7 | `week14/lab/reports/local_paired_requests.csv` 생성. 근거를 보고 채택·추가 측정·보류를 선택. |

**Langfuse 시연**은 [로컬 Langfuse](http://localhost:3011)에서 로그인한 뒤 셀 6의 링크로 진행합니다. C01은 **Tree → 02-ollama-generation → Metadata**에서 모델 왕복과 로딩 시간을 보고 사용량 카드에서 토큰을 확인합니다. C02·C03은 **Tree → 03-audit → Preview의 Output**에서 결정과 사유를 봅니다. C02·C03의 Generation은 없고, 세 요청의 원문 입력과 모델 원문 출력은 Trace에 기록하지 않습니다. [13주차 실제 감사 화면](https://smilesjcha.github.io/llmops-16week/week13/lecture/#slide-48)

**판단 메모 예시**

“후보 B의 입력 토큰 수가 감소했다. 같은 사례에서 로컬 왕복 지연은 증가 또는 감소가 엇갈렸다. 권한 위반 요청은 생성하지 않았고, 공개 교환 조건은 직접 대조했다. 피크 처리량은 별도 부하 조건으로 재검증한다.”

토큰이 처리된 로컬 실행을 운영용 용량 벤치마크로 사용하지 않습니다. 각 가정, 표본 수, 실제 관측값을 함께 남깁니다. 자료를 마치면 [43쪽 해설](https://smilesjcha.github.io/llmops-16week/week14/lecture/#slide-43)에서 결과를 비교할 수 있습니다.
