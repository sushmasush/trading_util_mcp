"""
BLS (Bureau of Labor Statistics) API source.
Register free key: https://data.bls.gov/registrationEngine/
"""
import os
import httpx
from storage.file_store import save_json, save_csv

BLS_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"

# Common series for stock trading context
SERIES_CATALOG = {
    "cpi_all":          ("CUUR0000SA0",  "CPI All Urban Consumers"),
    "cpi_core":         ("CUSR0000SA0L1E", "CPI Core (ex food & energy)"),
    "ppi_final_demand": ("WPUFD49104",   "PPI Final Demand"),
    "unemployment":     ("LNS14000000",  "Unemployment Rate"),
    "nonfarm_payrolls": ("CES0000000001","Nonfarm Payrolls"),
    "avg_hourly_wages": ("CES0500000003","Avg Hourly Earnings All Private"),
    "labor_force_part": ("LNS11300000",  "Labor Force Participation Rate"),
    "jolts_openings":   ("JTS000000000000000JOL", "JOLTS Job Openings"),
}


def _build_payload(series_ids: list[str], start_year: str, end_year: str) -> dict:
    payload: dict = {
        "seriesid": series_ids,
        "startyear": start_year,
        "endyear": end_year,
        "catalog": True,
        "calculations": True,
        "annualaverage": False,
    }
    key = os.getenv("BLS_API_KEY")
    if key:
        payload["registrationkey"] = key
    return payload


def fetch_series(series_keys: list[str], start_year: str, end_year: str) -> dict:
    """Fetch BLS series by key names from SERIES_CATALOG."""
    selected = {}
    for k in series_keys:
        if k not in SERIES_CATALOG:
            raise ValueError(f"Unknown series key '{k}'. Available: {list(SERIES_CATALOG)}")
        sid, label = SERIES_CATALOG[k]
        selected[sid] = label

    payload = _build_payload(list(selected.keys()), start_year, end_year)
    resp = httpx.post(BLS_URL, json=payload, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    if data.get("status") != "REQUEST_SUCCEEDED":
        msgs = data.get("message", [])
        raise RuntimeError(f"BLS API error: {msgs}")

    result = {"meta": {"source": "BLS", "start": start_year, "end": end_year}, "series": {}}
    rows_for_csv = []

    for s in data["Results"]["series"]:
        sid = s["seriesID"]
        label = selected.get(sid, sid)
        observations = [
            {
                "year": d["year"],
                "period": d["period"],
                "period_name": d["periodName"],
                "value": d["value"],
                "footnotes": [f["text"] for f in d.get("footnotes", []) if f],
            }
            for d in s.get("data", [])
        ]
        result["series"][sid] = {
            "label": label,
            "catalog": s.get("catalog", {}),
            "data": observations,
        }
        for obs in observations:
            rows_for_csv.append({"series_id": sid, "label": label, **obs})

    saved_json = save_json("bls", f"bls_{'_'.join(series_keys)}", result)
    saved_csv  = save_csv("bls", f"bls_{'_'.join(series_keys)}", rows_for_csv)

    return {
        "status": "ok",
        "series_fetched": list(selected.values()),
        "saved_json": saved_json,
        "saved_csv": saved_csv,
        "latest_values": {
            sid: (s["data"][0]["value"] if s["data"] else "N/A")
            for sid, s in result["series"].items()
        },
    }


def list_available_series() -> list[dict]:
    return [{"key": k, "series_id": v[0], "label": v[1]} for k, v in SERIES_CATALOG.items()]
