"""Fetch NASDAQ Composite index and Magnificent 20 global equities via Yahoo Finance."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import yfinance as yf

# Twenty large-cap global names (US-heavy mega caps + key internationals where Yahoo has liquid symbols).
MAGNIFICENT_20_TICKERS: tuple[str, ...] = (
    "AAPL",
    "MSFT",
    "GOOGL",
    "AMZN",
    "NVDA",
    "META",
    "TSLA",
    "BRK-B",
    "JPM",
    "V",
    "UNH",
    "LLY",
    "AVGO",
    "COST",
    "WMT",
    "MA",
    "XOM",
    "ASML",
    "TSM",
    "NFLX",
)

NASDAQ_TICKER = "^IXIC"  # NASDAQ Composite


@dataclass(frozen=True)
class Quote:
    symbol: str
    name: str
    price: float | None
    change_pct: float | None
    currency: str | None
    error: str | None = None


def _safe_float(x: Any) -> float | None:
    try:
        if x is None:
            return None
        return float(x)
    except (TypeError, ValueError):
        return None


def _quote_from_ticker(symbol: str, ticker: yf.Ticker) -> Quote:
    info: dict[str, Any] = ticker.info or {}
    name = str(info.get("shortName") or info.get("longName") or symbol)
    currency = info.get("currency")
    if isinstance(currency, str):
        cur = currency
    else:
        cur = None

    hist = ticker.history(period="5d", auto_adjust=False)
    if hist is None or hist.empty or len(hist) < 2:
        last_close = _safe_float(info.get("regularMarketPrice") or info.get("currentPrice"))
        prev_close = _safe_float(info.get("previousClose"))
        if last_close is not None and prev_close not in (None, 0):
            change_pct = (last_close - prev_close) / prev_close * 100.0
        else:
            change_pct = _safe_float(info.get("regularMarketChangePercent"))
        return Quote(
            symbol=symbol,
            name=name,
            price=last_close,
            change_pct=change_pct,
            currency=cur,
            error=None if last_close is not None else "Insufficient price history",
        )

    closes = hist["Close"].dropna()
    if len(closes) < 2:
        return Quote(symbol=symbol, name=name, price=None, change_pct=None, currency=cur, error="No closes")

    last = float(closes.iloc[-1])
    prev = float(closes.iloc[-2])
    change_pct = (last - prev) / prev * 100.0 if prev else None
    return Quote(symbol=symbol, name=name, price=last, change_pct=change_pct, currency=cur)


def get_nasdaq() -> Quote:
    """Latest NASDAQ Composite level and session / daily % change from recent closes."""
    t = yf.Ticker(NASDAQ_TICKER)
    return _quote_from_ticker("NASDAQ Composite", t)


def get_magnificent_20() -> list[Quote]:
    """Prices and daily % changes for the configured Magnificent 20 list."""
    out: list[Quote] = []
    for sym in MAGNIFICENT_20_TICKERS:
        try:
            t = yf.Ticker(sym)
            out.append(_quote_from_ticker(sym, t))
        except Exception as e:  # noqa: BLE001 — network / parse failures per symbol
            out.append(
                Quote(
                    symbol=sym,
                    name=sym,
                    price=None,
                    change_pct=None,
                    currency=None,
                    error=str(e),
                )
            )
    return out


def format_market_summary(nasdaq: Quote, mag20: list[Quote]) -> str:
    """Plain-text block for the LLM prompt."""
    lines = [
        "## Market data (structured)",
        "",
        "### NASDAQ Composite",
        f"- Name: {nasdaq.name}",
        f"- Symbol: {nasdaq.symbol} ({NASDAQ_TICKER})",
    ]
    if nasdaq.error:
        lines.append(f"- Error: {nasdaq.error}")
    else:
        p = f"{nasdaq.price:.2f}" if nasdaq.price is not None else "n/a"
        c = f"{nasdaq.change_pct:+.2f}%" if nasdaq.change_pct is not None else "n/a"
        cur = nasdaq.currency or ""
        lines.append(f"- Last close (recent bar): {p} {cur}".strip())
        lines.append(f"- Daily change (vs prior close): {c}")

    lines.extend(["", "### Magnificent 20 (global large caps)"])
    for q in mag20:
        if q.error:
            lines.append(f"- {q.symbol} ({q.name}): error — {q.error}")
            continue
        p = f"{q.price:.2f}" if q.price is not None else "n/a"
        c = f"{q.change_pct:+.2f}%" if q.change_pct is not None else "n/a"
        cur = f" {q.currency}" if q.currency else ""
        lines.append(f"- {q.symbol} ({q.name}): {p}{cur}, daily {c}")
    return "\n".join(lines)
