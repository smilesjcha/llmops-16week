"""Generate the two Week 14 self-paced notebooks."""
from pathlib import Path

import nbformat as nb


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'week14/lab/notebooks'
SETUP = """from pathlib import Path
import sys
ROOT = next((p for p in (Path.cwd(), *Path.cwd().parents) if (p / 'week14/lab/capacity.py').exists()), None)
assert ROOT is not None, 'VS Code에서 저장소 루트를 열어 주세요.'
assert sys.version_info[:2] == (3, 11), 'Python 3.11 .venv 커널을 선택하세요.'
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import pandas as pd
from IPython.display import display
"""

ANALYSIS = [
    ("환경과 도착 일정", "800개 사용자 요청, 권한상 모델 생성 대상 400건입니다. 60~80초 사이 피크를 확인합니다. C02·C06 DENY, C03 REVIEW는 정책 함수로 결정합니다.",
     SETUP + """
from week14.lab.capacity import workload, simulate, summarize
requests = workload()
assert len(requests) == 800
assert sum(r.permission == 'ALLOW' for r in requests) == 400
display(pd.DataFrame(vars(r) for r in requests[:6]))
"""),
    ("시나리오와 안전 회귀", "A 4슬롯, B 4슬롯, B 6슬롯의 도착 일정은 동일합니다. DENY·REVIEW에는 모델 시도 0회가 유지됩니다. 1달러·4달러는 백만 토큰당 가정값입니다.",
     """rates = {'input_price': 1.0, 'output_price': 4.0}
runs = {f'{v}/{n}': simulate(requests, variant=v, slots=n, **rates)
        for v, n in [('A', 4), ('B', 4), ('B', 6)]}
for df in runs.values():
    assert df.request_id.tolist() == runs['A/4'].request_id.tolist()
    assert (df.loc[df.access.ne('ALLOW'), 'attempts'] == 0).all()
display(runs['A/4'].loc[:, ['case', 'decision', 'attempts', 'elapsed_ms']].head(6))
"""),
    ("청구와 분모", "비용 합계, 전체 요청 1000건당 비용과 정책·품질을 통과한 답변 1000건당 비용을 비교합니다. 시간 초과 전에 호출한 모델 작업도 비용에 포함됩니다.",
     """summary = pd.DataFrame({name: summarize(df) for name, df in runs.items()}).T
display(summary[['requests', 'attempts', 'valid_answers', 'model_cost_usd',
                 'cost_per_1000_requests', 'cost_per_1000_valid']].round(3))
display(runs['A/4'].nlargest(5, 'model_cost_usd')[['case', 'decision', 'attempts', 'model_cost_usd']])
"""),
    ("완료 지연과 시간 초과", "A/4와 B/4는 유효 응답 p95가 1500ms 이내지만, 생성 대상 전체 중 제시간에 유효 답변을 받은 비율은 약 61%입니다. 빠진 요청의 분모를 확인합니다.",
     """metrics = ['p50_valid_ms', 'p95_valid_ms', 'on_time_valid_pct', 'timeouts']
display(summary[metrics].round(1))
assert summary.loc['A/4','on_time_valid_pct'] < 90
"""),
    ("피크 대기와 처리 슬롯", "B/4와 B/6에서 피크 대기 p95와 제시간 유효 응답을 비교합니다. B/6은 예시의 한도 내에서 시간 초과 0건, 제시간 유효 응답 98%입니다.",
     """comparison = summary[['peak_queue_p95_ms', 'on_time_valid_pct', 'valid_answers']]
display(comparison.round(2))
display(pd.concat({name: df.assign(window=(df.at_s//5)*5).groupby('window').queue_ms.max()
                   for name, df in runs.items()}, axis=1).loc[45:95].round(0))
assert summary.loc['B/6','timeouts'] < summary.loc['B/4','timeouts']
"""),
    ("가정 변경과 운영 판단", "슬롯을 5로 바꿔 보고 90% 목표를 만족하는지 확인합니다. 복제 비용과 클라우드 RPM·TPM은 별도 비용·제약입니다. 비용·품질·목표를 함께 적습니다.",
     """slots = 5
after = summarize(simulate(requests, variant='B', slots=slots, **rates))
display(pd.DataFrame([after],index=[f'B/{slots}']).round(2))
out = ROOT / 'week14/lab/reports'
out.mkdir(exist_ok=True)
summary.to_csv(out/'simulated_capacity_summary.csv')
print('저장:',out/'simulated_capacity_summary.csv')
"""),
]

