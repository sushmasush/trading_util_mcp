"""
Trading Aggregator MCP Server
Exposes free public financial/economic data as MCP tools via SSE (HTTP).

Run:  python mcp_server.py
      Server listens on http://127.0.0.1:8000/sse
"""
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path so relative imports work when run via mcp CLI
sys.path.insert(0, str(Path(__file__).parent))
load_dotenv()

from mcp.server.fastmcp import FastMCP

import src.bls       as bls
import src.fred      as fred
import src.sec_edgar as sec
import src.news      as news
import src.earnings  as earnings
import storage.file_store as store

mcp = FastMCP(
    "trading-aggregator",
    instructions=(
        "Aggregates free public financial and economic data for stock trading. "
        "Fetches from BLS, FRED, SEC EDGAR, RSS news feeds, Alpha Vantage, and yfinance. "
        "All fetched data is saved locally under the data/ directory."
    ),
)

# ---------------------------------------------------------------------------
# BLS Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def bls_list_series() -> list[dict]:
    """List all available BLS economic series (CPI, unemployment, payrolls, PPI, etc.)."""
    return bls.list_available_series()


@mcp.tool()
def bls_fetch(
    series_keys: list[str],
    start_year: str = "2022",
    end_year: str = "2026",
) -> dict:
    """
    Fetch BLS economic data and save to file.

    series_keys: one or more keys from bls_list_series(), e.g. ["cpi_all", "unemployment"]
    start_year / end_year: 4-digit year strings.

    Returns latest values and paths to saved JSON + CSV files.
    """
    return bls.fetch_series(series_keys, start_year, end_year)


# ---------------------------------------------------------------------------
# FRED Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def fred_list_series() -> list[dict]:
    """List pre-catalogued FRED series (yields, VIX, GDP, M2, oil, USD index, etc.)."""
    return fred.list_available_series()


@mcp.tool()
def fred_fetch(
    series_keys: list[str],
    start_date: str = "2022-01-01",
    end_date: str = "",
) -> dict:
    """
    Fetch FRED economic series and save to file.

    series_keys: keys from fred_list_series(), e.g. ["treasury_10y", "vix", "fed_funds_rate"]
    start_date / end_date: YYYY-MM-DD format. end_date defaults to today.

    Requires FRED_API_KEY in .env.
    """
    return fred.fetch_series(series_keys, start_date, end_date)


@mcp.tool()
def fred_search(query: str, limit: int = 10) -> list[dict]:
    """
    Search FRED for any economic series by keyword.

    query: e.g. "mortgage rate", "consumer confidence", "natural gas"
    Returns series IDs and metadata you can use with fred_fetch_custom().
    """
    return fred.search_series(query, limit)


@mcp.tool()
def fred_fetch_custom(
    series_id: str,
    start_date: str = "2022-01-01",
    end_date: str = "",
) -> dict:
    """
    Fetch any FRED series by its raw series ID (e.g. "MORTGAGE30US").
    Use fred_search() to discover series IDs.
    """
    # Inline single-series fetch without catalog lookup
    import datetime
    import httpx
    from storage.file_store import save_json, save_csv

    if not end_date:
        end_date = datetime.date.today().isoformat()

    key = os.getenv("FRED_API_KEY")
    if not key:
        raise RuntimeError("FRED_API_KEY not set in environment")

    resp = httpx.get(
        "https://api.stlouisfed.org/fred/series/observations",
        params={
            "series_id": series_id,
            "observation_start": start_date,
            "observation_end": end_date,
            "sort_order": "desc",
            "api_key": key,
            "file_type": "json",
        },
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()

    observations = [
        {"date": o["date"], "value": o["value"]}
        for o in data.get("observations", [])
        if o["value"] != "."
    ]
    saved_json = save_json("fred", f"fred_custom_{series_id}", {"series_id": series_id, "data": observations})
    saved_csv  = save_csv("fred", f"fred_custom_{series_id}", [{"series_id": series_id, **o} for o in observations])

    return {
        "status": "ok",
        "series_id": series_id,
        "observations": len(observations),
        "latest_value": observations[0]["value"] if observations else "N/A",
        "latest_date": observations[0]["date"] if observations else "N/A",
        "saved_json": saved_json,
        "saved_csv": saved_csv,
    }


# ---------------------------------------------------------------------------
# SEC EDGAR Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def sec_fetch_filings(
    ticker: str,
    form_types: list[str] = None,
    limit: int = 10,
) -> dict:
    """
    Fetch recent SEC filings for a stock ticker.

    ticker: stock ticker symbol, e.g. "AAPL"
    form_types: list of form types, e.g. ["10-K", "10-Q", "8-K"]. Default: all three.
    limit: max number of filings to return.

    No API key required. Saves results locally.
    """
    return sec.fetch_filings(ticker, form_types, limit)


