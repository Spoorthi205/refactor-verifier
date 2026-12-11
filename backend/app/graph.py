"""The LangGraph workflow: generate -> verify -> (retry | stop). One graph serves every mode."""
import operator
import time
from typing import Annotated, Callable, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.config import MAX_ATTEMPTS
from app.layers import FAILING, verify_candidate
from app.refactor_agent import refactor

SINGLE_ATTEMPT_MODES = ("baseline", "verify_only")  # these modes never retry


class State(TypedDict, total=False):
    """Data passed between nodes. Only `history` is appended to; the rest is overwritten."""
    original_code: str
    tests_code: str
    mode: str
    spec: dict  # sample extras; layers also cache generated supplementary tests here
    max_attempts: int
    attempt: int
    stage: str  # what the run is doing next; shown in the UI
    candidate: str
    feedback: str
    # operator.add tells LangGraph to concatenate lists instead of replacing them.
    history: Annotated[list, operator.add]
    input_tokens: int
    output_tokens: int
    verdict: str
    final_code: str


def generate_node(state: State) -> dict:
    """Ask the agent for a candidate (using the last failure as feedback on retries)."""
    result = refactor(state["original_code"], state.get("candidate"), state.get("feedback"))
    return {
        "candidate": result["candidate"],
        "attempt": state["attempt"] + 1,
        "stage": "verifying",
        "input_tokens": state["input_tokens"] + result["input_tokens"],
        "output_tokens": state["output_tokens"] + result["output_tokens"],
    }


def verify_node(state: State) -> dict:
    """Verify the candidate with the layers of the mode, then decide accept / retry / reject."""
    start = time.time()
    check = verify_candidate(state["original_code"], state["candidate"], state["tests_code"],
                             state["spec"], state["mode"])
    status = "passed" if check["passed"] else next(r["status"] for r in check["layers"] if r["status"] in FAILING)
    entry = {"attempt_no": state["attempt"], "candidate_code": state["candidate"], "status": status,
             "feedback": check["feedback"], "test_seconds": time.time() - start, "layers": check["layers"]}
    update = {"history": [entry], "feedback": check["feedback"], "stage": "generating"}
    if check["passed"]:
        # Baseline ran no checks, so it can only claim "unverified", never "accepted".
        update.update(verdict="unverified" if state["mode"] == "baseline" else "accepted",
                      final_code=state["candidate"], stage="analyzing")
    elif state["attempt"] >= state["max_attempts"]:
        # Out of attempts: keep the original, which is known to be safe.
        update.update(verdict="rejected", final_code=state["original_code"], stage="analyzing")
    return update


def route_after_verify(state: State) -> str:
    """Conditional edge: stop once a verdict exists, otherwise try again."""
    return END if state.get("verdict") else "generate"


def build_graph() -> CompiledStateGraph:
    """Wire the nodes together and compile."""
    graph = StateGraph(State)
    graph.add_node("generate", generate_node)
    graph.add_node("verify", verify_node)
    graph.add_edge(START, "generate")
    graph.add_edge("generate", "verify")
    graph.add_conditional_edges("verify", route_after_verify, {"generate": "generate", END: END})
    return graph.compile()


def run_refactor(original_code: str, tests_code: str, max_attempts: int = MAX_ATTEMPTS,
                 mode: str = "verify_retry", spec: dict | None = None,
                 progress: Callable[[dict], None] | None = None) -> dict:
    """Run the whole workflow and return the final state.

    `progress`, if given, is called with the full state after every step (used to update the database).
    """
    spec = {} if spec is None else spec
    initial = {
        "original_code": original_code, "tests_code": tests_code, "mode": mode, "spec": spec,
        "max_attempts": 1 if mode in SINGLE_ATTEMPT_MODES else max_attempts,
        "attempt": 0, "stage": "generating", "history": [], "input_tokens": 0, "output_tokens": 0,
    }
    final = initial
    for final in build_graph().stream(initial, stream_mode="values"):
        if progress:
            progress(final)
    # Tokens the verification layers spent (the supplementary-test LLM call) count towards the run.
    extra = spec.get("llm_tokens", {"input": 0, "output": 0})
    return {**final, "input_tokens": final["input_tokens"] + extra["input"],
            "output_tokens": final["output_tokens"] + extra["output"]}
