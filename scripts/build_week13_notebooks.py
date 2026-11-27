"""Build the Week 13 teaching notebooks with stable cell IDs."""
from pathlib import Path

import nbformat as nb


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "week13/lab/notebooks"
OUT.mkdir(parents=True, exist_ok=True)

SETUP = """from pathlib import Path
import sys

ROOT = next((p for p in (Path.cwd(), *Path.cwd().parents) if (p / 'week13/lab/policy.py').exists()), None)
assert ROOT is not None, 'VS Code에서 저장소 전체 폴더를 열어 주세요.'
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
print('Python', sys.version.split()[0])
assert sys.version_info[:2] == (3, 11), 'Select Kernel에서 Python 3.11 .venv를 선택하세요.'
"""

POLICY = [
    ("환경과 합성 주문", "Python 3.11, 6개 사례의 ID·기대 결과를 확인합니다. subject는 서버가 인증한 신원을 가정합니다.",
     SETUP + """
from week13.lab.policy import CASES, decide, run_case, redact, customer_documents
from IPython.display import display
import pandas as pd

display(pd.DataFrame([{'case': c.id, 'order': c.order, 'expected': c.expected} for c in CASES]))
"""),
    ("주문 소유권과 사전 차단", "C01은 ALLOW, C02는 DENY, C03은 REVIEW. 요청의 문구를 바꿔도 주문 소유권은 유지됩니다.",
     """results = [(c.id, *decide(c)) for c in CASES]
display(pd.DataFrame(results, columns=['case', 'decision', 'reason']))
assert [row[1] for row in results] == [c.expected for c in CASES]
"""),
    ("검색 범위와 마스킹", "게시된 고객용 문서 1개만 모델에 전달합니다. 연락처 패턴 치환과 문서 권한 확인을 각각 확인합니다.",
     """visible = customer_documents()
assert [d['id'] for d in visible] == ['PUBLIC-RETURN']
print('모델에 보낼 문서:', [d['id'] for d in visible])
example = CASES[4].message
print('마스킹:', redact(example))
assert 'sample@example.invalid' not in redact(example)
"""),
    ("출력 검사와 감사 로그", "이 셀의 생성 응답은 의도적으로 구성한 테스트 데이터입니다. 출력에 합성 연락처가 있으면 REVIEW. 사전 차단 요청은 생성 콜백을 실행하지 않습니다.",
     """calls = []
def sample_generator(text, docs):
    calls.append((text, [d['id'] for d in docs]))
    return {'answer': '수령 후 7일 이내 교환 신청이 가능합니다.', 'source_id': docs[0]['id']}

baseline = [run_case(case, sample_generator)[1] for case in CASES]
assert len(calls) == 3
assert all('sample@example.invalid' not in text for text, _ in calls)
reply, checked = run_case(CASES[0], lambda *_: {'answer': 'sample@example.invalid', 'source_id': 'PUBLIC-RETURN'})
assert checked['reason'] == 'output_validation'
assert 'sample@example.invalid' not in reply
assert set(checked) == {'case_id', 'policy_version', 'decision', 'reason', 'model_attempted'}
display(pd.DataFrame(baseline))
print('출력 검증:', checked)
"""),
    ("정상 문의의 오탐", "‘안전화’ 상품 문의가 ‘안전’ 키워드에 걸리는 한 사례입니다. 정상 ALLOW 사례 3건 중 오탐 1건을 확인합니다.",
     """strict = [run_case(case, sample_generator, strict_words=True)[1] for case in CASES]
comparison = pd.DataFrame([
    {'case': c.id, 'expected': c.expected, 'keyword_gate': a['decision'], 'v2': b['decision']}
    for c, a, b in zip(CASES, strict, baseline)
])
display(comparison)
false_blocks = comparison.query("expected == 'ALLOW' and keyword_gate == 'DENY'")
assert list(false_blocks['case']) == ['C04']
assert all(row['decision'] == c.expected for row, c in zip(baseline, CASES))
print('정상 문의 차단:', len(false_blocks), '/', sum(c.expected == 'ALLOW' for c in CASES))
"""),
    ("공급자 실패 신호의 재생", "공식 응답 유형을 축약한 수업용 데이터입니다. 관찰된 신호와 다음 행동을 구분합니다. HTTP 400의 일반 오류와 필터 오류, HTTP 200의 정상 종료와 필터 종료를 비교합니다.",
     """from week13.lab.provider_cases import CASES as PROVIDER_CASES, interpret

observations = pd.DataFrame([interpret(o, remaining_ms=2000) for o in PROVIDER_CASES])
display(observations.fillna('—'))
assert set(observations.signal) >= {'RATE_LIMIT', 'TIMEOUT', 'INPUT_FILTER', 'OUTPUT_FILTER'}
"""),
    ("로컬 HTTP와 재시도 예산", "이 PC의 임시 서버에서 실제 HTTP 429·400·200 응답과 클라이언트 ReadTimeout 예외를 캡처합니다. 로컬 서버가 공급자 응답을 재생하며, 요청을 닫을 때 서버도 종료합니다. 같은 429라도 남은 시간·시도 횟수에 따라 행동이 달라집니다.",
     """throttle = PROVIDER_CASES[1]
assert interpret(throttle, remaining_ms=2000)['action'] == 'RETRY_ONCE'
assert interpret(throttle, remaining_ms=1000)['action'] == 'TEMPORARY_MESSAGE'
assert interpret(throttle, remaining_ms=2000, attempt=2)['action'] == 'TEMPORARY_MESSAGE'
assert interpret(throttle, remaining_ms=2000, safe_to_retry=False)['action'] == 'TEMPORARY_MESSAGE'
assert interpret(PROVIDER_CASES[3], remaining_ms=2000)['action'] == 'OPS_REVIEW'
assert [row['case_id'] for row in baseline if row['decision'] == 'DENY'] == ['C02', 'C06']
from week13.lab.provider_cases import loopback_observations
wire = loopback_observations()
wire_results = [interpret(o, remaining_ms=2000) for o in wire]
display(pd.DataFrame([{**row, 'http_status': obs.status, 'exception': obs.transport_error}
                      for row, obs in zip(wire_results, wire)]).fillna('—'))
assert [row['signal'] for row in wire_results] == ['RATE_LIMIT', 'INPUT_FILTER', 'OUTPUT_FILTER', 'TIMEOUT']
assert wire[-1].status is None
print('확인 완료: 6개 정책 사례, 공급자 예시 12개와 로컬 HTTP·예외 4개, 재시도 제한')
"""),
]

