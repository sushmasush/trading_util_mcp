 ByTicker                                                                                                                                                                                                                                                                                                                                                       
  Filter news and sentiment for specific stocks:                                                                                                                                 
  Get news sentiment for AAPL
  Fetch sentiment for NVDA and TSLA
  Show me news sentiment for MSFT, GOOGL, AMZN

  By Topic

  Filter news by market topic:

  ┌──────────────────────────┬────────────────────────────────────┐
  │        Topic key         │           What it covers           │
  ├──────────────────────────┼────────────────────────────────────┤
  │ earnings                 │ Earnings reports and surprises     │
  ├──────────────────────────┼────────────────────────────────────┤
  │ ipo                      │ IPOs and new listings              │
  ├──────────────────────────┼────────────────────────────────────┤
  │ mergers_and_acquisitions │ M&A deals                          │
  ├──────────────────────────┼────────────────────────────────────┤
  │ financial_markets        │ Broad market news                  │
  ├──────────────────────────┼────────────────────────────────────┤
  │ economy_macro            │ GDP, inflation, jobs data          │
  ├──────────────────────────┼────────────────────────────────────┤
  │ economy_monetary         │ Fed, interest rates, central banks │
  ├──────────────────────────┼────────────────────────────────────┤
  │ economy_fiscal           │ Government spending, tax policy    │
  ├──────────────────────────┼────────────────────────────────────┤
  │ energy_transportation    │ Oil, gas, airlines, shipping       │
  ├──────────────────────────┼────────────────────────────────────┤
  │ finance                  │ Banking, insurance, fintech        │
  ├──────────────────────────┼────────────────────────────────────┤
  │ life_sciences            │ Biotech, pharma, healthcare        │
  ├──────────────────────────┼────────────────────────────────────┤
  │ manufacturing            │ Industrial, automotive             │
  ├──────────────────────────┼────────────────────────────────────┤
  │ real_estate              │ Housing, REITs                     │
  ├──────────────────────────┼────────────────────────────────────┤
  │ retail_wholesale         │ Consumer, e-commerce               │
  ├──────────────────────────┼────────────────────────────────────┤
  │ technology               │ Tech sector broadly                │
  └──────────────────────────┴────────────────────────────────────┘

  Example questions for the agent:

  Fetch news sentiment on earnings topic
  Get Alpha Vantage sentiment for energy and technology sectors
  Show me sentiment for NVDA — is it bullish or bearish?
  Get news about mergers and acquisitions
  Fetch macro economy news sentiment

  What you get back:

  - Article title, source, publish time
  - Overall sentiment: Bullish / Somewhat-Bullish / Neutral / Bearish
  - Sentiment score: -1.0 (very bearish) to +1.0 (very bullish)
  - Per-ticker sentiment if multiple tickers are in the article

  Limit: 25 requests/day on the free tier.
