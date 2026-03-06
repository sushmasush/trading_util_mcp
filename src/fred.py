"""
FRED (Federal Reserve Economic Data) API source.
Register free key: https://fredaccount.stlouisfed.org/login/secure/
Docs: https://fred.stlouisfed.org/docs/api/fred/
"""
import os
import httpx
from storage.file_store import save_json, save_csv

FRED_BASE = "https://api.stlouisfed.org/fred"

# Key series for stock trading macro context
SERIES_CATALOG = {
    "fed_funds_rate":   ("FEDFUNDS",    "Federal Funds Rate"),
    "treasury_10y":     ("GS10",        "10-Year Treasury Yield"),
    "treasury_2y":      ("GS2",         "2-Year Treasury Yield"),
    "yield_curve_10_2": ("T10Y2Y",      "10Y-2Y Treasury Spread (Yield Curve)"),
    "real_gdp":         ("A191RL1Q225SBEA", "Real GDP Growth Rate (QoQ)"),
    "gdp_now":          ("GDPC1",       "Real GDP (Chained Dollars)"),
    "m2_money_supply":  ("M2SL",        "M2 Money Supply"),
    "inflation_exp_5y": ("T5YIE",       "5-Year Breakeven Inflation Rate"),
    "vix":              ("VIXCLS",      "CBOE Volatility Index (VIX)"),
    "sp500":            ("SP500",       "S&P 500 Index"),
    "us_recession":     ("USREC",       "US Recession Indicator"),
    "retail_sales":     ("RSAFS",       "Advance Retail Sales"),
    "industrial_prod":  ("INDPRO",      "Industrial Production Index"),
    "housing_starts":   ("HOUST",       "Housing Starts"),
    "consumer_credit":  ("TOTALSL",     "Total Consumer Credit"),
    "wti_crude":        ("DCOILWTICO",  "WTI Crude Oil Price"),
    "usd_index":        ("DTWEXBGS",    "US Dollar Index (Broad)"),
}


def _get(endpoint: str, params: dict) -> dict:
    key = os.getenv("FRED_API_KEY")
    if not key:
        raise RuntimeError("FRED_API_KEY not set in environment")
    params["api_key"] = key
    params["file_type"] = "json"
    resp = httpx.get(f"{FRED_BASE}/{endpoint}", params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


def fetch_series(series_keys: list[str], start_date: str = "2020-01-01", end_date: str = "") -> dict:
    """Fetch FRED series. start_date/end_date format: YYYY-MM-DD"""
    import datetime
    if not end_date:
        end_date = datetime.date.today().isoformat()

    selected = {}
    for k in series_keys:
        if k not in SERIES_CATALOG:
            raise ValueError(f"Unknown series key '{k}'. Available: {list(SERIES_CATALOG)}")
        sid, label = SERIES_CATALOG[k]
        selected[sid] = {"key": k, "label": label}

    result = {"meta": {"source": "FRED", "start": start_date, "end": end_date}, "series": {}}
    rows_for_csv = []

    for sid, info in selected.items():
        data = _get("series/observations", {
            "series_id": sid,
            "observation_start": start_date,
            "observation_end": end_date,
            "sort_order": "desc",
        })
        observations = [
            {"date": obs["date"], "value": obs["value"]}
            for obs in data.get("observations", [])
            if obs["value"] != "."
        ]
        result["series"][sid] = {
            "key": info["key"],
            "label": info["label"],
            "data": observations,
        }
        for obs in observations:
            rows_for_csv.append({"series_id": sid, "label": info["label"], **obs})

    keys_str = "_".join(series_keys[:4])
    saved_json = save_json("fred", f"fred_{keys_str}", result)
    saved_csv  = save_csv("fred", f"fred_{keys_str}", rows_for_csv)

    return {
        "status": "ok",
        "series_fetched": [v["label"] for v in selected.values()],
        "saved_json": saved_json,
        "saved_csv": saved_csv,
        "latest_values": {
            sid: (s["data"][0]["value"] if s["data"] else "N/A")
            for sid, s in result["series"].items()
        },
    }


def search_series(query: str, limit: int = 10) -> list[dict]:
    """Search FRED for series matching a keyword."""
    data = _get("series/search", {"search_text": query, "limit": limit, "order_by": "popularity"})
    return [
        {
            "id": s["id"],
            "title": s["title"],
            "frequency": s["frequency_short"],
            "units": s["units_short"],
            "last_updated": s["last_updated"],
            "popularity": s["popularity"],
        }
        for s in data.get("seriess", [])
    ]


def list_available_series() -> list[dict]:
    return [{"key": k, "series_id": v[0], "label": v[1]} for k, v in SERIES_CATALOG.items()]
