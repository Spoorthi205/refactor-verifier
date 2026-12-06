import pytest

from app.metrics import analyze_code, compare_metrics

CODE = "def f(x):\n    if x:\n        return 1\n    return 2\n\n\ndef g():\n    return 0\n"


def test_totals_and_max():
    m = analyze_code(CODE)
    assert m["complexity_total"] == 3 and m["complexity_max"] == 2 and m["lines"] == 6


def test_methods_not_double_counted():
    m = analyze_code("class A:\n    def m(self, x):\n        if x:\n            return 1\n        return 2\n")
    assert m["complexity_total"] == 2


def test_no_functions_is_zero():
    assert analyze_code("X = 1\n")["complexity_total"] == 0


def test_syntax_error_raises():
    with pytest.raises(SyntaxError):
        analyze_code("def (:")


def test_compare_is_final_minus_original():
    change = compare_metrics({"complexity_total": 5, "lines": 10}, {"complexity_total": 3, "lines": 7})
    assert change == {"complexity_total": -2, "lines": -3}
