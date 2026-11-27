# 13주차 제작·검증 기록

검증일은 2026년 11월 27일입니다. Python 3.11.14, Ollama 0.40.6, `qwen2.5:1.5b-instruct`, 로컬 Langfuse 서버 4.78.0과 SDK 5.2.0 환경에서 실행했습니다.

| 범위 | 확인 결과 |
|---|---|
| Notebook 01 | 새 커널에서 코드 셀 7개, 오류 0. 정책 사례 6개, 공급자 응답 예시 12개, 로컬 HTTP 3건 및 ReadTimeout 1건 확인 |
| Notebook 02 | 새 커널에서 코드 셀 5개, 오류 0. 실제 Ollama 1회, Langfuse 서버에서 Trace 3건 재조회 |
| C01·C02·C03 | ALLOW 4개 Observation, DENY 3개, REVIEW 3개. C01에만 Generation. Observation 입력과 Generation 출력의 원문 제외 확인 |
| 화면 | Microsoft 문서의 공식 화면 3개, Notebook 결과 1개, 실제 Langfuse 감사 화면 1개. 화면 범위와 출처는 [자료 출처](lecture/assets/SOURCES.md) 참조 |
| 강의안 | 56장, 1500/1024/768/390px에서 넘침 검사. 로컬 파일과 HTTP 환경에서 전체화면, 현재·다음 미리보기, 장표 동기화, 글자 크기, 너비 조절과 설정 유지 확인 |
| PDF | 56쪽 제목과 장표 순서, 렌더, Azure 출처 링크와 마지막 과제 링크 확인 |
| 저장소 | 학생용 Notebook 실행 출력 제거. 실습 보고서·환경 설정과 QA 결과는 Git 제외 |

클라우드 오류는 공식 문서의 응답 구조를 로컬에서 재생한 결과입니다. 실제 Azure/OpenAI 배포에서의 제한량·응답 속도·차단 품질은 사용 엔드포인트와 정책 설정에 맞춰 별도로 평가합니다. Ollama 답변의 형식·출처 검사를 코드에서 수행하고, 기준일과 조건의 정확성은 공개 교환 규정과 비교하는 실습으로 다룹니다.

## 재생성

```sh
python scripts/build_week13_notebooks.py
python scripts/build_week13_html.py
node scripts/verify_week13_browser.mjs
```

마지막 명령은 저장소 `scripts/node_modules`의 Playwright와 Chrome을 사용합니다. 사용 절차는 [VS Code 안내](lab/README.md)에 정리했습니다.
