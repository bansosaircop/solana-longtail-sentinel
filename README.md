# Solana Long-Tail Sentinel

**An autonomous research agent for Solana's long tail — every score explained, every number traceable to live CoinGecko data and Solana onchain state.**

Built 13–15 Dec 2026 during the [Long Tail hackathon](https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/) (Superteam × CoinGecko API), AI Agents track. Built from scratch during the hackathon window; no prior project.

Data by [CoinGecko](https://www.coingecko.com).

## The problem

Solana has millions of tokens beyond the top 100. Screening them by hand means juggling price charts, liquidity, holder concentration and mint-authority checks across five tabs — and most "AI agents" just invent numbers. Sentinel does the screening autonomously and shows its work: each token gets a 0–100 score with the exact reasons and red flags behind it.

## What it does

| Command | What the agent does |
|---|---|
| `scan` | Ranks the top 50 Solana-ecosystem tokens (CoinGecko category) by a transparent score: liquidity turnover, market-cap tier, 1h/24h/7d momentum alignment, distance from ATH. Stablecoins and bridged/wrapped majors are filtered out so the long tail actually surfaces. |
| `token <id\|mint>` | Due-diligence memo: CoinGecko price/mcap/volume/momentum **plus** Solana RPC onchain checks — mint authority live or renounced, freeze authority, real onchain supply, top-5 holder concentration — combined into one auditable score. |
| `ask "<question>"` | Grounded Q&A. The agent fetches live data first and answers only from it (deterministic by default; optional OpenAI-compatible LLM phrasing via env, same grounded facts). |
| `brief` | Daily markdown brief: biggest movers, watchlist (score ≥ 65), avoid list (score < 45), each with reasons. |
| `watch` | Monitoring loop: polls CoinGecko prices and alerts when a watched token moves past your threshold. |

![scan](docs/screenshots/scan.png)
![token memo](docs/screenshots/token-memo.png)
![ask](docs/screenshots/ask.png)

Sample output: [`docs/sample-brief.md`](docs/sample-brief.md).

## Quick start (no API key needed)

Requires Python 3.10+. Zero third-party dependencies — standard library only.

```bash
git clone <this-repo>
cd solana-longtail-sentinel
python3 sentinel.py scan
python3 sentinel.py token bonk
python3 sentinel.py ask "what should I watch on Solana today?"
python3 sentinel.py brief
python3 sentinel.py watch --ids solana,bonk --threshold 3 --rounds 10 --interval 60
```

It runs keyless on CoinGecko's public API (rate-limited). For higher limits, copy `.env.example` to `.env` and add a free CoinGecko Demo key, a Pro/Analyst key, a custom Solana RPC, or an LLM key for `ask` phrasing. Keys are read from the environment — never commit real keys.

Run the tests (offline, no network):

```bash
python3 -m pytest tests/ -q   # or run the test functions directly
```

## How CoinGecko API is used

CoinGecko data is the core of the product — the agent has no other market data source:

- `GET /coins/markets?category=solana-ecosystem` — universe, price, market cap, 24h volume, 1h/24h/7d change, ATH distance. This drives `scan`, `brief` and `ask`.
- `GET /coins/{id}` — token memo market data + the Solana mint address from `platforms.solana`, which is then verified onchain.
- `GET /simple/price` — `watch` monitoring loop (price, 24h change, volume, market cap).
- `GET /search` — resolve a raw Solana mint address to a CoinGecko coin.
- Auth modes supported: public (no key), Demo key (`x-cg-demo-api-key`), Pro/Analyst key (`x-cg-pro-api-key` on the pro-api host), with 429 backoff. Attribution ("Data by CoinGecko") is printed on every output.

## How Solana is used

The agent reads live Solana mainnet state via JSON-RPC (read-only, no signing, no funds at risk):

- `getAccountInfo` on the SPL mint — parses mint/freeze authority flags directly from account data. A live mint authority (−20) or freeze authority (−12) is the classic long-tail rug vector; renounced authorities score positively.
- `getTokenSupply` — real onchain supply, cross-checked in the memo.
- `getTokenLargestAccounts` — top-5 holder concentration; ≥50% of supply in five accounts is flagged as exit-liquidity risk.

So a token can look fine on price alone and still get downgraded by its onchain reality — e.g. BONK scores 58 on market data but 70 combined, because its mint authority is renounced and there is no freeze authority.

## Scoring, briefly

Base 50. Liquidity turnover (volume/mcap) ±18, size tier −10…+10, momentum alignment −12…+10, ATH distance −6…+5, onchain authorities/concentration −47…+17. Every adjustment emits a human-readable reason or flag — see `solana_longtail_sentinel/scoring.py`. Research only, not financial advice.

## Project layout

```
sentinel.py                          CLI entry point
solana_longtail_sentinel/
  agent.py                           commands: scan / token / ask / brief / watch
  coingecko.py                       CoinGecko client (public / Demo / Pro)
  solana_rpc.py                      Solana JSON-RPC client + mint parser
  scoring.py                         transparent scoring rules
tests/test_scoring.py                offline unit tests
docs/                                screenshots, sample brief, demo script
```

## License

MIT
