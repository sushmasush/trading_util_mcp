"""
News aggregation using Alpha Vantage (free key) and RSS feeds (no key).
Alpha Vantage key: https://www.alphavantage.co/support/#api-key
Free RSS: Reuters, Yahoo Finance, Seeking Alpha, MarketWatch, CNBC
"""
import os
import xml.etree.ElementTree as ET
import httpx
from storage.file_store import save_json

AV_BASE = "https://www.alphavantage.co/query"

RSS_FEEDS = {
    "reuters_markets":    "https://feeds.reuters.com/reuters/businessNews",
    "yahoo_finance":      "https://finance.yahoo.com/news/rssindex",
    "marketwatch_top":    "https://feeds.content.dowjones.io/public/rss/mw_topstories",
    "cnbc_markets":       "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=15839069",
    "seeking_alpha":      "https://seekingalpha.com/market_currents.xml",
    "ft_markets":         "https://www.ft.com/rss/home/us",
    "investing_com":      "https://www.investing.com/rss/news.rss",
}

HEADERS = {"User-Agent": "Mozilla/5.0 trading-aggregator"}


def _parse_rss(xml_text: str, source: str, limit: int) -> list[dict]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    items = root.findall(".//item") or root.findall(".//atom:entry", ns)
    results = []
    for item in items[:limit]:
        title = item.findtext("title") or item.findtext("atom:title", namespaces=ns) or ""
        link  = item.findtext("link")  or item.findtext("atom:link", namespaces=ns) or ""
        pubdate = item.findtext("pubDate") or item.findtext("atom:published", namespaces=ns) or ""
        desc  = item.findtext("description") or item.findtext("atom:summary", namespaces=ns) or ""
        results.append({
            "source": source,
            "title": title.strip(),
            "link": link.strip() if isinstance(link, str) else "",
            "published": pubdate.strip(),
            "summary": desc.strip()[:300],
        })
    return results


def fetch_rss_news(sources: list[str] = None, limit_per_feed: int = 10) -> dict:
    """
    Fetch news from free RSS feeds.
    sources: list of keys from RSS_FEEDS. Default: all.
    """
    if sources is None:
        sources = list(RSS_FEEDS.keys())

    all_articles = []
    errors = []
    for src in sources:
        if src not in RSS_FEEDS:
            errors.append(f"Unknown source '{src}'. Available: {list(RSS_FEEDS)}")
            continue
        try:
            resp = httpx.get(RSS_FEEDS[src], headers=HEADERS, timeout=15, follow_redirects=True)
            resp.raise_for_status()
            articles = _parse_rss(resp.text, src, limit_per_feed)
            all_articles.extend(articles)
        except Exception as e:
            errors.append(f"{src}: {e}")

    saved = save_json("news", f"rss_news_{'_'.join(sources[:3])}", {
        "articles": all_articles, "errors": errors
    })
    return {
        "status": "ok",
        "articles_fetched": len(all_articles),
        "errors": errors,
        "saved_json": saved,
        "articles": all_articles,
    }


def fetch_alpha_vantage_news(tickers: list[str] = None, topics: list[str] = None, limit: int = 20) -> dict:
    """
    Fetch market news & sentiment from Alpha Vantage (free 25 req/day).
    tickers: e.g. ["AAPL", "TSLA"]
    topics:  e.g. ["earnings", "ipo", "mergers_and_acquisitions", "financial_markets",
                    "economy_macro", "economy_monetary", "economy_fiscal", "energy_transportation",
                    "finance", "life_sciences", "manufacturing", "real_estate",
                    "retail_wholesale", "technology"]
    """
    key = os.getenv("ALPHA_VANTAGE_API_KEY")
    if not key:
        raise RuntimeError("ALPHA_VANTAGE_API_KEY not set in environment")

    params: dict = {"function": "NEWS_SENTIMENT", "apikey": key, "limit": limit}
    if tickers:
        params["tickers"] = ",".join(t.upper() for t in tickers)
    if topics:
        params["topics"] = ",".join(topics)

    resp = httpx.get(AV_BASE, params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    if "feed" not in data:
        raise RuntimeError(f"Alpha Vantage error: {data.get('Information', data)}")

    articles = [
        {
            "title": a.get("title", ""),
            "url": a.get("url", ""),
            "published": a.get("time_published", ""),
            "source": a.get("source", ""),
            "summary": a.get("summary", "")[:300],
            "overall_sentiment": a.get("overall_sentiment_label", ""),
            "overall_sentiment_score": a.get("overall_sentiment_score", 0),
            "tickers": [
                {"ticker": t["ticker"], "sentiment": t["ticker_sentiment_label"]}
                for t in a.get("ticker_sentiment", [])
            ],
        }
        for a in data["feed"]
    ]

    label = "_".join((tickers or topics or ["all"])[:3])
    saved = save_json("news", f"av_news_{label}", {"articles": articles})
    return {
        "status": "ok",
        "articles_fetched": len(articles),
        "saved_json": saved,
        "articles": articles,
    }


def list_rss_sources() -> list[dict]:
    return [{"key": k, "url": v} for k, v in RSS_FEEDS.items()]