@mcp.tool()
def sec_search_filings(
    query: str,
    form_type: str = "8-K",
    limit: int = 10,
) -> dict:
    """
    Full-text search across all SEC filings for a keyword or phrase.

    query: e.g. "artificial intelligence", "share buyback", "dividend increase"
    form_type: filing type to search in, e.g. "8-K", "10-K", "10-Q"
    """
    return sec.fetch_full_text_search(query, form_type, limit)


# ---------------------------------------------------------------------------
# News Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def news_list_sources() -> list[dict]:
    """List available free RSS news sources (Reuters, Yahoo Finance, MarketWatch, CNBC, etc.)."""
    return news.list_rss_sources()


@mcp.tool()
def news_fetch_rss(
    sources: list[str] = None,
    limit_per_feed: int = 10,
) -> dict:
    """
    Fetch financial news from free RSS feeds.

    sources: list of source keys from news_list_sources(). Default: all sources.
    limit_per_feed: max articles per source.

    No API key required.
    """
    return news.fetch_rss_news(sources, limit_per_feed)


@mcp.tool()
def news_fetch_sentiment(
    tickers: list[str] = None,
    topics: list[str] = None,
    limit: int = 20,
) -> dict:
    """
    Fetch market news with AI sentiment scores from Alpha Vantage (free, 25 req/day).

    tickers: e.g. ["AAPL", "NVDA"] — filter news by ticker
    topics: e.g. ["earnings", "ipo", "technology", "economy_macro", "economy_monetary",
                   "mergers_and_acquisitions", "financial_markets", "energy_transportation"]
    limit: number of articles (max 1000, default 20)

    Requires ALPHA_VANTAGE_API_KEY in .env.
    """
    return news.fetch_alpha_vantage_news(tickers, topics, limit)


# ---------------------------------------------------------------------------
# Earnings Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def earnings_calendar(days_ahead: int = 7) -> dict:
    """
    Fetch upcoming earnings announcements from Nasdaq (free, no key).

    days_ahead: how many days forward to look (default: 7).
    """
    return earnings.fetch_earnings_calendar(days_ahead)


@mcp.tool()
def earnings_financials(ticker: str) -> dict:
    """
    Fetch full company financials for a ticker via yfinance (free, no key).

    Returns: income statement, balance sheet, cash flow, key stats (P/E, EPS, margins, etc.).
    ticker: e.g. "MSFT", "TSLA"
    """
    return earnings.fetch_stock_financials(ticker)


@mcp.tool()
def earnings_history(ticker: str) -> dict:
    """
    Fetch historical earnings surprises (actual vs estimate) for a ticker via yfinance.
    ticker: e.g. "GOOGL"
    """
    return earnings.fetch_earnings_history(ticker)


# ---------------------------------------------------------------------------
# File Management Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def reports_list(source: str = "") -> list[dict]:
    """
    List all downloaded reports saved locally.

    source: filter by source folder, e.g. "bls", "fred", "sec", "news", "earnings".
            Leave empty to list all reports.
    """
    return store.list_reports(source)


@mcp.tool()
def reports_read(file_path: str) -> dict | list | str:
    """
    Read a previously downloaded report from disk.

    file_path: full path as returned by reports_list() or any fetch tool's 'saved_json' field.
    """
    return store.read_report(file_path)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--transport", choices=["sse", "stdio"], default=os.getenv("MCP_TRANSPORT", "sse"))
    parser.add_argument("--host", default=os.getenv("MCP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("MCP_PORT", "8000")))
    args = parser.parse_args()

    if args.transport == "sse":
        mcp.settings.host = args.host
        mcp.settings.port = args.port
        print(f"Trading Aggregator MCP running at http://{args.host}:{args.port}/sse")
        mcp.run(transport="sse")
    else:
        mcp.run(transport="stdio")
