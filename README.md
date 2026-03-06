# Trading Aggregator MCP

A local AI-powered financial research assistant. It runs an MCP (Model Context Protocol) server that pulls free public market data from multiple sources, saves reports to disk, and lets you query everything in plain English through a conversational agent running on Groq or Ollama.

---

## What It Does

You ask questions like:
- *"What is the latest unemployment rate?"*
- *"Is the yield curve inverted?"*
- *"Get the last 3 SEC filings for NVDA"*
- *"What companies are reporting earnings this week?"*
- *"Fetch news sentiment for TSLA and MSFT"*

The agent figures out which tool to call, fetches real data from the source, saves it locally as JSON and CSV, and gives you a plain-English summary.

---

## Data Sources (all free, no credit card)

| Source | What you get | Key needed |
|--------|-------------|------------|
| **BLS** (Bureau of Labor Statistics) | CPI, unemployment, payrolls, PPI, wages | Optional |
| **FRED** (Federal Reserve) | Interest rates, yields, VIX, GDP, M2, oil, USD index | Yes (free) |
| **SEC EDGAR** | 10-K, 10-Q, 8-K filings for any public company | No |
| **RSS Feeds** | Reuters, Yahoo Finance, CNBC, MarketWatch, FT | No |
| **Alpha Vantage** | News sentiment scored per ticker and topic | Yes (free) |
| **yfinance** | Earnings calendar, financials, EPS history | No |

---

## Architecture

```
You (terminal)
  └── agent.py          LangGraph ReAct agent (Groq or Ollama)
        └── mcp_server.py     FastMCP server over SSE (HTTP) or stdio
              ├── src/bls.py
              ├── src/fred.py
              ├── src/sec_edgar.py
              ├── src/news.py
              └── src/earnings.py
                    └── data/    All reports saved as JSON + CSV
```

The agent uses a text-based ReAct loop (Thought → Action → Observation) that works with any LLM — no native tool-calling API required.

---

## Requirements

- Python 3.10+
- Ollama installed locally (optional, only if not using Groq)

---

## Step-by-Step Setup

### Step 1 — Clone or navigate to the project

```bash
cd C:\Personal\trading\aggregators
```

### Step 2 — Create a virtual environment (recommended)

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
```

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Get your free API keys

You need these before the agent can fetch data:

**FRED API key** (required for interest rates, yields, VIX, GDP, etc.)
1. Go to https://fredaccount.stlouisfed.org/login/secure/
2. Create a free account
3. Go to My Account → API Keys → Request API Key

**Groq API key** (required if using Groq as your LLM — recommended)
1. Go to https://console.groq.com
2. Create a free account
3. Go to API Keys → Create API Key

**Alpha Vantage API key** (required for news sentiment)
1. Go to https://www.alphavantage.co/support/#api-key
2. Fill in the form — key is emailed instantly, no credit card

**BLS API key** (optional — works without it, key just increases rate limits)
1. Go to https://data.bls.gov/registrationEngine/

### Step 5 — Configure your environment

Copy the example file:

```bash
cp .env.example .env
```

Open `.env` and fill in your keys:

```env
# LLM
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_key_here
GROQ_MODEL=meta-llama/llama-4-maverick-17b-128e-instruct

# Data APIs
FRED_API_KEY=your_fred_key_here
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key_here

# BLS (optional)
# BLS_API_KEY=your_bls_key_here

# MCP server
MCP_TRANSPORT=sse
MCP_HOST=127.0.0.1
MCP_PORT=8000
```

### Step 6 — Start the MCP server

Open a terminal and run:

```bash
python mcp_server.py
```

You should see:
```
Trading Aggregator MCP running at http://127.0.0.1:8000/sse
```

Keep this terminal open. The server must stay running while you use the agent.

### Step 7 — Start the agent

Open a **second terminal** and run:

```bash
python agent.py
```

You should see:
```
Connecting to MCP server at http://127.0.0.1:8000/sse
Loaded 16 MCP tools: [bls_list_series, bls_fetch, ...]
Trading Research Agent ready (groq: meta-llama/llama-4-maverick-17b-128e-instruct)
Type 'quit' / 'exit' to stop. Type 'tools' to list tools.

