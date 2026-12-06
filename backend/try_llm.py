"""Check the API key and model with one tiny request (this costs a few tokens)."""
from app.config import MODEL_NAME
from app.llm import generate

try:
    reply = generate("Reply with one word.", "Say hello.", max_tokens=20)
except Exception as error:  # show the type only; never print request details or keys
    raise SystemExit(f"LLM call failed ({type(error).__name__}). Check the API key and LLM_PROVIDER in .env and MODEL_NAME={MODEL_NAME}.")
print(f"{MODEL_NAME}: {reply['text']!r} (in={reply['input_tokens']}, out={reply['output_tokens']})")

