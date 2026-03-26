"""Orchestrates data gathering and LLM synthesis for the Market Intelligence Agent."""

from __future__ import annotations

from dataclasses import dataclass

import market
import news
from llm import require_openai_api_key, synthesize_insights


@dataclass(frozen=True)
class AgentSnapshot:
    market_summary: str
    news_summary: str
    briefing: str


def run() -> AgentSnapshot:
    require_openai_api_key()
    nasdaq = market.get_nasdaq()
    mag20 = market.get_magnificent_20()
    headlines = news.get_business_headlines(limit=15)

    market_summary = market.format_market_summary(nasdaq, mag20)
    news_summary = news.format_headlines(headlines)
    briefing = synthesize_insights(market_summary, news_summary)

    return AgentSnapshot(
        market_summary=market_summary,
        news_summary=news_summary,
        briefing=briefing,
    )