You:
```

You are now ready to ask questions.

---

## Usage

### Basic questions

```
You: What is the latest unemployment rate?
You: Show me the 10-year Treasury yield since 2022
You: Is the yield curve inverted?
You: What is the current VIX?
You: Get WTI crude oil price and the US dollar index
```

### Earnings and filings

```
You: What companies are reporting earnings this week?
You: Get AAPL income statement and balance sheet
You: Show TSLA historical earnings surprises
You: Fetch the last 5 SEC filings for MSFT (10-K and 8-K)
You: Search SEC filings for "share buyback"
```

### News

```
You: Get the latest financial news from Reuters and CNBC
You: Fetch news sentiment for NVDA and AMD
You: Show me news about mergers and acquisitions
You: Get macro economy news sentiment
```

### FRED searches

```
You: Search FRED for 30-year mortgage rate
You: Fetch M2 money supply and consumer credit
You: Show me the recession indicator
You: Get housing starts data since 2020
```

### Manage saved reports

```
You: List all downloaded reports
You: List all BLS reports
You: Read the latest FRED report
```

### Special commands

| Command | What it does |
|---------|-------------|
| `tools` | List all 16 available tools |
| `quit` or `exit` | Stop the agent |

---

## Choosing a Model

### Groq (recommended — fast, free tier)

Change `GROQ_MODEL` in `.env` or pass `--model` flag:

| Model | Best for |
|-------|----------|
| `meta-llama/llama-4-maverick-17b-128e-instruct` | Best quality, 500K context |
| `openai/gpt-oss-120b` | Largest model, strongest reasoning |
| `llama-3.3-70b-versatile` | Reliable, good for complex queries |
| `llama-3.1-8b-instant` | Fastest fallback when rate limited |
| `qwen/qwen3-32b` | Strong structured output |

Switch model without editing `.env`:
```bash
python agent.py --model openai/gpt-oss-120b
python agent.py --model llama-3.1-8b-instant
```

### Ollama (fully local, no internet for LLM)

```bash
python agent.py --provider ollama --model mistral:latest
```

Note: Not all Ollama models follow the ReAct format reliably. `mistral:latest` works best from common local models.

---

## Configuration Reference

### MCP Server options

```bash
python mcp_server.py --transport sse    # HTTP/SSE (default)
python mcp_server.py --transport stdio  # stdio (for Claude Desktop etc.)
python mcp_server.py --host 0.0.0.0 --port 9000
```

| Variable | Default | Description |
|----------|---------|-------------|
| `MCP_TRANSPORT` | `sse` | `sse` or `stdio` |
| `MCP_HOST` | `127.0.0.1` | Bind address |
| `MCP_PORT` | `8000` | Port number |

### Agent options

```bash
python agent.py --provider groq
python agent.py --provider ollama --model mistral:latest
python agent.py --max-steps 15        # allow more reasoning steps
python agent.py --debug               # print raw model output
```

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `groq` | `groq` or `ollama` |
| `GROQ_MODEL` | `meta-llama/llama-4-maverick-17b-128e-instruct` | Groq model |
| `OLLAMA_MODEL` | `mistral:latest` | Ollama model |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server |
| `AGENT_MAX_STEPS` | `10` | Max ReAct iterations per query |

---

## Saved Data

Every fetch saves files to `data/` automatically:

```
data/
├── bls/         JSON + CSV  — BLS economic reports
├── fred/        JSON + CSV  — FRED series observations
├── sec/         JSON        — SEC filing indexes
├── news/        JSON        — RSS articles and sentiment
└── earnings/    JSON + CSV  — Earnings calendar and financials
```

Files are timestamped: `bls_unemployment_20260306_100719.json`

---

## All 16 MCP Tools

| Tool | Source | Description |
|------|--------|-------------|
| `bls_list_series` | BLS | List available BLS series |
| `bls_fetch` | BLS | Fetch CPI, unemployment, payrolls, PPI, wages |
| `fred_list_series` | FRED | List pre-catalogued FRED series |
| `fred_fetch` | FRED | Fetch from catalogued series |
| `fred_search` | FRED | Search 800k+ series by keyword |
| `fred_fetch_custom` | FRED | Fetch any series by raw FRED ID |
| `sec_fetch_filings` | SEC EDGAR | Get filings for a ticker |
| `sec_search_filings` | SEC EDGAR | Full-text search across all filings |
| `news_list_sources` | — | List RSS feed sources |
| `news_fetch_rss` | RSS | Fetch from Reuters, CNBC, Yahoo, MarketWatch, FT |
| `news_fetch_sentiment` | Alpha Vantage | News + sentiment scores by ticker or topic |
| `earnings_calendar` | Nasdaq | Upcoming earnings announcements |
| `earnings_financials` | yfinance | Full financials for a ticker |
| `earnings_history` | yfinance | Historical EPS surprises |
| `reports_list` | Local | List saved reports in data/ |
| `reports_read` | Local | Read a saved report by path |

---

## Troubleshooting

**"FRED_API_KEY not set"**
Restart the MCP server after editing `.env`. The server reads env vars at startup.

**Agent gives fake/hallucinated data**
Run with `--debug` to see raw model output. If the model isn't following the Thought/Action format, try a larger model like `openai/gpt-oss-120b`.

**Rate limit errors on Groq**
Switch to a faster/higher-limit model:
```bash
python agent.py --model llama-3.1-8b-instant
```

**MCP server connection refused**
Make sure `python mcp_server.py` is running in a separate terminal before starting the agent.

**Groq tool_use_failed error**
The agent uses text-based ReAct, not native tool calling — this error should not occur. If it does, ensure you are running the latest `agent.py`.
