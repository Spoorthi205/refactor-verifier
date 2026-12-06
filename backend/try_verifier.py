"""Sanity check of the verifier with no LLM: the original must pass, a broken copy must fail."""
from app.config import TEST_TIMEOUT_SECONDS
from app.verifier import make_feedback, run_tests
from app.samples import list_samples, load_sample

name = list_samples()[0]
code, tests = load_sample(name)

good = run_tests(code, tests, TEST_TIMEOUT_SECONDS)
print(f"{name} original -> {good['status']} ({good['total']} tests)")

bad = run_tests("def broken(:\n", tests, TEST_TIMEOUT_SECONDS)  # syntax error on purpose
print(f"{name} broken   -> {bad['status']}")

loop = run_tests(code + "\nwhile True:\n    pass\n", tests, 3)  # import never finishes
print(f"{name} infinite -> {loop['status']}")

wrong = run_tests(code.replace("return", "return 0 and", 1), tests, TEST_TIMEOUT_SECONDS)
print(f"{name} wrong    -> {wrong['status']}\n--- feedback sent to the LLM ---\n{make_feedback(wrong)}")

