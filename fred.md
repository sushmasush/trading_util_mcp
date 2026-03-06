  
  Pre-catalogued series (use directly by name):                                                                                                                                  
                                                                                                                                                                                   ┌───────────────────────────────┬──────────────────┐                                                                                                                           
  │           Ask about           │    Series key    │                                                                                                                           
  ├───────────────────────────────┼──────────────────┤      
  │ Fed funds / interest rate     │ fed_funds_rate   │
  ├───────────────────────────────┼──────────────────┤
  │ 10-year Treasury yield        │ treasury_10y     │
  ├───────────────────────────────┼──────────────────┤
  │ 2-year Treasury yield         │ treasury_2y      │
  ├───────────────────────────────┼──────────────────┤
  │ Yield curve (10Y-2Y spread)   │ yield_curve_10_2 │
  ├───────────────────────────────┼──────────────────┤
  │ Real GDP growth rate          │ real_gdp         │
  ├───────────────────────────────┼──────────────────┤
  │ Real GDP level                │ gdp_now          │
  ├───────────────────────────────┼──────────────────┤
  │ M2 money supply               │ m2_money_supply  │
  ├───────────────────────────────┼──────────────────┤
  │ 5-year inflation expectations │ inflation_exp_5y │
  ├───────────────────────────────┼──────────────────┤
  │ VIX volatility index          │ vix              │
  ├───────────────────────────────┼──────────────────┤
  │ S&P 500 index                 │ sp500            │
  ├───────────────────────────────┼──────────────────┤
  │ US recession indicator        │ us_recession     │
  ├───────────────────────────────┼──────────────────┤
  │ Retail sales                  │ retail_sales     │
  ├───────────────────────────────┼──────────────────┤
  │ Industrial production         │ industrial_prod  │
  ├───────────────────────────────┼──────────────────┤
  │ Housing starts                │ housing_starts   │
  ├───────────────────────────────┼──────────────────┤
  │ Consumer credit               │ consumer_credit  │
  ├───────────────────────────────┼──────────────────┤
  │ WTI crude oil price           │ wti_crude        │
  ├───────────────────────────────┼──────────────────┤
  │ US Dollar index               │ usd_index        │
  └───────────────────────────────┴──────────────────┘

  Example agent questions:
  What is the current fed funds rate and 10-year Treasury yield?
  Show me the yield curve — is it inverted?
  What's the latest VIX and S&P 500 from FRED?
  Fetch WTI crude oil and USD index since 2023
  Is the US in a recession? Show the recession indicator

  Search for anything else (800k+ series):
  Search FRED for "30-year mortgage rate"
  Search FRED for "consumer confidence"
  Search FRED for "natural gas price"
  Then use fred_fetch_custom with the series ID returned.