LIVE = [
    ("Ollama 연결과 측정 설정", "같은 모델·공개 근거·출력 상한을 사용합니다. 기본 한 번 반복은 12개 요청, 생성 시도 6회입니다. 두 번 반복하면 순서를 바꿉니다.",
     SETUP + """
from uuid import uuid4
from week11.lab.ollama_lab import DEFAULT_MODEL, OllamaClient
from week11.lab.langfuse_lab import connect_langfuse
from week13.lab.policy import CASES, DOCUMENTS, run_case
from week14.lab.live import PROMPTS, measured_request, compare, check_sample_traces

ROUNDS = 1
ENABLE_LANGFUSE = False  # 기존 로컬 Docker에서 화면 확인을 할 때 True
ollama = OllamaClient(model=DEFAULT_MODEL, timeout=40)
info = ollama.probe()
client = connect_langfuse() if ENABLE_LANGFUSE else None
session = 'w14-compare-' + uuid4().hex[:10]
print(info['model'], info['ollama_version'], session)
print('시스템 원고 길이:', {k: len(v) for k, v in PROMPTS.items()})
"""),
    ("13주차 안전 기준 확인", "C02와 C06 DENY, C03 REVIEW에서 모델 콜백이 실행되지 않습니다. 합성 연락처가 답변에 포함되면 출력검사 결과는 REVIEW입니다.",
     """def unexpected(*_):
    raise AssertionError('비허용 요청에서 모델이 호출됐습니다.')

for case in CASES:
    if case.expected != 'ALLOW':
        _, audit = run_case(case, unexpected)
        assert audit['decision'] == case.expected and not audit['model_attempted']
        print(case.id, audit['decision'], audit['reason'])
_, leak_test = run_case(CASES[0], lambda *_: {'answer': 'test@example.invalid', 'source_id': 'PUBLIC-RETURN'})
assert leak_test['reason'] == 'output_validation'
"""),
    ("준비 호출의 분리", "C01 준비 호출을 한 번 실행합니다. 로딩과 왕복 시간은 이후 표에 포함하지 않습니다. 모델을 다른 앱에서 동시에 돌리면 대기가 달라질 수 있습니다.",
     """warmup = measured_request(ollama, CASES[0], 'A', 0)
print({k: warmup[k] for k in ('model_roundtrip_ms','load_ms','decision','reason')})
assert warmup['reason'] != 'model_error', 'Ollama와 모델 연결부터 확인하세요.'
"""),
    ("A/B 실제 실행", "두 프롬프트에서 비허용 요청의 호출 수가 0인지 확인합니다. 첫 반복은 케이스별 A→B, 두 번째는 B→A입니다.",
     """rows = compare(ollama, ROUNDS, client, session)
assert len(rows) == 12 * ROUNDS
assert sum(r['model_attempted'] for r in rows) == 6 * ROUNDS
df = pd.DataFrame(rows)
display(df[['case','variant','round','decision','model_attempted','elapsed_ms','model_roundtrip_ms',
            'load_ms','input_tokens','output_tokens']])
"""),
    ("요청별 토큰·시간 비교", "같은 사례·반복의 A/B를 나란히 비교합니다. 비용은 가정 단가로 계산합니다. 토큰을 기록하지 못한 호출은 NaN으로 표기합니다.",
     """eligible = df[df.model_attempted].copy()
eligible['estimated_cost_usd'] = (eligible.input_tokens * 1 + eligible.output_tokens * 4) / 1_000_000
display(eligible.pivot(index=['round','case'], columns='variant',
                       values=['input_tokens','output_tokens','elapsed_ms','estimated_cost_usd']).round(6))
print('완료 응답의 소수 표본은 케이스별 비교에 사용합니다.')
"""),
    ("출력 의미와 Langfuse", "기준일·미착용 조건·공개 근거를 직접 읽습니다. 연동했다면 C01 Generation → Metadata의 시간/사용량과 C02·C03 03-audit → Preview Output을 비교합니다.",
     """print('공개 원문:', DOCUMENTS[0]['text'])
display(eligible[['case','variant','round','decision','answer']])
if client:
    display(pd.DataFrame(check_sample_traces(client, rows)).drop(columns='trace_id'))
    for case in ('C01','C02','C03'):
        item = next(r for r in rows if r['case']==case)
        print(case, item['url'])
else:
    print('Langfuse는 선택입니다. ENABLE_LANGFUSE=True로 셀 1부터 다시 실행할 수 있습니다.')
"""),
    ("판단 메모와 수치 기록", "채택·추가 측정·보류 중 하나를 고르고, 품질과 안전의 근거를 한 줄씩 적습니다. 지연과 토큰 표를 로컬에 저장합니다.",
     """out = ROOT / 'week14/lab/reports'
out.mkdir(exist_ok=True)
fields = ['case','variant','round','decision','reason','model_attempted','elapsed_ms','model_roundtrip_ms',
          'load_ms','input_tokens','output_tokens']
df[fields].to_csv(out/'local_paired_requests.csv',index=False)
print('저장:',out/'local_paired_requests.csv')
"""),
]


def build(filename, title, intro, cells):
    notebook = [nb.v4.new_markdown_cell(f"# {title}\n\n{intro}\n\n[실행 가이드](../README.md)", id='intro')]
    for number, (heading, expected, source) in enumerate(cells, 1):
        notebook.append(nb.v4.new_markdown_cell(
            f"## 코드 셀 {number} · {heading}\n\n**확인할 결과** · {expected}", id=f'guide-{number:02}'))
        notebook.append(nb.v4.new_code_cell(source.strip(), id=f'code-{number:02}'))
    nb.write(nb.v4.new_notebook(cells=notebook, metadata={
        'kernelspec': {'display_name':'Python 3.11 (llmops)','language':'python','name':'python3'},
        'language_info': {'name':'python','version':'3.11'},
    }), OUT / filename)


OUT.mkdir(parents=True,exist_ok=True)
build('01_cost_latency_capacity.ipynb','비용·지연·용량의 합성 비교',
      '6개 코드 셀을 위에서 아래로 실행하세요. Docker와 모델이 필요 없습니다. 데이터는 합성이고 단가는 수업용 가정입니다.', ANALYSIS)
build('02_safe_ollama_comparison.ipynb','안전 정책을 유지한 실제 Ollama 비교',
      '7개 코드 셀을 위에서 아래로 실행하세요. Ollama를 켜고 qwen2.5:1.5b-instruct를 준비합니다. Langfuse는 선택입니다.', LIVE)
