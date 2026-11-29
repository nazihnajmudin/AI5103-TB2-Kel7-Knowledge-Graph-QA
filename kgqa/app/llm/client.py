from langchain_core.callbacks import BaseCallbackHandler
from langchain_ollama import ChatOllama

from app.settings import (
    OLLAMA_URL, THINKING_MODELS, TEMPERATURE, SEED, NUM_CTX, NUM_PREDICT, NUM_PREDICT_THINK,
)


class UsageCounter(BaseCallbackHandler):
    """Callback that records LLM calls, token counts, truncation, raw outputs, and thinking text."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.calls = 0
        self.output_tokens = 0
        self.prompt_tokens = 0
        self.truncated = 0
        self.outputs = []
        self.reasoning = []

    def on_llm_end(self, response, **kwargs):
        for generation in response.generations[0]:
            metadata = generation.message.response_metadata
            self.outputs.append(generation.text)
            thinking = generation.message.additional_kwargs.get("reasoning_content")
            if thinking:
                self.reasoning.append(thinking)
            self.calls += 1
            self.output_tokens += metadata.get("eval_count", 0) or 0
            self.prompt_tokens += metadata.get("prompt_eval_count", 0) or 0
            if metadata.get("done_reason") == "length":
                self.truncated += 1


def get_llm(name, think=False, counter=None):
    """Create a ChatOllama model, thinking is only set for models that support it."""
    reasoning = None
    if name in THINKING_MODELS:
        reasoning = think
    return ChatOllama(
        base_url=OLLAMA_URL,
        model=name,
        temperature=TEMPERATURE,
        seed=SEED,
        num_ctx=NUM_CTX,
        num_predict=NUM_PREDICT_THINK if think else NUM_PREDICT,
        reasoning=reasoning,
        callbacks=[counter] if counter else None,
    )
