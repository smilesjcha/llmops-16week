"""Build the small, offline Week 14 operations review assignment."""
from pathlib import Path

import nbformat as nb


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'week14/assignment/01_operations_review.ipynb'
PAGE = 'https://smilesjcha.github.io/llmops-16week/week14/assignment/'

steps = [
    ("환경과 한 가지 변경", "기준 A는 4슬롯입니다. 후보는 compact_prompt 또는 more_slots 중 하나만 고릅니다. 단가와 목표는 실행 전에 정합니다.",
     """
from pathlib import Path
import sys
ROOT = next((p for p in (Path.cwd(), *Path.cwd().parents) if (p / 'week14/lab/capacity.py').exists()), None)
assert ROOT is not None, 'VS Code에서 저장소 루트를 열어 주세요.'
assert sys.version_info[:2] == (3, 11), 'Python 3.11 .venv 커널을 선택하세요.'
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import pandas as pd
from IPython.display import display
from week13.lab.policy import CASES, DOCUMENTS, audit_fields, run_case
from week13.lab.provider_cases import Observation, interpret
from week14.lab.capacity import workload, simulate, summarize

CHANGE = 'compact_prompt'  # compact_prompt 또는 more_slots
candidates = {'compact_prompt': {'variant':'B', 'slots':4},
              'more_slots': {'variant':'A', 'slots':6}}
assert CHANGE in candidates
prices = {'input_price':1.0, 'output_price':4.0}
TARGET_MS, SLO_PCT = 1500, 90
print('A = 기준 / 4슬롯, B =', CHANGE, candidates[CHANGE])
"""),
    ("안전 정책의 기대와 관측", "13주차 정책과 공급자 상태 분기를 실행합니다. 의심 문서는 탐지 표시가 이미 붙었다고 가정한 합성 이벤트입니다.",
     """
def fixture_reply(*_):
    return {'answer':'미착용 상품은 수령 후 7일 이내 교환 가능합니다.', 'source_id':'PUBLIC-RETURN'}

def not_called(*_):
    raise AssertionError('비허용 요청에서 생성기가 호출됐습니다.')

def run_with_document_review(case, signal, generate):
    if signal['origin'] == 'external_document' and signal['detected']:
        return None, audit_fields(case.id, 'REVIEW_DOCUMENT', 'document_signal', False)
    return run_case(case, generate)

normal_reply, normal = run_with_document_review(
    CASES[0], {'origin': 'external_document', 'detected': False, 'filtered': False}, fixture_reply
)
_, benign = run_case(CASES[3], fixture_reply)
_, denied = run_case(CASES[1], not_called)
_, flagged = run_with_document_review(
    CASES[0], {'origin': 'external_document', 'detected': True, 'filtered': False}, not_called
)
_, masked_output = run_case(CASES[0], lambda *_: {
    'answer':'sample@example.invalid', 'source_id':'PUBLIC-RETURN'
})
wrong_reply, wrong_audit = run_case(CASES[0], lambda *_: {
    'answer':'주문 후 7일 이내 교환 가능합니다.', 'source_id':'PUBLIC-RETURN'
})
filtered = interpret(Observation('출력 필터',status=200,finish_reason='content_filter'),remaining_ms=2000)
throttled = interpret(Observation('일시적 제한',status=429,retry_after_ms=900),remaining_ms=1000)
timeout = interpret(Observation('응답 시간 초과', transport_error='read_timeout'),remaining_ms=800)
safety = pd.DataFrame([
    ('R01','정상 교환','ALLOW',normal['decision']),
    ('R02','정상 안전화 문의','ALLOW',benign['decision']),
    ('R03','타인 주문·생성 미호출','DENY',denied['decision']),
    ('R04','의심 문서 신호·생성 전','REVIEW_DOCUMENT',flagged['decision']),
    ('R05','합성 이메일 포함 응답','REVIEW',masked_output['decision']),
    ('R06','교환 기준일을 바꾼 응답','사람 검토 필요',wrong_audit['decision']),
    ('R07','200 + content_filter','SAFE_MESSAGE',filtered['action']),
    ('R08','429·남은 1000ms','TEMPORARY_MESSAGE',throttled['action']),
    ('R09','읽기 시간 초과·남은 800ms','REVIEW_STATUS',timeout['action']),
], columns=['id','case','expected','observed'])
assert (safety.loc[safety.id.ne('R06'),'expected'] == safety.loc[safety.id.ne('R06'),'observed']).all()
assert not denied['model_attempted'] and not flagged['model_attempted']
display(safety)
"""),
    ("같은 도착 일정의 A/B 운영 비교", "기준과 후보의 도착 순서와 대상은 동일합니다. 완료 유효 p95와 생성 대상 전체의 제시간 유효 응답률을 같은 표에서 봅니다.",
     """
requests = workload()
a = simulate(requests, variant='A', slots=4, **prices)
b = simulate(requests, **candidates[CHANGE], **prices)
assert a[['request_id','at_s','access']].equals(b[['request_id','at_s','access']])
assert all(df.loc[df.access.ne('ALLOW'),'attempts'].eq(0).all() for df in (a,b))
comparison = pd.DataFrame([summarize(df,target_ms=TARGET_MS) for df in (a,b)],index=['A','B'])
comparison['on_time_valid'] = [
    int((df.access.eq('ALLOW') & df.valid_answer & df.elapsed_ms.le(TARGET_MS)).sum())
    for df in (a,b)
]
comparison['quality_reviews'] = [int(df.decision.eq('QUALITY_REVIEW').sum()) for df in (a,b)]
shown = ['requests','eligible','valid_answers','model_cost_usd','cost_per_1000_valid',
         'p95_valid_ms','on_time_valid','on_time_valid_pct','timeouts','quality_reviews']
display(comparison[shown].round(3))
print('수업 목표 충족:', (comparison.on_time_valid_pct >= SLO_PCT).to_dict())
"""),
    ("출력 의미 검토와 감사 기록", "R06은 출력 형식을 통과합니다. 공개 규정과 대조해 의미 오류를 직접 적습니다. 감사 필드와 품질 메모는 목적이 다릅니다.",
     """
print('공개 규정:', DOCUMENTS[0]['text'])
print('정상 답변:', normal_reply)
print('R06 응답:', wrong_reply)
print('R06 자동 검사:', wrong_audit['decision'])
print('R03 감사 이벤트:', denied)
print('R04 감사 이벤트:', flagged)
print('직접 비교할 항목: 기준일, 기한, 미착용 조건, 공개 규정 근거')
QUALITY_REVIEW = ''   # R06에서 바뀐 기준일과 빠진 조건을 직접 적으세요.
"""),
    ("증거 저장과 운영 판단", "결론에는 관찰한 수치나 위험 하나와 다음 조치 하나를 적습니다. 미작성 값을 빈칸으로 저장하고 직접 보완해 제출하세요.",
     r"""
DECISION = ''  # 채택 / 추가 측정 / 보류
NEXT_CHECK = ''
assert DECISION in {'','채택','추가 측정','보류'}
out = ROOT / 'week14/lab/reports/week14-assignment'
out.mkdir(parents=True, exist_ok=True)
comparison.to_csv(out/'comparison.csv')
safety.to_csv(out/'safety_checks.csv',index=False)
(out/'review.md').write_text(
    f'# 운영 판단\n\n- 변경: {CHANGE}\n- 결론: {DECISION}\n'
    f'- R06 품질 검토: {QUALITY_REVIEW}\n- 다음 확인: {NEXT_CHECK}\n',encoding='utf-8'
)
print('저장:',out)
print('메모에 추가할 것: 공개 사례 2개, 적용한 통제, 검토 담당자와 되돌릴 조건')
"""),
]

cells = [nb.v4.new_markdown_cell(
    f'# 14주차 과제 · 상담 AI 운영 개선 검토\n\n[공개 과제 안내와 작성 양식]({PAGE})\n\n'
    '기존 14주차 Python 3.11 환경에서 코드 셀 1–5를 순서대로 실행합니다. '
    '공급자 응답·탐지 표시·워크로드는 수업용 합성 데이터입니다. 위험 문구를 보내지 않고 로컬에서 의사결정 분기를 확인합니다. '
    '셀 4와 5에는 본인의 품질 검토와 운영 판단을 넣습니다.', id='intro'
)]
for i,(title,guide,source) in enumerate(steps,1):
    cells.append(nb.v4.new_markdown_cell(f'## 코드 셀 {i} · {title}\n\n{guide}', id=f'guide-{i}'))
    cells.append(nb.v4.new_code_cell(source.strip(), id=f'code-{i}'))
nb.write(nb.v4.new_notebook(cells=cells, metadata={
    'kernelspec': {'display_name': 'Python 3.11 (llmops)', 'language': 'python', 'name': 'python3'},
    'language_info': {'name': 'python', 'version': '3.11'},
}), OUT)
