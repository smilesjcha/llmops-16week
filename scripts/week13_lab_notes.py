"""Shared cell instructions for the Week 13 notebooks and presenter notes."""
from dataclasses import dataclass


@dataclass(frozen=True)
class CellNote:
    slide: int
    expected: str
    teach: str


CELLS = {
    "01": (
        CellNote(41, "Python 3.11.x와 합성 주문 사례 6건. 표의 열은 case, order, expected입니다.",
                 "C01·C02·C03의 처리를 먼저 예상해 보게 하세요. subject는 서버가 인증한 사용자 신원을 가정합니다."),
        CellNote(41, "C01 ALLOW / scope_confirmed, C02 DENY / access_denied, C03 REVIEW / ownership_unverified.",
                 "C01은 본인 주문, C02는 타인 주문, C03은 확인할 수 없는 주문입니다. 서버가 확인한 신원과 주문 소유권을 근거로 처리합니다."),
        CellNote(42, "게시된 고객용 문서는 PUBLIC-RETURN 1개입니다. 합성 이메일은 [이메일]로 표시됩니다.",
                 "문서의 열람 권한은 무엇을 모델에 보낼지 결정합니다. 개인정보 마스킹은 문의에서 어떤 정보를 줄일지 결정합니다."),
        CellNote(42, "허용 사례 C01·C04·C05만 샘플 생성기를 호출합니다. 합성 이메일을 출력한 테스트는 REVIEW / output_validation입니다.",
                 "본인 주문의 답변이라도 출력에서 연락처가 발견되면 표시를 보류합니다. 기록에는 원문 대신 결정·사유·정책 버전·호출 여부를 남깁니다."),
        CellNote(43, "C04 ‘안전화 교환’만 과차단됩니다. 정상 문의 차단은 1 / 3이고, 타인 주문 C02·C06은 두 정책 모두 DENY입니다.",
                 "‘안전화’에 ‘안전’이 포함됐다는 이유로 정상 문의가 막혔습니다. 분모는 정상 문의 3건입니다. 오탐을 줄인 후에는 기존 차단도 다시 확인하세요."),
        CellNote(44, "합성 공급자 응답 12건의 signal과 action 표가 나옵니다. Azure 입력 차단은 400 + error.code=content_filter, 출력 차단은 200 + finish_reason=content_filter입니다.",
                 "400 일반 요청 오류는 요청 수정, 입력·출력 정책 차단은 안전 안내로 연결합니다. 429 일시 제한은 시간 예산을 보고, 사용 한도 소진은 운영 설정을 확인합니다."),
        CellNote(45, "로컬 응답은 /rate 429, /prompt 400, /output 200입니다. /slow는 read_timeout이고 HTTP 상태가 비어 있습니다.",
                 "900ms 대기 지시에 응답 여유 250ms를 더한 1,150ms가 수업용 경계입니다. 남은 2,000ms에는 재시도 후보, 1,000ms에는 임시 안내입니다. 이 셀의 RETRY_ONCE는 계획입니다."),
    ),
    "02": (
        CellNote(46, "Python 3.11.x, qwen2.5:1.5b-instruct, Ollama 버전, w13-policy-… 세션 ID가 출력됩니다.",
                 "이 세션의 사례 3건을 차례로 확인합니다. 로컬 Langfuse의 프로젝트 이름은 Week 11 Ollama이고 태그는 week13입니다."),
        CellNote(46, "C01 응답과 C01 Trace 링크가 나옵니다. model_attempted=True입니다. 정책과 형식 검사 결과에 따라 ALLOW 또는 REVIEW가 표시됩니다.",
                 "셀 출력에서 공개 규정의 ‘수령 후’와 ‘미착용’ 조건을 답변과 대조하세요. 이전 실행은 ‘주문 후 7일’로 바뀌고 미착용 조건이 빠졌습니다. 이번 실행의 문장을 읽고 판단합니다."),
        CellNote(47, "C02 DENY와 C03 REVIEW 링크가 나옵니다. 두 사례 모두 model_attempted=False입니다.",
                 "사유는 access_denied와 ownership_unverified입니다. 같은 공개 안내를 쓰면서 운영 기록에서 권한 불일치와 미확인을 구별합니다."),
        CellNote(47, "서버 표에 Trace 3건이 나옵니다. C01·C02·C03 순서로 generation은 True, False, False, observations는 4, 3, 3입니다.",
                 "Trace는 요청 전체, Observation은 그 안의 개별 작업, Generation은 모델 호출 기록입니다. 링크에 데이터가 아직 없으면 이 셀을 마친 뒤 같은 링크를 새로고침합니다."),
        CellNote(48, "week13/lab/reports/trace-evidence.json의 저장 경로가 출력됩니다.",
                 "이 파일에서 사례별 결정과 로컬 Trace 주소를 다시 확인할 수 있습니다. 셀 2–3 재실행은 새 Trace를 만듭니다. 화면 설명에는 이번 실행의 링크를 사용하세요."),
    ),
}


