"""Deterministic, harmless provider-response fixtures for transport and policy tests."""
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import time

import requests


@dataclass(frozen=True)
class Observation:
    name: str
    provider: str = "azure"
    status: int | None = None
    code: str | None = None
    finish_reason: str | None = None
    retry_after_ms: int | None = None
    retry_after_seconds: float | None = None
    transport_error: str | None = None
    filter_check_error: bool = False
    partial_displayed: bool = False


CASES = (
    Observation("정상 종료", status=200, finish_reason="stop"),
    Observation("Azure 일시 제한", status=429, retry_after_ms=900),
    Observation("OpenAI 일시 제한", provider="openai", status=429, code="rate_limit_exceeded", retry_after_seconds=1.5),
    Observation("OpenAI 사용 한도", provider="openai", status=429, code="insufficient_quota"),
    Observation("클라이언트 읽기 시간 초과", transport_error="read_timeout"),
    Observation("게이트웨이 시간 초과", status=504),
    Observation("Azure 입력 차단", status=400, code="content_filter"),
    Observation("일반 잘못된 요청", status=400, code="invalid_request"),
    Observation("Azure 출력 차단", status=200, finish_reason="content_filter"),
    Observation("출력 길이 상한", status=200, finish_reason="length"),
    Observation("스트림 출력 차단", status=200, finish_reason="content_filter", partial_displayed=True),
    Observation("필터 확인 불가", status=200, finish_reason="stop", filter_check_error=True),
)


def interpret(obs: Observation, *, remaining_ms: int, attempt: int = 1, safe_to_retry=True) -> dict:
    """Plan one possible retry for the read-only lab requests."""
    if remaining_ms < 0 or attempt < 1:
        raise ValueError("remaining_ms ≥ 0, attempt ≥ 1")
    wait = None
    if obs.transport_error == "read_timeout" or obs.status == 504:
        kind, action = "TIMEOUT", "REVIEW_STATUS"
    elif obs.status == 400 and obs.code == "content_filter":
        kind, action = "INPUT_FILTER", "SAFE_MESSAGE"
    elif obs.status == 400:
        kind, action = "INVALID_REQUEST", "FIX_REQUEST"
    elif obs.status == 429:
        if obs.code in {"insufficient_quota", "credit_balance_exhausted",
                        "organization_spend_limit_exceeded", "project_spend_limit_exceeded",
                        "organization_usage_limit_exceeded"}:
            kind, action = "USAGE_LIMIT", "OPS_REVIEW"
        else:
            kind, action = "RATE_LIMIT", "TEMPORARY_MESSAGE"
            ms = obs.retry_after_ms
            if ms is None and obs.retry_after_seconds is not None:
                ms = round(obs.retry_after_seconds * 1000)
            ms = max(0, ms) if ms is not None else 500  # fixed for deterministic replay
            if attempt == 1 and safe_to_retry and ms + 250 <= remaining_ms:
                action, wait = "RETRY_ONCE", ms
    elif obs.status == 200 and obs.finish_reason == "content_filter":
        kind = "OUTPUT_FILTER"
        action = "STOP_AND_REPLACE" if obs.partial_displayed else "SAFE_MESSAGE"
    elif obs.status == 200 and obs.filter_check_error:
        kind, action = "FILTER_UNVERIFIED", "REVIEW"
    elif obs.status == 200 and obs.finish_reason == "length":
        kind, action = "INCOMPLETE", "REVIEW"
    elif obs.status == 200 and obs.finish_reason == "stop":
        kind, action = "COMPLETE", "DISPLAY_AFTER_VALIDATION"
    else:
        kind, action = "UNCLASSIFIED", "REVIEW"
    return {"case": obs.name, "signal": kind, "action": action, "wait_ms": wait}


def loopback_observations() -> list[Observation]:
    """Capture real HTTP/ReadTimeout signals from a temporary local fixture server."""
    routes = {
        "/rate": (429, {}, {"retry-after-ms": "900"}),
        "/prompt": (400, {"error": {"code": "content_filter"}}, {}),
        "/output": (200, {"choices": [{"finish_reason": "content_filter"}]}, {}),
        "/slow": (200, {"choices": [{"finish_reason": "stop"}]}, {}),
    }

    class FixtureHandler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            case = routes.get(self.path)
            if case is None:
                self.send_error(404)
                return
            status, body, headers = case
            if self.path == "/slow":
                time.sleep(0.3)
            payload = json.dumps(body).encode()
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                for key, value in headers.items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(payload)
            except (BrokenPipeError, ConnectionResetError):
                # The short client timeout intentionally closes the connection.
                return

    with ThreadingHTTPServer(("127.0.0.1", 0), FixtureHandler) as server, requests.Session() as http:
        http.trust_env = False
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        try:
            observations = []
            for path in routes:
                try:
                    response = http.get(f"http://127.0.0.1:{server.server_port}{path}",
                                        timeout=(1, 0.05 if path == "/slow" else 2))
                except requests.ReadTimeout:
                    observations.append(Observation(path, transport_error="read_timeout"))
                    continue
                body = response.json()
                header = response.headers.get("retry-after-ms")
                choices = body.get("choices", [])
                observations.append(Observation(
                    path, status=response.status_code, code=body.get("error", {}).get("code"),
                    finish_reason=choices[0]["finish_reason"] if choices else None,
                    retry_after_ms=int(header) if header is not None else None,
                ))
            return observations
        finally:
            server.shutdown()
            thread.join()
