"""The four verification layers and the function that combines them according to the mode."""
import ast

from app.config import TEST_TIMEOUT_SECONDS
from app.llm import generate
from app.refactor_agent import extract_code
from app.tool_gateway import analyze_code, run_differential, run_tests
from app.verifier import make_feedback

MODES = ("baseline", "verify_only", "verify_retry", "full")
MAX_SUPPLEMENTARY = 10
FEEDBACK_LIMIT = 1500
FAILING = ("failed", "error", "timeout")
# Which layers each mode runs. Baseline runs none: it trusts the model.
LAYERS_BY_MODE = {
    "baseline": [],
    "verify_only": ["provided_tests"],
    "verify_retry": ["provided_tests"],
    "full": ["provided_tests", "supplementary_tests", "differential", "change_check"],
}

SUPPLEMENTARY_SYSTEM_PROMPT = (
    "You write pytest tests. Given a Python module, write extra tests that check its CURRENT behaviour "
    "on valid input types, including edge cases (empty input, negative numbers, None if the code explicitly "
    "handles None, and exceptions the code explicitly raises). Do NOT write pytest.raises(TypeError) tests "
    "for passing wrong argument types. Import with `from solution import ...`. Reply with ONE ```python code "
    "block and nothing else."
)


def _result(name: str, status: str, summary: str, details: str = "") -> dict:
    """The shape every layer returns. `details` is the text used as feedback for the LLM."""
    return {"name": name, "status": status, "summary": summary, "details": details}


def _from_test_run(name: str, run: dict) -> dict:
    """Convert a sandbox result into a layer result."""
    if run["status"] == "passed":
        return _result(name, "passed", f"{run['total']} tests passed")
    summary = f"{run['failed']} of {run['total']} failed" if run["status"] == "failed" else run["status"]
    return _result(name, run["status"], summary, make_feedback(run))


def provided_tests_layer(original: str, candidate: str, tests: str, spec: dict) -> dict:
    """Layer 1: the sample's own tests, run on the candidate."""
    return _from_test_run("provided_tests", run_tests(candidate, tests, TEST_TIMEOUT_SECONDS))


def _keep_tests(source: str, keep: set[str]) -> str:
    """Rebuild a test file with only the named test functions (helpers and imports stay)."""
    tree = ast.parse(source)
    body = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            if node.name in keep:
                body.append(node)
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            node.body = [
                m for m in node.body
                if not (isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name.startswith("test") and m.name not in keep)
            ]
            if any(isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name.startswith("test") for m in node.body):
                body.append(node)
        else:
            body.append(node)
    tree.body = body
    return ast.unparse(tree)


def _base_name(nodeid: str) -> str:
    """Strip file prefix and parametrize suffix (e.g. test_x[1] -> test_x)."""
    return nodeid.split("::")[-1].split("[")[0]


def _generate_supplementary(original: str, spec: dict) -> str | None:
    """Ask the LLM for extra tests, keep only those passing on the ORIGINAL (max 10). None if none survive."""
    reply = generate(SUPPLEMENTARY_SYSTEM_PROMPT, f"Write tests for this module:\n\n```python\n{original}\n```")
    tokens = spec.setdefault("llm_tokens", {"input": 0, "output": 0})
    tokens["input"] += reply["input_tokens"]
    tokens["output"] += reply["output_tokens"]
    source = extract_code(reply["text"])
    try:
        ast.parse(source)
    except SyntaxError:
        return None
    # The original is the ground truth: a test that fails on it is a wrong test, not a wrong candidate.
    run = run_tests(original, source, TEST_TIMEOUT_SECONDS)
    # Drop the entire function if ANY parametrized case failed on the original.
    failed_bases = {_base_name(line.split()[1]) for line in run["failures"] if len(line.split()) > 1}
    survivors = [
        name for name in dict.fromkeys(_base_name(n) for n in run["passed_names"])
        if name not in failed_bases
    ][:MAX_SUPPLEMENTARY]
    return _keep_tests(source, set(survivors)) if survivors else None


