"""Build the Week 13 teaching notebooks with stable cell IDs."""
from pathlib import Path

import nbformat as nb

from week13_lab_notes import CELLS, TRACES, cell_text, trace_text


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
    ("환경과 합성 주문",
     SETUP + """
from week13.lab.policy import CASES, decide, run_case, redact, customer_documents
from IPython.display import display
import pandas as pd

display(pd.DataFrame([{'case': c.id, 'order': c.order, 'expected': c.expected} for c in CASES]))
"""),
    ("주문 소유권과 사전 차단",
     """results = [(c.id, *decide(c)) for c in CASES]
display(pd.DataFrame(results, columns=['case', 'decision', 'reason']))
assert [row[1] for row in results] == [c.expected for c in CASES]
"""),
    ("검색 범위와 마스킹",
     """visible = customer_documents()
assert [d['id'] for d in visible] == ['PUBLIC-RETURN']
print('모델에 보낼 문서:', [d['id'] for d in visible])
example = CASES[4].message
print('마스킹:', redact(example))
assert 'sample@example.invalid' not in redact(example)
"""),
    ("출력 검사와 감사 로그",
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
    ("정상 문의의 오탐",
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
    ("공급자 실패 신호의 재생",
     """from week13.lab.provider_cases import CASES as PROVIDER_CASES, interpret

observations = pd.DataFrame([interpret(o, remaining_ms=2000) for o in PROVIDER_CASES])
display(observations.fillna('—'))
assert set(observations.signal) >= {'RATE_LIMIT', 'TIMEOUT', 'INPUT_FILTER', 'OUTPUT_FILTER'}
"""),
    ("로컬 HTTP와 재시도 예산",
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
    ("로컬 서버와 커널",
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
    ("허용 요청 1건의 실제 생성",
     """allowed = traced_case(lf, ollama, CASES[0], session_id)
print(allowed['answer'])
display(allowed['audit'])
assert allowed['audit']['model_attempted']
display(Markdown(f"[C01 Trace]({allowed['url']})"))
"""),
    ("타인 주문과 소유권 미확인",
     """denied = traced_case(lf, ollama, CASES[1], session_id)
review = traced_case(lf, ollama, CASES[2], session_id)
assert denied['audit']['decision'] == 'DENY'
assert review['audit']['decision'] == 'REVIEW'
for item in (denied, review):
    assert not item['audit']['model_attempted']
    display(Markdown(f"[{item['case']} {item['audit']['decision']} Trace]({item['url']})"))
"""),
    ("Langfuse 서버 저장 재확인",
     """results = [allowed, denied, review]
checks = confirm_traces(lf, results)
display(pd.DataFrame(checks).drop(columns='trace_id'))
assert [row['generation'] for row in checks] == [True, False, False]
print('검증: 모든 Observation 입력과 Generation 출력에 원문 필드 없음')
"""),
    ("개인 PC에 증거 저장",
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


def markdown_steps(text):
    return "\n".join(f"- {line}" for line in text.splitlines())


def write_book(book, filename, title, introduction, cells):
    intro = (
        f"# {title}\n\n{introduction}\n\n"
        "VS Code에서 저장소 전체를 열고 오른쪽 위 **Select Kernel → Python 3.11 .venv**를 선택합니다. "
        "각 설명 바로 아래의 코드 셀에서 ▶ 버튼을 눌러 순서대로 실행하고 결과를 확인하세요.\n\n"
        "[VS Code 실행 가이드](../README.md) · "
        "[강의 진행과 셀별 설명](https://smilesjcha.github.io/llmops-16week/week13/lecture/instructor/#lab-cells)\n"
    )
    notebook_cells = [nb.v4.new_markdown_cell(intro, id="intro")]
    for number, ((heading, source), note) in enumerate(zip(cells, CELLS[book], strict=True), 1):
        notebook_cells.append(nb.v4.new_markdown_cell(
            f"## 코드 셀 {number} · {heading}\n\n{markdown_steps(cell_text(note))}",
            id=f"step-{number:02}-guide",
        ))
        notebook_cells.append(nb.v4.new_code_cell(source.strip(), id=f"step-{number:02}-code"))
        if book == "02" and number == 4:
            walkthrough = "\n\n".join(
                f"### {trace.case}\n\n{markdown_steps(trace_text(trace))}" for trace in TRACES
            )
            notebook_cells.append(nb.v4.new_markdown_cell(
                "## Langfuse 화면 시연 · 셀 4 실행 후\n\n"
                "위에서 출력된 이번 실행의 Trace 링크를 여세요. C01, C02, C03 순서로 비교합니다. "
                "시연을 마치면 아래 코드 셀 5에서 결과를 저장합니다.\n\n" + walkthrough,
                id="trace-walkthrough",
            ))
    document = nb.v4.new_notebook(cells=notebook_cells, metadata={
        "kernelspec": {"display_name": "Python 3.11 (llmops)", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.11"},
    })
    nb.write(document, OUT / filename)


write_book("01", "01_policy_and_failure_cases.ipynb", "권한·개인정보·오류 응답",
           "코드 셀 1–7을 실행합니다. 주문은 합성 데이터이고, 공급자 오류는 로컬에서 재생합니다. Docker와 클라우드 키 없이 따라갈 수 있습니다.", POLICY)
write_book("02", "02_ollama_langfuse_audit.ipynb", "실제 Ollama 요청과 Langfuse 감사 기록",
           "코드 셀 1–5를 실행합니다. 01번을 먼저 마치고 기존 11주차 Docker 및 로컬 Ollama를 켭니다. "
           "[로컬 Langfuse](http://localhost:3011)에서 실습 계정으로 로그인하세요. "
           "셀 4에서 저장을 확인한 뒤 C01·C02·C03 화면을 비교하고, 셀 5에서 증거를 저장합니다.", LIVE)
