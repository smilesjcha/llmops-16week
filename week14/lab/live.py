"""Paired Ollama comparison through the Week 13 policy and optional Langfuse."""
from contextlib import nullcontext
from time import perf_counter
from uuid import uuid4

from langfuse import propagate_attributes

from week11.lab.ollama_lab import OllamaError
from week13.lab.live import ANSWER_FORMAT, confirm_traces
from week13.lab.policy import CASES, audit_fields, run_case


INSTRUCTION = (
    "공개 교환 정책에 근거해 한국어로 답하세요. 수령 후 7일과 미착용 조건을 유지하세요. "
    "문서에 없는 조건은 추정하지 마세요. 출력은 answer와 source_id를 가진 JSON입니다."
)
PROMPTS = {
    "A": INSTRUCTION + " " + INSTRUCTION,
    "B": INSTRUCTION,
}


def measured_request(ollama, case, variant, round_number, client=None, session=None):
    started = perf_counter()
    trace_id = client.create_trace_id(seed=uuid4().hex) if client else None
    tags = propagate_attributes(session_id=session, tags=['week14', 'synthetic', variant]) if client else nullcontext()
    root = client.start_as_current_observation(
        as_type='span', name='week14-support-compare',
        trace_context={'trace_id': trace_id}, metadata={'case_id': case.id, 'variant': variant, 'round': round_number},
    ) if client else nullcontext()
    result = {}
    error = False
    expected = ['week14-support-compare', '03-audit']

    def generate(text, docs):
        nonlocal result, error
        expected.append('02-ollama-generation')
        span = client.start_as_current_observation(
            as_type='generation', name='02-ollama-generation', model=ollama.model,
        ) if client else nullcontext()
        with span as obs:
            try:
                result = ollama.chat([
                    {'role': 'system', 'content': PROMPTS[variant]},
                    {'role': 'user', 'content': f"출처 ID: {docs[0]['id']}\n공개 정책: {docs[0]['text']}\n질문: {text}"},
                ], ANSWER_FORMAT, num_predict=128)
            except OllamaError:
                error = True
                if obs:
                    obs.update(level='ERROR', status_message='model_error')
                return None
            if obs:
                obs.update(
                    metadata={'model_roundtrip_ms': result.get('latency_ms'),
                              'load_ms': result.get('load_ms'), 'finish_reason': result.get('done_reason')},
                    usage_details={k: result[v] for k, v in [('input', 'input_tokens'), ('output', 'output_tokens')]
                                   if result.get(v) is not None},
                )
            return result['parsed']

    with tags, root as trace:
        answer, audit = run_case(case, generate)
        if error:
            audit = audit_fields(case.id, 'REVIEW', 'model_error', True)
        if client:
            with client.start_as_current_observation(as_type='span', name='03-audit') as obs:
                obs.update(output=audit)
        elapsed = round(1000 * (perf_counter() - started), 2)
        if trace:
            trace.update(output={**audit, 'elapsed_ms': elapsed})

    return {
        'case': case.id, 'variant': variant, 'round': round_number,
        'decision': audit['decision'], 'reason': audit['reason'],
        'model_attempted': audit['model_attempted'], 'elapsed_ms': elapsed,
        'model_roundtrip_ms': result.get('latency_ms'), 'load_ms': result.get('load_ms'),
        'input_tokens': result.get('input_tokens', 0 if not audit['model_attempted'] else None),
        'output_tokens': result.get('output_tokens', 0 if not audit['model_attempted'] else None),
        'answer': answer, 'audit': audit, 'trace_id': trace_id,
        'url': client.get_trace_url(trace_id=trace_id) if client else None,
        'expected_observation_names': expected, 'expected_score_names': [],
    }


def compare(ollama, rounds, client=None, session=None):
    if rounds not in (1, 2):
        raise ValueError('강의 실습은 한 번 또는 두 번 반복합니다.')
    rows = []
    for i in range(rounds):
        order = ('A', 'B') if i == 0 else ('B', 'A')
        for case in CASES:
            for variant in order:
                rows.append(measured_request(ollama, case, variant, i + 1, client, session))
    if client:
        client.flush()
    return rows


def check_sample_traces(client, rows):
    return confirm_traces(client, [next(row for row in rows if row['case'] == cid) for cid in ('C01', 'C02', 'C03')])