def supplementary_tests_layer(original: str, candidate: str, tests: str, spec: dict) -> dict:
    """Layer 2: LLM-written extra tests (validated against the original), run on the candidate."""
    if "supplementary_tests" not in spec:  # generate once per run, not once per attempt
        try:
            spec["supplementary_tests"] = _generate_supplementary(original, spec)
        except Exception as error:  # an LLM outage says nothing about the candidate, so skip
            return _result("supplementary_tests", "skipped", f"could not generate tests ({type(error).__name__})")
    extra = spec["supplementary_tests"]
    if not extra:
        return _result("supplementary_tests", "skipped", "no valid extra tests")
    return _from_test_run("supplementary_tests", run_tests(candidate, extra, TEST_TIMEOUT_SECONDS))


def differential_layer(original: str, candidate: str, tests: str, spec: dict) -> dict:
    """Layer 3: same generated inputs into both versions; results and exception types must match."""
    if not spec.get("differential_code"):
        return _result("differential", "skipped", "no differential spec for this sample")
    run = run_differential(original, candidate, spec["differential_code"], max_examples=100)
    return _from_test_run("differential", run)


def _normalised_dump(code: str) -> str:
    """Parse and dump the code with docstrings removed, so comments/spacing/docstrings do not count."""
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            first = node.body[0] if node.body else None
            is_docstring = isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) \
                and isinstance(first.value.value, str)
            if is_docstring:
                node.body = node.body[1:] or [ast.Pass()]  # a body cannot be empty
    return ast.dump(tree)

def change_check_layer(original: str, candidate: str, tests: str, spec: dict) -> dict:
    """Layer 4: reject no-op rewrites and rewrites that made the code more complex."""
    try:
        if _normalised_dump(original) == _normalised_dump(candidate):
            return _result("change_check", "failed", "candidate is identical to the original",
                           "Your code is identical to the original after normalisation. Actually refactor it.")
    except SyntaxError as error:
        return _result("change_check", "failed", "candidate has a syntax error", f"Syntax error: {error}")
    before_metrics, after_metrics = analyze_code(original), analyze_code(candidate)
    if after_metrics["status"] != "ok":
        return _result("change_check", "failed", "could not measure complexity", after_metrics["error"])
    before, after = before_metrics["complexity_total"], after_metrics["complexity_total"]
    if after > before:
        return _result("change_check", "failed", f"complexity rose {before} -> {after}",
                       f"Total cyclomatic complexity rose from {before} to {after}. Make the code simpler.")
    return _result("change_check", "passed", f"complexity {before} -> {after}")


LAYER_FUNCTIONS = {
    "provided_tests": provided_tests_layer,
    "supplementary_tests": supplementary_tests_layer,
    "differential": differential_layer,
    "change_check": change_check_layer,
}


def _combine_feedback(layers: list[dict]) -> str:
    """Text for the LLM: only failing layers, capped so prompts stay small."""
    parts = [f"[{r['name']}] {r['details']}" for r in layers if r["status"] in FAILING]
    return "\n\n".join(parts)[:FEEDBACK_LIMIT]


def verify_candidate(original: str, candidate: str, tests: str, spec: dict, mode: str) -> dict:
    """Run the layers the mode allows. Returns layers, passed and feedback.

    Passed means every layer that ran passed (skipped layers do not count against it).
    Baseline runs no layers, so it reports passed=True; the graph labels it "unverified".
    """
    if mode not in MODES:
        raise ValueError(f"Unknown mode: {mode!r} (use one of {MODES})")
    layers = [LAYER_FUNCTIONS[name](original, candidate, tests, spec) for name in LAYERS_BY_MODE[mode]]
    return {"layers": layers, "passed": not any(r["status"] in FAILING for r in layers),
            "feedback": _combine_feedback(layers)}