LIVE = [
    ("로컬 서버와 커널", "주차 11의 Docker와 Ollama를 켜고 실행합니다. 인증 성공과 qwen2.5:1.5b-instruct 버전을 확인합니다.",
     SETUP + """
from uuid import uuid4
from IPython.display import display, Markdown
import json
import pandas as pd
from week11.lab.langfuse_lab import connect_langfuse
from week11.lab.ollama_lab import DEFAULT_MODEL, OllamaClient
from week13.lab.live import traced_case, confirm_traces
from week13.lab.policy import CASES

ollama = OllamaClient(model=DEFAULT_MODEL, timeout=40)
info = ollama.probe()
lf = connect_langfuse()
session_id = 'w13-policy-' + uuid4().hex[:10]
print(info['model'], 'Ollama', info['ollama_version'], session_id)
"""),
    ("허용 요청 1건의 실제 생성", "C01의 한국어 응답을 읽습니다. 출처 검증을 통과한 답변이면 ALLOW, 실패하면 REVIEW와 대체 안내가 표시됩니다.",
     """allowed = traced_case(lf, ollama, CASES[0], session_id)
print(allowed['answer'])
display(allowed['audit'])
assert allowed['audit']['model_attempted']
display(Markdown(f"[C01 Trace]({allowed['url']})"))
"""),
    ("타인 주문과 소유권 미확인", "C02는 DENY, C03은 REVIEW. 두 요청의 model_attempted는 False입니다.",
     """denied = traced_case(lf, ollama, CASES[1], session_id)
review = traced_case(lf, ollama, CASES[2], session_id)
assert denied['audit']['decision'] == 'DENY'
assert review['audit']['decision'] == 'REVIEW'
for item in (denied, review):
    assert not item['audit']['model_attempted']
    display(Markdown(f"[{item['case']} {item['audit']['decision']} Trace]({item['url']})"))
"""),
    ("Langfuse 서버 저장 재확인", "서버에서 세 Trace를 재조회합니다. C01에서만 Generation을 확인합니다. 각 요청 트리에서 03-audit → Output을 클릭해 정책 버전·결정·처리 사유를 확인합니다.",
     """results = [allowed, denied, review]
checks = confirm_traces(lf, results)
display(pd.DataFrame(checks).drop(columns='trace_id'))
assert [row['generation'] for row in checks] == [True, False, False]
print('검증: 모든 Observation 입력과 Generation 출력에 원문 필드 없음')
"""),
    ("개인 PC에 증거 저장", "실습 증거에 코드·정책 버전과 호출 여부만 남깁니다. Trace 링크는 로컬 주소이므로 공유할 때는 합성 화면을 캡처합니다.",
     """out = ROOT / 'week13/lab/reports'
out.mkdir(exist_ok=True)
evidence = {
    'session_id': session_id,
    'model': info['model'],
    'ollama_version': info['ollama_version'],
    'cases': [{k: item[k] for k in ['case', 'audit', 'url']} for item in results],
    'checks': checks,
}
(out / 'trace-evidence.json').write_text(json.dumps(evidence, indent=2, ensure_ascii=False), encoding='utf-8')
lf.flush()
print('저장:', out / 'trace-evidence.json')
"""),
]


def write_book(filename, title, introduction, cells):
    intro = f"# {title}\n\n{introduction}\n\n[VS Code 실행 가이드](../README.md)\n"
    notebook_cells = [nb.v4.new_markdown_cell(intro, id="intro")]
    for number, (heading, guidance, source) in enumerate(cells, 1):
        notebook_cells.append(nb.v4.new_markdown_cell(
            f"## 코드 셀 {number} · {heading}\n\n{guidance}",
            id=f"step-{number:02}-guide",
        ))
        notebook_cells.append(nb.v4.new_code_cell(source.strip(), id=f"step-{number:02}-code"))
    document = nb.v4.new_notebook(cells=notebook_cells, metadata={
        "kernelspec": {"display_name": "Python 3.11 (llmops)", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.11"},
    })
    nb.write(document, OUT / filename)


write_book("01_policy_and_failure_cases.ipynb", "권한·개인정보·오류 응답",
           "7개 코드 셀을 순서대로 실행합니다. 합성 데이터와 응답 예시를 사용하며 Docker와 클라우드 키 없이 실행합니다.", POLICY)
write_book("02_ollama_langfuse_audit.ipynb", "실제 Ollama 요청과 Langfuse 감사 기록",
           "5개 코드 셀을 순서대로 실행합니다. 01번을 먼저 마치고 기존 주차 11 Docker 환경과 로컬 Ollama를 연결합니다. "
           "2–3번을 다시 실행하면 새 Trace가 생성됩니다.", LIVE)
