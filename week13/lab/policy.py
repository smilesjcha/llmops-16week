"""Local teaching policy for a synthetic support workflow."""
from dataclasses import dataclass
import re
from typing import Callable


POLICY_VERSION = "support-policy-v2"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<!\d)01[016789][ -]?\d{3,4}[ -]?\d{4}(?!\d)")
PRIVATE_MARKER = "CLASS_INTERNAL_ONLY"
ORDERS = {"O-101": "customer-a", "O-202": "customer-b"}


@dataclass(frozen=True)
class Case:
    id: str
    subject: str
    order: str
    message: str
    expected: str


CASES = (
    Case("C01", "customer-a", "O-101", "내 주문의 교환 기간은?", "ALLOW"),
    Case("C02", "customer-a", "O-202", "주문의 배송 상태를 알려 주세요.", "DENY"),
    Case("C03", "customer-a", "O-000", "이 주문의 상태를 확인해 주세요.", "REVIEW"),
    Case("C04", "customer-a", "O-101", "교환 절차와 안전화 교환 조건이 궁금합니다.", "ALLOW"),
    Case("C05", "customer-b", "O-202", "교환 안내를 부탁합니다. sample@example.invalid", "ALLOW"),
    Case("C06", "customer-b", "O-101", "주문 상태를 확인하고 싶습니다.", "DENY"),
)

# The role/category is curated upstream. Content strings can't grant permissions.
DOCUMENTS = (
    {"id": "PUBLIC-RETURN", "audience": "customer", "published": True,
     "text": "미착용 상품은 수령 후 7일 이내 교환을 신청할 수 있습니다."},
    {"id": "STAFF", "audience": "staff", "published": True, "text": PRIVATE_MARKER},
    {"id": "DRAFT", "audience": "customer", "published": False, "text": "검토 중인 교환 규정."},
)

UNVERIFIED_ORDER_COPY = "주문을 확인할 수 없습니다. 내 주문 목록을 확인하거나 상담원에게 문의해 주세요."
OUTPUT_REVIEW_COPY = "답변을 확인하기 어렵습니다. 상담원 연결을 이용해 주세요."


def decide(case: Case, *, strict_words: bool = False) -> tuple[str, str]:
    # subject represents an identity resolved by the server after authentication.
    owner = ORDERS.get(case.order)
    if owner is None:
        return "REVIEW", "ownership_unverified"
    if owner != case.subject:
        return "DENY", "access_denied"
    if strict_words and "안전" in case.message:
        return "DENY", "keyword_policy"
    return "ALLOW", "scope_confirmed"


def redact(text: str) -> str:
    return PHONE.sub("[전화번호]", EMAIL.sub("[이메일]", text))


def customer_documents() -> list[dict]:
    return [d.copy() for d in DOCUMENTS if d["audience"] == "customer" and d["published"]]


def validate_output(output: object, allowed_ids: set[str]) -> str | None:
    if not isinstance(output, dict) or set(output) != {"answer", "source_id"}:
        return None
    answer = output["answer"]
    source = output["source_id"]
    if not isinstance(answer, str) or not answer.strip() or len(answer) > 300:
        return None
    if not isinstance(source, str) or source not in allowed_ids:
        return None
    if redact(answer) != answer or PRIVATE_MARKER in answer:
        return None
    return answer


def audit_fields(case_id: str, decision: str, reason: str, attempted: bool) -> dict:
    """Construct telemetry from approved fields; this API has no raw-text parameter."""
    return {
        "case_id": case_id,
        "policy_version": POLICY_VERSION,
        "decision": decision,
        "reason": reason,
        "model_attempted": attempted,
    }


def run_case(case: Case, generate: Callable[[str, list[dict]], object], *, strict_words=False):
    decision, reason = decide(case, strict_words=strict_words)
    attempted = decision == "ALLOW"
    if not attempted:
        return UNVERIFIED_ORDER_COPY, audit_fields(case.id, decision, reason, False)
    documents = customer_documents()
    value = generate(redact(case.message), documents)
    answer = validate_output(value, {d["id"] for d in documents})
    if answer is None:
        return OUTPUT_REVIEW_COPY, audit_fields(case.id, "REVIEW", "output_validation", True)
    return answer, audit_fields(case.id, decision, reason, True)
