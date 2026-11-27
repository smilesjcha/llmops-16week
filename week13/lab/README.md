# 13주차 실습 · 권한, 개인정보, 감사 기록

**실행 순서**는 Notebook 01의 코드 셀 1–7, Notebook 02의 코드 셀 1–5입니다. 셀 번호는 설명을 제외하고 실행 코드만 셉니다. 수업에서는 01을 함께 실행하고 02는 교수 시연 후 본인 PC에서 재현합니다. 모든 주문·문의·사용자·연락처는 수업용 합성 데이터입니다.

- [01 권한과 공급자 오류](notebooks/01_policy_and_failure_cases.ipynb)
- [02 Ollama와 Langfuse 감사 기록](notebooks/02_ollama_langfuse_audit.ipynb)
- [강의안 40쪽 실습 시작](https://smilesjcha.github.io/llmops-16week/week13/lecture/#slide-40)
- [교수용 셀별 진행과 설명 포인트](https://smilesjcha.github.io/llmops-16week/week13/lecture/instructor/#lab-cells)

## VS Code의 Python 환경

VS Code에서 저장소 전체 폴더를 열고 **Python**과 **Jupyter** 확장을 설치합니다. 이미 Python 3.11 `.venv`가 있으면 재사용합니다. 아래는 저장소 루트에서 처음 준비하는 macOS/Linux 예시입니다.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements/week13-lab.txt
python -m pip check
```

Windows PowerShell에서는 첫 두 줄을 `py -3.11 -m venv .venv`, `.\.venv\Scripts\Activate.ps1`로 실행합니다. 두 Notebook 오른쪽 위 **Select Kernel → Python Environments → 저장소 .venv**를 선택합니다. 01번은 이 상태부터 실행 가능합니다.

## 01 · 권한과 공급자 오류

함수 호출, 합성 응답 재생, 로컬 HTTP를 순서대로 비교합니다. Azure/OpenAI 키나 결제 계정은 필요 없습니다.

| 코드 셀 | 실행 후 확인 | 학생에게 설명할 내용 |
|---|---|---|
| 1 | Python 3.11, 합성 사례 6건 | subject는 로그인 절차를 거친 서버 맥락을 가정합니다. |
| 2 | C01 ALLOW, C02 DENY, C03 REVIEW | 같은 문장이라도 열람 권한과 확인 상태가 행동을 바꿉니다. |
| 3 | 고객 게시 문서 1개, 합성 이메일 치환 | 역할·게시 조건과 개인정보 최소화는 별개입니다. |
| 4 | 세 허용 사례만 샘플 생성. 합성 연락처가 섞인 출력은 REVIEW | 모델 응답의 필드·문서 출처·표현 검사와 기록 필드 제한을 확인합니다. |
| 5 | ‘안전화’ 문의만 오탐. 정상 3건 중 1건 | 차단율을 전체 사례로 평균 내면 과차단을 놓치기 쉽습니다. |
| 6 | 12개 공급자 응답의 원인과 다음 행동 | Azure 400 오류와 200 종료 사유, OpenAI 일시 제한과 사용 한도를 비교합니다. |
| 7 | 429 남은 시간·시도 횟수 변경, 실제 로컬 HTTP 3종과 ReadTimeout 1건 | 로컬 서버가 반환한 HTTP와 HTTP 응답이 없는 클라이언트 예외를 구분합니다. |

공급자 예시는 공식 응답 구조를 축약한 재생 데이터입니다. 로컬 재현에서는 임의 포트의 `127.0.0.1`로만 요청하고 셀이 끝날 때 서버를 닫습니다. 정책 차단을 다른 모델로 우회하는 동작은 구성하지 않습니다. 이 예시의 250ms 응답 여유와 1회 재시도는 수업용 값입니다. 실제 시스템은 공급자 헤더, 여유 시간, 요청 성격과 SDK 재시도 설정을 함께 확인합니다.

## 02 · 실제 Ollama와 Langfuse

처음에는 Docker 이미지와 모델을 미리 다운로드합니다. Docker Desktop과 Ollama를 켜고 저장소 루트에서 실행합니다. 이미 11주차 환경이 준비됐으면 같은 컨테이너와 모델을 사용합니다.

```sh
python week11/lab/langfuse/init_env.py
ollama pull qwen2.5:1.5b-instruct
docker compose -f week11/lab/langfuse/compose.yaml up -d --wait --wait-timeout 300
docker compose -f week11/lab/langfuse/compose.yaml ps
```

[로컬 Langfuse](http://localhost:3011)에서 `week11/lab/langfuse/.env`에 생성된 실습 계정으로 **Sign In** 합니다. 기존 프로젝트 **Week 11 Ollama**의 Trace를 재사용하며 `w13-policy-…` 세션과 `week13` 태그로 구분합니다. [Docker 준비·설치 오류·중지 방법](../../week11/lab/langfuse/README.md)

| 코드 셀 | 실행 후 확인 | Langfuse 화면에서 볼 것 |
|---|---|---|
| 1 | Ollama 버전·모델명·Langfuse 인증 | 로그인과 모델 사전 준비를 먼저 확인합니다. |
| 2 | C01 실제 생성 1건. 정책 통과 시 ALLOW, 검증 실패 시 REVIEW | Trace 링크 → `02-ollama-generation`. 시간과 종료 사유만 기록합니다. |
| 3 | C02 DENY, C03 REVIEW. 생성 호출 없음 | C02·C03 링크 → 왼쪽 목록에는 권한과 감사만 있습니다. |
| 4 | 서버에 저장된 Trace 3건과 생성 여부 `[True, False, False]` | `03-audit` → 오른쪽 Output에서 사유·정책 버전·호출 여부를 확인합니다. |
| 5 | `week13/lab/reports/trace-evidence.json` | 로컬 파일과 Trace 주소는 본인 PC에서 확인합니다. |

**셀 4 실행 후 Langfuse 시연**

1. **C01 Trace → Tree → `02-ollama-generation` → Metadata.** `generation_ms`와 `finish_reason`을 확인합니다. 이 작업이 실제 모델 호출입니다. 답변의 기준일과 미착용 조건은 VS Code의 셀 2 출력에서 원문 규정과 비교합니다.
2. **C02 DENY Trace → Tree → `01-permission` → `03-audit` → Preview의 Output.** 생성 작업이 없고 `DENY`, `access_denied`, `support-policy-v2`, `model_attempted=false`가 남습니다. 서비스가 모델을 부르기 전에 권한을 확인한 증거입니다.
3. **C03 REVIEW Trace → Tree → `03-audit` → Preview의 Output.** `REVIEW`, `ownership_unverified`, `model_attempted=false`를 C02와 비교합니다. 사유 코드로 권한 불일치와 확인 불가를 구분합니다. 셀 5로 돌아와 결과를 저장합니다.

같은 시연 순서가 02번 Notebook의 셀 4 아래와 강의안 46–48쪽 발표자 노트에도 있습니다. [실제 감사 화면](https://smilesjcha.github.io/llmops-16week/week13/lecture/#slide-48)

**답변 검토 예시**

검증 실행 중 실제 답변이 공개 규정의 ‘수령 후 7일’을 ‘주문 후 7일’로 바꾸고 미착용 조건을 빠뜨렸습니다. Notebook의 출력 검사는 필드·출처 ID·민감 패턴을 확인합니다. 답변이 의미를 유지했는지는 원문과 직접 대조합니다. 다시 실행했을 때는 해당 실행의 실제 답변을 읽습니다.

**확인 순서와 재실행**

Trace가 바로 보이지 않으면 코드 셀 4에서 서버 저장을 기다리고 같은 링크를 새로고침합니다. 셀 2–3을 다시 실행하면 새 요청과 Trace가 생깁니다. 연결 오류는 `ollama list`, Docker Compose 상태, 3011 포트, 기존 .env와 DB의 프로젝트 설정 순으로 확인합니다. 02를 실행하기 어려운 경우 강의안 46–48쪽의 실제 기록으로 결과를 먼저 읽습니다.

## 공식 참고 자료

- Azure 429와 제한 진단. [Microsoft Learn 오류 가이드](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/troubleshoot-errors) · [OpenAI API 오류](https://developers.openai.com/api/docs/guides/error-codes)
- Azure Chat Completions 입력·출력 정책과 스트리밍. [콘텐츠 필터](https://learn.microsoft.com/en-us/azure/ai-services/openai/concepts/content-filter?tabs=python) · [스트리밍 동작](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/content-streaming?view=foundry-classic)
- 입력 경로와 이미지 처리. [Prompt Shields](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/content-filter-prompt-shields) · [이미지 분석](https://learn.microsoft.com/en-us/azure/ai-services/content-safety/quickstart-image)
- 모델 로그의 기록 범위. [Langfuse 마스킹](https://langfuse.com/docs/observability/features/masking)
