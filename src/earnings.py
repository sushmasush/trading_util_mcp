"""
Earnings calendar and company financials.
Sources: yfinance (free, no key), Nasdaq (free, no key).
"""
import httpx
import yfinance as yf
from datetime import date, timedelta
from storage.file_store import save_json, save_csv

HEADERS = {"User-Agent": "Mozilla/5.0 trading-aggregator"}


def fetch_earnings_calendar(days_ahead: int = 7) -> dict:
    """
    Fetch upcoming earnings from Nasdaq (free, no key).
    days_ahead: how many days into the future to look.
    """
    today = date.today()
    end   = today + timedelta(days=days_ahead)

    url = (
        f"https://api.nasdaq.com/api/calendar/earnings"
        f"?date={today.isoformat()}"
    )
    resp = httpx.get(url, headers={**HEADERS, "Accept": "application/json"}, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    rows = data.get("data", {}).get("rows", []) or []
    earnings = [
        {
            "symbol": r.get("symbol", ""),
            "company": r.get("name", ""),
            "date": r.get("lastYearRptDt", ""),
            "eps_estimate": r.get("epsForecast", ""),
            "eps_last_year": r.get("lastYearEPS", ""),
            "time": r.get("time", ""),
            "market_cap": r.get("marketCap", ""),
        }
        for r in rows
    ]

    saved_json = save_json("earnings", "earnings_calendar", {"date_range": f"{today}/{end}", "earnings": earnings})
    saved_csv  = save_csv("earnings", "earnings_calendar", earnings)
    return {
        "status": "ok",
        "date_from": today.isoformat(),
        "date_to": end.isoformat(),
        "count": len(earnings),
        "saved_json": saved_json,
        "saved_csv": saved_csv,
        "earnings": earnings,
    }


def fetch_stock_financials(ticker: str) -> dict:
    """
    Fetch income statement, balance sheet, cash flow, and key stats via yfinance.
    """
    tk = yf.Ticker(ticker.upper())
    info = tk.info or {}

    def df_to_records(df):
        if df is None or df.empty:
            return []
        return df.reset_index().rename(columns={"index": "metric"}).to_dict(orient="records")

    result = {
        "ticker": ticker.upper(),
        "name": info.get("longName", ""),
        "sector": info.get("sector", ""),
        "industry": info.get("industry", ""),
        "market_cap": info.get("marketCap"),
        "pe_ratio": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "eps_ttm": info.get("trailingEps"),
        "revenue_ttm": info.get("totalRevenue"),
        "profit_margin": info.get("profitMargins"),
        "debt_to_equity": info.get("debtToEquity"),
        "current_ratio": info.get("currentRatio"),
        "52w_high": info.get("fiftyTwoWeekHigh"),
        "52w_low": info.get("fiftyTwoWeekLow"),
        "analyst_target": info.get("targetMeanPrice"),
        "recommendation": info.get("recommendationKey"),
        "income_statement": df_to_records(tk.financials),
        "balance_sheet": df_to_records(tk.balance_sheet),
        "cash_flow": df_to_records(tk.cashflow),
        "earnings_history": df_to_records(tk.earnings_history) if hasattr(tk, "earnings_history") else [],
    }

    saved = save_json("earnings", f"financials_{ticker.upper()}", result)
    return {"status": "ok", "ticker": ticker.upper(), "saved_json": saved, "data": result}


def fetch_earnings_history(ticker: str) -> dict:
    """Fetch historical earnings surprises for a ticker via yfinance."""
    tk = yf.Ticker(ticker.upper())
    hist = tk.earnings_history if hasattr(tk, "earnings_history") else None

    if hist is None or (hasattr(hist, "empty") and hist.empty):
        return {"status": "ok", "ticker": ticker.upper(), "data": [], "message": "No earnings history found"}

    records = hist.reset_index().to_dict(orient="records") if hasattr(hist, "to_dict") else []
    saved = save_json("earnings", f"earnings_history_{ticker.upper()}", {"ticker": ticker.upper(), "data": records})
    return {"status": "ok", "ticker": ticker.upper(), "count": len(records), "saved_json": saved, "data": records}
