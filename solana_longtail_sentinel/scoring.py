"""Transparent, rule-based risk/opportunity scoring.

No black box: every point added or removed carries a human-readable
reason tied to a CoinGecko or Solana RPC figure, so a judge (or user)
can audit exactly why the agent flagged a token.
"""
from __future__ import annotations

STABLES = {"usdt", "usdc", "usds", "dai", "pyusd", "usdg", "fdusd", "usde",
           "usd1", "usdy", "sofi", "sofid", "usdh", "eurc"}
# Bridged / wrapped / multi-chain majors that CoinGecko lists under the
# Solana ecosystem category but are not Solana-native long-tail tokens.
EXCLUDE = {"cbbtc", "wbtc", "weth", "aave", "cake", "inj", "link", "uni",
           "ondo", "solvbtc", "fbtc", "susde", "ustb", "jaaa", "syrupusdc", "xaut", "paxg", "steth", "weeth", "rseth", "ezeth"}


def _f(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def score_market(coin: dict) -> dict:
    """Score one CoinGecko /coins/markets row. Returns score 0-100 + reasons."""
    symbol = (coin.get("symbol") or "").lower()
    price = _f(coin.get("current_price"))
    mcap = _f(coin.get("market_cap"))
    vol = _f(coin.get("total_volume"))
    ch1h = _f(coin.get("price_change_percentage_1h_in_currency"))
    ch24 = _f(coin.get("price_change_percentage_24h_in_currency",
                         coin.get("price_change_percentage_24h")))
    ch7d = _f(coin.get("price_change_percentage_7d_in_currency"))
    ath_ch = _f(coin.get("ath_change_percentage"))
    reasons: list[str] = []
    flags: list[str] = []
    score = 50.0

    if symbol in STABLES:
        return {"score": 50, "verdict": "stablecoin", "reasons": ["stablecoin — skipped"],
                "flags": [], "momentum": 0.0}

    # Liquidity: volume / market cap is the long-tail survival signal.
    if mcap > 0:
        turnover = vol / mcap
        if turnover >= 0.20:
            score += 15; reasons.append(f"deep liquidity: 24h volume is {turnover:.0%} of market cap")
        elif turnover >= 0.05:
            score += 8; reasons.append(f"healthy turnover {turnover:.0%} of market cap")
        elif turnover < 0.01:
            score -= 18; flags.append(f"thin liquidity: 24h volume only {turnover:.2%} of market cap")
        elif turnover < 0.03:
            score -= 8; flags.append(f"low turnover {turnover:.1%} of market cap")

    # Size: long-tail but not dust.
    if mcap >= 1_000_000_000:
        score += 10; reasons.append("large cap (>$1B) — established")
    elif mcap >= 100_000_000:
        score += 6; reasons.append("mid cap ($100M+)")
    elif mcap >= 10_000_000:
        score += 2; reasons.append("small cap ($10M+) — true long tail")
    elif mcap > 0:
        score -= 10; flags.append(f"micro cap ${mcap:,.0f} — manipulation risk")

    # Momentum: aligned moves beat one-candle spikes.
    momentum = ch24
    if ch1h > 0 and ch24 > 0 and ch7d > 0:
        score += 10; reasons.append(f"aligned uptrend 1h {ch1h:+.1f}% / 24h {ch24:+.1f}% / 7d {ch7d:+.1f}%")
    elif ch24 <= -15:
        score -= 12; flags.append(f"sharp 24h drop {ch24:.1f}% — falling knife until it bases")
    elif ch24 >= 30:
        score -= 6; flags.append(f"vertical 24h move {ch24:+.1f}% — chase risk, wait for a base")
    elif 3 <= ch24 < 30:
        score += 6; reasons.append(f"strong but not vertical 24h move {ch24:+.1f}%")

    if ath_ch <= -90:
        score -= 6; flags.append(f"{ath_ch:.0f}% below ATH — structurally broken unless revived")
    elif ath_ch >= -20:
        score += 5; reasons.append(f"near ATH ({ath_ch:.0f}%) — price discovery zone")

    if price > 0 and price < 0.000001:
        flags.append("sub-micro price — check supply inflation before sizing")

    score = max(0.0, min(100.0, score))
    verdict = ("watchlist" if score >= 65 else
               "neutral" if score >= 45 else "avoid")
    return {"score": round(score), "verdict": verdict, "reasons": reasons,
            "flags": flags, "momentum": momentum}


def score_onchain(mint_info: dict | None, largest: list, supply_ui: float | None) -> dict:
    """Onchain risk from Solana RPC: authorities + holder concentration."""
    reasons, flags = [], []
    delta = 0
    if not mint_info or not mint_info.get("parsed"):
        return {"delta": 0, "reasons": [], "flags": ["mint account not parsed (Token-2022 or missing)"]}
    if mint_info["mint_authority_live"]:
        delta -= 20; flags.append("mint authority still live — supply can be inflated")
    else:
        delta += 8; reasons.append("mint authority renounced — supply is fixed")
    if mint_info["freeze_authority_live"]:
        delta -= 12; flags.append("freeze authority live — wallets can be frozen")
    else:
        delta += 4; reasons.append("no freeze authority")
    if largest and supply_ui:
        top = sum(_f(a.get("uiAmount")) for a in largest[:5])
        share = top / supply_ui if supply_ui else 0
        if share >= 0.50:
            delta -= 15; flags.append(f"top-5 token accounts hold {share:.0%} of supply — exit liquidity risk")
        elif share >= 0.30:
            delta -= 6; flags.append(f"top-5 token accounts hold {share:.0%} of supply")
        else:
            delta += 5; reasons.append(f"top-5 token accounts hold only {share:.0%} of supply")
    return {"delta": delta, "reasons": reasons, "flags": flags}
