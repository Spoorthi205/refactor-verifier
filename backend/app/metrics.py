"""Code-quality numbers from Radon."""
from radon.complexity import cc_visit
from radon.metrics import mi_visit
from radon.raw import analyze as raw_analyze


def analyze_code(code: str) -> dict:
    """Return complexity_total, complexity_max, maintainability and lines for one module.

    Raises SyntaxError if the code cannot be parsed; callers decide how to handle that.
    """
    # Classes are skipped so a method's complexity is not counted twice.
    scores = [b.complexity for b in cc_visit(code) if type(b).__name__ == "Function"]
    return {
        "complexity_total": sum(scores),
        "complexity_max": max(scores, default=0),
        "maintainability": round(mi_visit(code, multi=True), 2),
        "lines": raw_analyze(code).sloc,  # source lines only: no blanks or comments
    }


def compare_metrics(original: dict, final: dict) -> dict:
    """Report the change (final minus original) for every metric. Negative complexity = simpler."""
    return {key: round(final[key] - original[key], 2) for key in original}
