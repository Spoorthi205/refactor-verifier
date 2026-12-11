"""The only module that talks to an LLM. LLM_PROVIDER picks Gemini (demo) or Anthropic."""
import time
from typing import Callable

from app.config import LLM_PROVIDER, MODEL_NAME

TRANSIENT_CODES = (429, 500, 502, 503, 504)
RETRY_DELAYS = (5, 15, 30, 60)  # wait longer on each transient API spike (e.g. 503 UNAVAILABLE)

# Optional callback used by the evaluation harness to log prompts and responses.
_trace_hook: Callable[[dict], None] | None = None


def set_trace_hook(hook: Callable[[dict], None] | None) -> None:
    """Register (or clear with None) a callback invoked after every generate() call."""
    global _trace_hook
    _trace_hook = hook


def _generate_anthropic(system_prompt: str, user_prompt: str, max_tokens: int) -> dict:
    """Call Claude. No temperature/top_p/prefill: the model rejects some sampling options."""
    import anthropic

    # The client reads ANTHROPIC_API_KEY from the environment, so the key never appears in code.
    response = anthropic.Anthropic().messages.create(
        model=MODEL_NAME,
        max_tokens=max_tokens,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    text = "".join(block.text for block in response.content if block.type == "text")
    return {"text": text, "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens}


def _generate_gemini(system_prompt: str, user_prompt: str, max_tokens: int) -> dict:
    """Call Gemini. Only the token limit and system prompt are set, to mirror the Claude call."""
    from google import genai
    from google.genai import errors, types

    # With no api_key argument the client reads GEMINI_API_KEY from the environment.
    # Keep client in a variable: if it is garbage-collected mid-call, the request fails as 'closed'.
    client = genai.Client()
    config = types.GenerateContentConfig(system_instruction=system_prompt, max_output_tokens=max_tokens)
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            response = client.models.generate_content(model=MODEL_NAME, contents=user_prompt, config=config)
            break
        except errors.APIError as error:
            daily_quota = error.code == 429 and "perday" in str(error).lower().replace(" ", "")
            if error.code not in TRANSIENT_CODES or daily_quota or attempt == len(RETRY_DELAYS):
                raise
            wait = RETRY_DELAYS[attempt]
            print(f"Gemini returned {error.code}; retrying in {wait}s...", flush=True)
            time.sleep(wait)
    usage = response.usage_metadata
    # Gemini "thinking" tokens are billed as output, so count them too.
    output = (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)
    return {"text": response.text or "", "input_tokens": usage.prompt_token_count or 0,
            "output_tokens": output}


def generate(system_prompt: str, user_prompt: str, max_tokens: int = 4000) -> dict:
    """Send one prompt and return {"text", "input_tokens", "output_tokens"}."""
    if LLM_PROVIDER == "gemini":
        result = _generate_gemini(system_prompt, user_prompt, max_tokens)
    elif LLM_PROVIDER == "anthropic":
        result = _generate_anthropic(system_prompt, user_prompt, max_tokens)
    else:
        raise ValueError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER!r} (use 'gemini' or 'anthropic')")
    if _trace_hook is not None:
        _trace_hook({
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "response_text": result["text"],
            "input_tokens": result["input_tokens"],
            "output_tokens": result["output_tokens"],
        })
    return result

