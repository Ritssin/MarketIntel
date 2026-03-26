"""LLM client for market + news synthesis."""

from __future__ import annotations

import os
from openai import OpenAI


SYSTEM_PROMPT = """You are a senior market intelligence analyst. You receive:
1) Structured market data (NASDAQ Composite and a basket of 20 large global stocks with prices and daily % changes).
2) Recent business and markets headlines.

Your job is to produce a concise, accurate briefing for a professional reader. Use only plausible connections:
- If the data or headlines do not support a causal claim, say uncertainty is high or that drivers are unclear.
- Do not invent specific numbers that were not provided.
- Separate facts (what moved) from interpretation (why, implications).

Respond in exactly these sections with markdown headings:

### What changed?
### Why did it change?
### What are the implications?

Keep each section to tight paragraphs or bullet points. Total length under ~400 words unless the user context clearly needs more detail."""


def require_openai_api_key() -> str:
    """Return a non-empty API key or raise with a clear message."""
    api_key = (os.environ.get("OPENAI_API_KEY") or "").strip()
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is missing. Add it to your .env file (see project root)."
        )
    return api_key


def synthesize_insights(market_text: str, news_text: str) -> str:
    """
    Call the configured OpenAI chat model to explain changes, drivers, and implications.
    """
    api_key = require_openai_api_key()

    model = (os.environ.get("OPENAI_MODEL") or "gpt-4o-mini").strip()
    client = OpenAI(api_key=api_key)

    user_text = (
        "Use the following context to write your briefing.\n\n"
        + market_text
        + "\n\n"
        + news_text
    )

    resp = client.chat.completions.create(
        model=model,
        temperature=0.35,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text},
        ],
    )
    choice = resp.choices[0].message.content
    if not choice:
        raise RuntimeError("Empty response from the language model.")
    return choice.strip()
