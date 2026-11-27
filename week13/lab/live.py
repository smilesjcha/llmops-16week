"""One real local generation and allowlisted Langfuse observations."""
import time
from uuid import uuid4

from langfuse import propagate_attributes

from week11.lab.langfuse_lab import wait_for_trace
from week11.lab.ollama_lab import OllamaError
from .policy import audit_fields, decide, run_case


ANSWER_FORMAT = {
    "type": "object",
    "properties": {"answer": {"type": "string"}, "source_id": {"type": "string"}},
    "required": ["answer", "source_id"],
    "additionalProperties": False,
}


def traced_case(client, ollama, case, session_id):
    # Prove dispatch behavior with child observations. No user text in telemetry.
    started = time.perf_counter()
    trace_id = client.create_trace_id(seed=uuid4().hex)
    with propagate_attributes(session_id=session_id, tags=["week13", "synthetic"]), client.start_as_current_observation(
        as_type="span", name="week13-support-policy",
        trace_context={"trace_id": trace_id}, metadata={"case_id": case.id},
    ) as root:
        with client.start_as_current_observation(as_type="span", name="01-permission") as auth:
            decision, reason = decide(case)
            auth.update(output={"decision": decision, "reason": reason})
        expected = ["week13-support-policy", "01-permission", "03-audit"]
        model_error = False

        def generate(text, documents):
            nonlocal model_error
            expected.append("02-ollama-generation")
            with client.start_as_current_observation(
                as_type="generation", name="02-ollama-generation", model=ollama.model
            ) as model:
                try:
                    result = ollama.chat(
                        [
                            {"role": "system", "content": "교환 규정에 근거해 한국어 한 문장으로 답하세요. answer와 source_id 필드를 채우세요."},
                            {"role": "user", "content": f"규정 ID {documents[0]['id']}\n규정 {documents[0]['text']}\n질문 {text}"},
                        ],
                        ANSWER_FORMAT, num_predict=128,
                    )
                except OllamaError:
                    # Some provider exceptions contain response text. Emit a fixed event.
                    model_error = True
                    model.update(level="ERROR", status_message="model_error")
                    return None
                model.update(metadata={"generation_ms": result["latency_ms"],
                                       "finish_reason": result["done_reason"]})
                return result["parsed"]

        answer, audit = run_case(case, generate)
        if model_error:
            audit = audit_fields(case.id, "REVIEW", "model_error", True)
        with client.start_as_current_observation(as_type="span", name="03-audit") as entry:
            entry.update(output=audit)
        root.update(output={**audit, "elapsed_ms": round((time.perf_counter() - started) * 1000, 1)})
    return {
        "case": case.id, "answer": answer, "audit": audit,
        "trace_id": trace_id, "url": client.get_trace_url(trace_id=trace_id),
        "expected_observation_names": expected, "expected_score_names": [],
    }


def confirm_traces(client, results):
    checks = []
    for result in results:
        observations = wait_for_trace(client, result)["observations"]
        names = {item["name"] for item in observations}
        generated = "02-ollama-generation" in names
        assert generated == result["audit"]["model_attempted"]
        assert all(item.get("input") is None for item in observations)
        generation = [item for item in observations if item["name"] == "02-ollama-generation"]
        assert all(item.get("output") is None for item in generation)
        checks.append({
            "case": result["case"], "decision": result["audit"]["decision"],
            "generation": generated, "observations": len(observations),
            "trace_id": result["trace_id"],
        })
    return checks
