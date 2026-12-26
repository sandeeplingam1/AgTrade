# AgTrade

An experimental multi-agent trading systems project, exploring event-driven architecture, market-data ingestion, signal aggregation, portfolio tracking and a FastAPI dashboard.

**Status:** Research prototype (0.3.0). Not a validated investment strategy. The repository contains exchange integration, so running the engine with live credentials can have financial consequences. No profitability, risk reduction or performance is guaranteed.

## Components

| Component | Purpose |
| --- | --- |
| `agtrade/agents` | Signal, market, news, regime, risk, portfolio and execution agents |
| `agtrade/core` | Configuration and event-driven orchestration |
| `agtrade/exchanges` | Exchange integration |
| `agtrade/database` | Local trade data |
| `backend` | FastAPI and WebSocket dashboard service |

## Development

Requires Python 3.11+. Clone and create a local virtual environment:

```sh
git clone https://github.com/sandeeplingam1/AgTrade.git
cd AgTrade
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Review `.env.example` and use a test or simulation environment only for development. Do not commit credentials, expose the dashboard publicly, or connect live trading accounts while testing. Tests should use mocked or paper-trading exchanges.

## Validation priorities

- Deterministic strategy and event processing tests.
- Exchange and order lifecycle tests using mocks.
- Authentication and access controls for dashboard endpoints.
- Reproducible backtesting with transaction costs and out-of-sample evaluation.

No live deployment is recommended without independent validation and appropriate safeguards.