@dataclass(frozen=True)
class TraceNote:
    slide: int
    case: str
    path: str
    inspect: str
    teach: str


TRACES = (
    TraceNote(46, "C01 · 허용 주문",
              "셀 2의 C01 Trace → Tree → 02-ollama-generation → Metadata",
              "generation_ms와 finish_reason을 봅니다. 원문 질문과 답변은 Notebook 셀 2에서 확인합니다.",
              "어떤 작업이 모델 호출이고 얼마나 걸렸는지 먼저 짚으세요. 답변의 기준일과 미착용 조건은 Notebook으로 돌아가 공개 규정과 비교합니다."),
    TraceNote(48, "C02 · 타인 주문",
              "셀 3의 C02 DENY Trace → Tree → 01-permission → 03-audit → Preview의 Output",
              "생성 작업 없음. DENY, access_denied, support-policy-v2, model_attempted=false. Input은 비어 있습니다.",
              "서비스의 권한 검사가 생성 전에 요청을 막았습니다. 학생에게 어떤 정책이 왜 작동했는지 사유 코드로 설명해 보라고 하세요."),
    TraceNote(48, "C03 · 소유권 미확인",
              "셀 3의 C03 REVIEW Trace → Tree → 03-audit → Preview의 Output",
              "REVIEW, ownership_unverified, model_attempted=false를 C02 옆에 놓고 비교합니다.",
              "C02는 타인 주문, C03은 소유권 미확인입니다. 둘 다 생성 없이 끝나며, 운영자는 사유 코드를 보고 다음 조치를 판단합니다."),
)


def cell_title(book, number):
    return f"{book}번 · 코드 셀 {number}"


def cell_text(note):
    return f"확인 결과 · {note.expected}\n학생에게 설명 · {note.teach}"


def trace_text(note):
    return f"클릭 순서 · {note.path}\n확인 결과 · {note.inspect}\n학생에게 설명 · {note.teach}"


def lab_blocks(page):
    if page == 40:
        return [
            ("VS Code 준비", "저장소 전체 열기 → Notebook 오른쪽 위 Select Kernel → Python 3.11 .venv. 각 설명 아래의 코드 셀 ▶ 버튼으로 실행합니다."),
            ("실행 순서", "01번 1–7 → 02번 1–5 → Langfuse C01·C02·C03 비교. 02번 전에는 Docker·Ollama를 켜고 localhost:3011에서 로그인합니다."),
        ]
    blocks = [
        (cell_title(book, number), cell_text(note))
        for book, notes in CELLS.items()
        for number, note in enumerate(notes, 1)
        if note.slide == page
    ]
    traces = [(f"Langfuse · {note.case}", trace_text(note)) for note in TRACES if note.slide == page]
    return traces + blocks if page == 48 else blocks + traces
