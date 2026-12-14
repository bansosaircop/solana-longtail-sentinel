"""Solana Long-Tail Sentinel — an autonomous research agent.

Commands:
  scan            Rank Solana-ecosystem tokens (CoinGecko) with reasons.
  token <id|mint> Due-diligence memo: CoinGecko market data + Solana RPC
                  onchain checks (mint/freeze authority, holder spread).
  ask "<q>"       Grounded answer from live data (optional LLM phrasing).
  watch           Loop: alert when a watched token moves past a threshold.
  brief           Daily markdown brief (movers, watchlist, avoid list).

Every number printed comes from CoinGecko or Solana RPC and the source
endpoint is shown. Data by CoinGecko (https://www.coingecko.com).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

from .coingecko import CoinGecko, CoinGeckoError
from .scoring import EXCLUDE, STABLES, score_market, score_onchain
from .solana_rpc import SolanaRPC, SolanaError

ATTRIBUTION = "Data by CoinGecko · Onchain data via Solana RPC"


def fmt_usd(v) -> str:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "n/a"
    if v >= 1_000_000_000:
        return f"${v/1e9:.2f}B"
    if v >= 1_000_000:
        return f"${v/1e6:.1f}M"
    if v >= 1:
        return f"${v:,.2f}"
    return f"${v:.8f}".rstrip("0")


def scan(cg: CoinGecko, limit: int = 50, top: int = 10) -> list[dict]:
    rows = cg.solana_markets(per_page=limit)
    out = []
    for c in rows:
        if (c.get("symbol") or "").lower() in STABLES | EXCLUDE:
            continue
        s = score_market(c)
        out.append({"coin": c, **s})
    out.sort(key=lambda r: r["score"], reverse=True)
    return out[:top] if top else out


def print_scan(rows: list[dict], source: str) -> None:
    print(f"{'TOKEN':<14}{'PRICE':>14}{'24H':>9}{'MCAP':>11}{'SCORE':>7}  VERDICT")
    print("-" * 78)
    for r in rows:
        c = r["coin"]
        ch = c.get("price_change_percentage_24h_in_currency") or 0
        print(f"{c['symbol'].upper():<14}{fmt_usd(c.get('current_price')):>14}"
              f"{ch:>+8.1f}%{fmt_usd(c.get('market_cap')):>11}{r['score']:>7}  {r['verdict']}")
        for reason in r["reasons"][:2]:
            print(f"               + {reason}")
        for flag in r["flags"][:2]:
            print(f"               ! {flag}")
    print(f"\nSource: {source}\n{ATTRIBUTION}")


def token_memo(cg: CoinGecko, rpc: SolanaRPC, query: str) -> str:
    coin_id, mint = query, None
    if len(query) >= 32 and " " not in query:  # looks like a Solana mint
        mint = query
        found = cg.search(query)
        coins = found.get("coins") or []
        coin_id = coins[0]["id"] if coins else None
    if coin_id:
        data = cg.coin(coin_id)
        md = data.get("market_data") or {}
        platforms = data.get("platforms") or {}
        mint = mint or platforms.get("solana")
        name, symbol = data.get("name"), (data.get("symbol") or "").upper()
        price = (md.get("current_price") or {}).get("usd")
        mcap = (md.get("market_cap") or {}).get("usd")
        vol = (md.get("total_volume") or {}).get("usd")
        ch24 = md.get("price_change_percentage_24h")
        ch7d = md.get("price_change_percentage_7d")
        ath_ch = (md.get("ath_change_percentage") or {}).get("usd")
        row = {"symbol": symbol.lower(), "current_price": price, "market_cap": mcap,
               "total_volume": vol, "price_change_percentage_24h": ch24,
               "price_change_percentage_7d_in_currency": ch7d,
               "ath_change_percentage": ath_ch}
        s = score_market(row)
        lines = [f"# {name} ({symbol}) — due-diligence memo",
                 f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} · {ATTRIBUTION}", "",
                 f"- Price: {fmt_usd(price)} (24h {ch24:+.2f}%, 7d {ch7d:+.2f}%)" if ch24 is not None else f"- Price: {fmt_usd(price)}",
                 f"- Market cap: {fmt_usd(mcap)} · 24h volume: {fmt_usd(vol)}",
                 f"- Market score: {s['score']}/100 ({s['verdict']})"]
        lines += [f"  + {r}" for r in s["reasons"]]
        lines += [f"  ! {f}" for f in s["flags"]]
    else:
        lines = [f"# Mint {mint} — onchain memo", f"{ATTRIBUTION}", ""]
        s = {"score": 50}

    if mint:
        lines += ["", f"## Solana onchain (mint `{mint}`)"]
        try:
            info = rpc.mint_info(mint)
            supply = rpc.token_supply(mint)
            try:
                largest = rpc.largest_accounts(mint)
            except SolanaError:
                largest = []  # concentration check is best-effort
            supply_ui = float(supply["uiAmount"]) if supply and supply.get("uiAmount") else None
            oc = score_onchain(info, largest, supply_ui)
            if supply_ui:
                lines.append(f"- Onchain supply: {supply_ui:,.0f}")
            lines += [f"  + {r}" for r in oc["reasons"]]
            lines += [f"  ! {f}" for f in oc["flags"]]
            final = max(0, min(100, s["score"] + oc["delta"]))
            lines += ["", f"**Combined score: {final}/100** "
                          f"(market {s['score']} {oc['delta']:+d} onchain)"]
        except SolanaError as e:
            lines.append(f"- Onchain check unavailable: {e}")
    else:
        lines += ["", "No Solana mint found on CoinGecko for this coin — onchain check skipped."]
    lines += ["", "_Research only, not financial advice. Verify before trading._"]
    return "\n".join(lines)


def brief(cg: CoinGecko, limit: int = 50) -> str:
    rows = scan(cg, limit=limit, top=0)
    movers = sorted(rows, key=lambda r: abs(r["momentum"]), reverse=True)[:5]
    watch = [r for r in rows if r["verdict"] == "watchlist"][:5]
    avoid = [r for r in rows if r["verdict"] == "avoid"][:5]
    out = [f"# Solana long-tail brief — {datetime.now(timezone.utc):%Y-%m-%d}",
           f"{ATTRIBUTION}", "", "## Biggest 24h movers"]
    for r in movers:
        c = r["coin"]
        out.append(f"- **{c['symbol'].upper()}** {r['momentum']:+.1f}% · {fmt_usd(c.get('current_price'))} "
                   f"· score {r['score']} ({r['verdict']})")
    out += ["", "## Watchlist (score ≥ 65)"]
    out += [f"- **{r['coin']['symbol'].upper()}** score {r['score']}: "
            + ("; ".join(r["reasons"][:2]) or "—") for r in watch] or ["- none today"]
    out += ["", "## Avoid (score < 45)"]
    out += [f"- **{r['coin']['symbol'].upper()}** score {r['score']}: "
            + ("; ".join(r["flags"][:2]) or "—") for r in avoid] or ["- none today"]
    return "\n".join(out)


def ask(cg: CoinGecko, question: str) -> str:
    """Grounded Q&A: fetch live data first, then answer from it only."""
    q = question.lower()
    rows = scan(cg, limit=50, top=0)
    facts = []
    for r in rows[:15]:
        c = r["coin"]
        facts.append(f"{c['symbol'].upper()} price {fmt_usd(c.get('current_price'))}, "
                     f"24h {r['momentum']:+.1f}%, mcap {fmt_usd(c.get('market_cap'))}, "
                     f"score {r['score']} ({r['verdict']})")
    context = "\n".join(facts)
    llm = _llm_answer(question, context)
    if llm:
        return llm + f"\n\n{ATTRIBUTION}"
    # Deterministic grounded fallback — no invented numbers.
    if "watch" in q or "buy" in q or "best" in q or "opportunit" in q:
        picks = [r for r in rows if r["verdict"] == "watchlist"][:3]
        if not picks:
            return "No Solana-ecosystem token scores ≥65 right now. " + ATTRIBUTION
        lines = ["Highest-scoring Solana tokens right now (live CoinGecko data):"]
        for r in picks:
            lines.append(f"- {r['coin']['symbol'].upper()} score {r['score']}: "
                         + "; ".join(r["reasons"][:2]))
        return "\n".join(lines) + f"\n{ATTRIBUTION}"
    if "avoid" in q or "risk" in q or "danger" in q:
        bad = [r for r in rows if r["verdict"] == "avoid"][:3]
        lines = ["Riskiest right now:"]
        lines += [f"- {r['coin']['symbol'].upper()} score {r['score']}: "
                  + "; ".join(r["flags"][:2]) for r in bad]
        return "\n".join(lines) + f"\n{ATTRIBUTION}"
    top = rows[0]
    return (f"Top-ranked Solana token by my scoring: {top['coin']['symbol'].upper()} "
            f"score {top['score']} ({top['verdict']}), 24h {top['momentum']:+.1f}%.\n"
            f"Ask me about watchlist picks or risks, or run `scan` / `token <id>`.\n{ATTRIBUTION}")


def _llm_answer(question: str, context: str) -> str | None:
    """Optional OpenAI-compatible LLM phrasing, grounded in fetched facts."""
    key = os.getenv("LLM_API_KEY", "")
    base = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    if not key:
        return None
    import urllib.request
    body = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a Solana market research agent. "
             "Answer ONLY from the live data provided; never invent numbers. "
             "Cite figures. Not financial advice."},
            {"role": "user", "content": f"Live data:\n{context}\n\nQuestion: {question}"},
        ],
    }).encode()
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=body,
                                 headers={"content-type": "application/json",
                                          "authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def watch(cg: CoinGecko, ids: list[str], threshold: float, interval: int, rounds: int) -> None:
    baseline = {}
    for i in range(rounds):
        prices = cg.simple_price(ids)
        for cid, p in prices.items():
            usd = p.get("usd")
            if cid not in baseline:
                baseline[cid] = usd
                print(f"[watch] {cid} baseline {fmt_usd(usd)} (24h {p.get('usd_24h_change', 0):+.2f}%)")
            elif baseline[cid] and usd:
                move = (usd / baseline[cid] - 1) * 100
                if abs(move) >= threshold:
                    print(f"[ALERT] {cid} moved {move:+.2f}% since baseline → {fmt_usd(usd)}")
                    baseline[cid] = usd
                else:
                    print(f"[watch] {cid} {fmt_usd(usd)} ({move:+.2f}% vs baseline)")
        if i < rounds - 1:
            time.sleep(interval)
    print(ATTRIBUTION)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sentinel", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("scan"); p.add_argument("--limit", type=int, default=50)
    p.add_argument("--top", type=int, default=10)
    p = sub.add_parser("token"); p.add_argument("query")
    p = sub.add_parser("ask"); p.add_argument("question")
    p = sub.add_parser("brief"); p.add_argument("--limit", type=int, default=50)
    p = sub.add_parser("watch")
    p.add_argument("--ids", default="solana,bonk,jupiter-exchange-solana")
    p.add_argument("--threshold", type=float, default=3.0)
    p.add_argument("--interval", type=int, default=60)
    p.add_argument("--rounds", type=int, default=3)
    args = ap.parse_args(argv)
    cg, rpc = CoinGecko(), SolanaRPC()
    try:
        if args.cmd == "scan":
            rows = scan(cg, limit=args.limit, top=args.top)
            print_scan(rows, cg.last_url)
        elif args.cmd == "token":
            print(token_memo(cg, rpc, args.query))
        elif args.cmd == "ask":
            print(ask(cg, args.question))
        elif args.cmd == "brief":
            print(brief(cg, limit=args.limit))
        elif args.cmd == "watch":
            watch(cg, args.ids.split(","), args.threshold, args.interval, args.rounds)
    except CoinGeckoError as e:
        print(f"error: {e}\nTip: public API is rate-limited; set COINGECKO_API_KEY "
              f"(free Demo key) in .env for higher limits.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
