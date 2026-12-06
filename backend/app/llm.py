"""The only module that talks to an LLM. LLM_PROVIDER picks Gemini (demo) or Anthropic."""
from app.config import LLM_PROVIDER, MODEL_NAME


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
    from google.genai import types

    # With no api_key argument the client reads GEMINI_API_KEY from the environment.
    # Keep client in a variable: if it is garbage-collected mid-call, the request fails as 'closed'.
    client = genai.Client()
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=user_prompt,
        config=types.GenerateContentConfig(system_instruction=system_prompt, max_output_tokens=max_tokens),
    )
    usage = response.usage_metadata
    # Gemini "thinking" tokens are billed as output, so count them too.
    output = (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)
    return {"text": response.text or "", "input_tokens": usage.prompt_token_count or 0,
            "output_tokens": output}


def generate(system_prompt: str, user_prompt: str, max_tokens: int = 4000) -> dict:
    """Send one prompt and return {"text", "input_tokens", "output_tokens"}."""
    if LLM_PROVIDER == "gemini":
        return _generate_gemini(system_prompt, user_prompt, max_tokens)
    if LLM_PROVIDER == "anthropic":
        return _generate_anthropic(system_prompt, user_prompt, max_tokens)
    raise ValueError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER!r} (use 'gemini' or 'anthropic')")

