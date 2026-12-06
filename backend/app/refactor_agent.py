"""The Refactoring Agent: builds the prompt, calls the LLM, extracts the code."""
import re

from app.llm import generate

SYSTEM_PROMPT = (
    "You are a careful Python refactoring assistant. Rewrite the given module so it is "
    "cleaner and simpler, but its behaviour must stay EXACTLY the same: same return values "
    "and types, same order of results, same exceptions, same handling of None, and no "
    "mutation of inputs unless the original mutates them. Keep every public function name "
    "and signature. Reply with ONE ```python code block containing the complete module, "
    "and nothing else."
)


def build_user_prompt(original_code: str, previous_candidate: str | None, feedback: str | None) -> str:
    """Make the user prompt; on a retry, include the failed attempt and why it failed."""
    prompt = f"Refactor this module:\n\n```python\n{original_code}\n```\n"
    if previous_candidate and feedback:
        prompt += (
            f"\nYour previous attempt:\n\n```python\n{previous_candidate}\n```\n"
            f"\nIt was rejected by automated tests:\n{feedback}\n"
            "\nFix these problems. Always start from the ORIGINAL behaviour.\n"
        )
    return prompt


def extract_code(text: str) -> str:
    """Return the first python code block, or the whole reply if there is no fence."""
    match = re.search(r"```(?:python|py)?\s*\n(.*?)```", text, re.DOTALL)
    return (match.group(1) if match else text).strip() + "\n"


def refactor(original_code: str, previous_candidate: str | None, feedback: str | None) -> dict:
    """Ask the LLM for a candidate. Returns candidate, input_tokens, output_tokens."""
    reply = generate(SYSTEM_PROMPT, build_user_prompt(original_code, previous_candidate, feedback))
    return {
        "candidate": extract_code(reply["text"]),
        "input_tokens": reply["input_tokens"],
        "output_tokens": reply["output_tokens"],
    }
