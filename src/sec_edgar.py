"""
SEC EDGAR API - No API key required.
Docs: https://efts.sec.gov/LATEST/search-index?q=%22full-text-search%22
EDGAR full-text search: https://efts.sec.gov/LATEST/search-index
"""
import httpx
from storage.file_store import save_json

EDGAR_BASE  = "https://data.sec.gov"
EFTS_BASE   = "https://efts.sec.gov/LATEST/search-index"
HEADERS     = {"User-Agent": "trading-aggregator contact@example.com"}  # Required by SEC


def _cik_padded(cik: str) -> str:
    return cik.zfill(10)


def get_company_info(ticker: str) -> dict:
    """Resolve ticker to CIK and fetch company info."""
    # Ticker -> CIK map
    resp = httpx.get(
        "https://www.sec.gov/files/company_tickers.json",
        headers=HEADERS, timeout=20
    )
    resp.raise_for_status()
    tickers = resp.json()
    ticker_upper = ticker.upper()
    match = next(
        (v for v in tickers.values() if v["ticker"] == ticker_upper), None
    )
    if not match:
        raise ValueError(f"Ticker '{ticker}' not found in SEC EDGAR")
    return {"ticker": ticker_upper, "cik": str(match["cik"]), "name": match["title"]}


def fetch_filings(ticker: str, form_types: list[str] = None, limit: int = 10) -> dict:
    """
    Fetch recent SEC filings for a ticker.
    form_types: e.g. ["10-K", "10-Q", "8-K"]. Default: all three.
    """
    if form_types is None:
        form_types = ["10-K", "10-Q", "8-K"]

    company = get_company_info(ticker)
    cik = _cik_padded(company["cik"])

    resp = httpx.get(
        f"{EDGAR_BASE}/submissions/CIK{cik}.json",
        headers=HEADERS, timeout=20
    )
    resp.raise_for_status()
    data = resp.json()

    recent = data.get("filings", {}).get("recent", {})
    forms        = recent.get("form", [])
    filed_dates  = recent.get("filedAt", recent.get("filingDate", []))
    accessions   = recent.get("accessionNumber", [])
    primary_docs = recent.get("primaryDocument", [])
    descriptions = recent.get("primaryDocDescription", [])

    filings = []
    for i, form in enumerate(forms):
        if form not in form_types:
            continue
        accession = accessions[i].replace("-", "")
        doc       = primary_docs[i] if i < len(primary_docs) else ""
        viewer_url = (
            f"https://www.sec.gov/Archives/edgar/data/{company['cik']}/{accession}/{doc}"
        )
        filings.append({
            "form": form,
            "filed": filed_dates[i] if i < len(filed_dates) else "",
            "accession": accessions[i],
            "description": descriptions[i] if i < len(descriptions) else "",
            "url": viewer_url,
        })
        if len(filings) >= limit:
            break

    result = {
        "ticker": ticker.upper(),
        "company": company["name"],
        "cik": company["cik"],
        "filings": filings,
    }
    saved = save_json("sec", f"sec_{ticker.upper()}_filings", result)
    return {"status": "ok", "company": company["name"], "filings_found": len(filings), "saved_json": saved, "filings": filings}


def fetch_full_text_search(query: str, form_type: str = "8-K", limit: int = 10) -> dict:
    """Search EDGAR full-text for any keyword in filings."""
    params = {
        "q": f'"{query}"',
        "dateRange": "custom",
        "startdt": "2024-01-01",
        "forms": form_type,
    }
    resp = httpx.get("https://efts.sec.gov/LATEST/search-index", params=params, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    hits = data.get("hits", {}).get("hits", [])[:limit]
    results = [
        {
            "company": h["_source"].get("entity_name", ""),
            "form": h["_source"].get("file_type", ""),
            "filed": h["_source"].get("file_date", ""),
            "description": h["_source"].get("period_of_report", ""),
            "url": f"https://www.sec.gov/Archives/edgar/data/{h['_source'].get('entity_id','')}/{h['_source'].get('file_num','')}"
        }
        for h in hits
    ]
    saved = save_json("sec", f"sec_search_{query.replace(' ','_')}", {"query": query, "results": results})
    return {"status": "ok", "query": query, "results_found": len(results), "saved_json": saved, "results": results}
