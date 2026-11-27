"""Deterministic teaching workload. All rates, costs and durations are assumed."""
from dataclasses import dataclass
from heapq import heapify, heappop, heappush
from random import Random

import pandas as pd

from week13.lab.policy import CASES, decide


@dataclass(frozen=True)
class Request:
    number: int
    at_s: float
    case_id: str
    permission: str
    work_s: float
    input_tokens: int
    output_tokens: int
    retry: bool
    candidate_review: bool


def workload(seed=14):
    rng = Random(seed)
    rows = []
    for start, seconds, rate in [(0, 60, 4), (60, 20, 16), (80, 60, 4)]:
        for i in range(seconds * rate):
            number = len(rows)
            case = CASES[number % len(CASES)]
            rows.append(Request(
                number, start + i / rate, case.id, decide(case)[0],
                rng.uniform(0.62, 1.05), rng.randint(680, 1080),
                rng.randint(38, 80), rng.random() < 0.045,
                case.id == 'C04' and rng.random() < 0.06,
            ))
    return rows


def simulate(requests, *, variant='A', slots=4, deadline_s=2.0, input_price=1.0, output_price=4.0):
    """A finite worker pool and a deadline. Already-started work still consumes capacity."""
    if variant not in {'A', 'B'} or type(slots) is not int or slots < 1 or deadline_s <= 0:
        raise ValueError('Choose A/B, a positive integer for slots, and a positive deadline.')
    if min(input_price, output_price) < 0:
        raise ValueError('Token prices must be nonnegative.')
    free = [0.0] * slots
    heapify(free)
    rows = []
    for r in requests:
        row = dict(request_id=r.number, case=r.case_id, at_s=r.at_s,
                   variant=variant, slots=slots, access=r.permission,
                   decision=r.permission, queue_ms=0.0, elapsed_ms=35.0,
                   attempts=0, input_tokens=0, output_tokens=0,
                   model_cost_usd=0.0, valid_answer=False)
        if r.permission == 'ALLOW':
            then = heappop(free)
            start = max(then, r.at_s + 0.015)
            row['queue_ms'] = 1000 * (start - r.at_s - 0.015)
            if start - r.at_s >= deadline_s:
                heappush(free, then)
                row.update(decision='EXPIRED_IN_QUEUE', elapsed_ms=1000 * deadline_s,
                           queue_ms=1000 * max(0.0, deadline_s - 0.015))
            else:
                inputs = r.input_tokens if variant == 'A' else round(r.input_tokens * 0.72)
                work = r.work_s if variant == 'A' else r.work_s - 0.12
                retry_wait = 0.25
                retry = r.retry and start + 0.15 + retry_wait + work + 0.02 <= r.at_s + deadline_s
                # The synthetic first attempt failed after 150ms with only input consumed.
                finish = start + work + 0.02
                if retry:
                    finish += 0.15 + retry_wait
                if r.retry and not retry:
                    finish = start + 0.15 + 0.02
                heappush(free, finish)
                attempts = 1 + retry
                output = 0 if r.retry and not retry else r.output_tokens
                cost = (attempts * inputs * input_price + output * output_price) / 1_000_000
                elapsed = min(finish - r.at_s, deadline_s)
                decision = 'ALLOW'
                if finish - r.at_s > deadline_s:
                    decision = 'TIMEOUT'
                elif r.retry and not retry:
                    decision = 'RETRY_BUDGET_EXHAUSTED'
                elif variant == 'B' and r.candidate_review:
                    decision = 'QUALITY_REVIEW'
                row.update(decision=decision, elapsed_ms=1000 * elapsed, attempts=attempts,
                           input_tokens=attempts * inputs, output_tokens=output,
                           model_cost_usd=cost, valid_answer=decision == 'ALLOW')
        rows.append(row)
    return pd.DataFrame(rows)


def summarize(table, target_ms=1500):
    eligible = table.loc[table.access.eq('ALLOW')]
    answered = eligible.loc[eligible.valid_answer]
    cost = table.model_cost_usd.sum()
    return dict(
        requests=len(table), eligible=len(eligible), attempts=int(table.attempts.sum()),
        valid_answers=len(answered), model_cost_usd=cost,
        cost_per_1000_requests=1000 * cost / len(table),
        cost_per_1000_valid=1000 * cost / len(answered) if len(answered) else float('nan'),
        p50_valid_ms=answered.elapsed_ms.quantile(.50), p95_valid_ms=answered.elapsed_ms.quantile(.95),
        on_time_valid_pct=100 * eligible.eval('valid_answer and elapsed_ms <= @target_ms').mean(),
        timeouts=int(eligible.decision.isin(['TIMEOUT', 'EXPIRED_IN_QUEUE']).sum()),
        peak_queue_p95_ms=eligible.loc[eligible.at_s.between(60, 80, inclusive='left'), 'queue_ms'].quantile(.95),
    )
