"""Refactor every sample with the real LLM and store the results."""
import time

from app.config import MAX_ATTEMPTS
from app.db import save_run
from app.graph import run_refactor
from app.samples import list_samples, load_sample

for name in list_samples():
    code, tests = load_sample(name)
    start = time.time()
    state = run_refactor(code, tests, MAX_ATTEMPTS)
    run_id = save_run(state, name, time.time() - start)
    print(f"{name}: {state['verdict']} after {state['attempt']} attempt(s) [run {run_id}]")

