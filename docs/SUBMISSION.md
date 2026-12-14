# Submission package — Long Tail: AI Agents with Coingecko Data

Listing: https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/
Deadline: **15 Dec 2026, 23:59 UTC = 16 Dec 2026, 06:59 WIB**. Results 22 Dec 2026.
Prizes: 1st $3,000 USDC + 1-yr CoinGecko Lite · 2nd $2,000 + Lite · 3rd $1,250 + Lite · 4th/5th 1-yr Analyst plan (no USDC).

## Fields to paste into the Superteam Earn submission form

**Project name:** Solana Long-Tail Sentinel

**One-liner:** An autonomous research agent that screens Solana's long-tail tokens with live CoinGecko data + onchain authority/holder checks — every score explained, every number traceable.

**Live app / demo link:** (link the public GitHub repo — no UI, it's an agent/CLI, which the listing explicitly allows)

**GitHub repo:** https://github.com/bansosairdrop/solana-longtail-sentinel  ← create + push first (steps below)

**Demo video:** (YouTube/Loom/X link, ≤3 min, anyone-with-link — script in `docs/DEMO_SCRIPT.md`)

**Description (paste):**

Solana's long tail is where the opportunity and the rugs both live, and screening it by hand means five tabs per token. Solana Long-Tail Sentinel is an autonomous research agent that does that screening end to end and shows its work.

It pulls the Solana-ecosystem universe from CoinGecko (price, market cap, volume, 1h/24h/7d momentum, ATH distance), filters out stablecoins and bridged majors, and ranks tokens with a transparent 0–100 score — every point carries a human-readable reason or red flag. For any token or raw mint address it writes a due-diligence memo that combines CoinGecko market data with live Solana RPC checks: is the mint authority renounced, is there a freeze authority, what is the real onchain supply, and how concentrated are the top-5 holders. It answers questions grounded only in freshly fetched data (never invented numbers), produces a daily movers/watchlist/avoid brief, and runs a watch loop that alerts on threshold moves.

How CoinGecko API is used: CoinGecko is the sole market-data core — /coins/markets (category=solana-ecosystem) drives scan/brief/ask, /coins/{id} supplies memo data and the Solana mint address, /simple/price powers the watch loop, /search resolves mint addresses. Public, Demo-key and Pro/Analyst-key modes supported with rate-limit backoff; attribution on every output.

How Solana is used: read-only mainnet JSON-RPC — getAccountInfo parses SPL mint/freeze authority flags, getTokenSupply verifies supply, getTokenLargestAccounts measures holder concentration. A token that looks fine on price gets downgraded if its onchain authorities are still live.

Built from scratch 13–15 Dec 2026 during the hackathon. Zero dependencies (Python standard library), runs keyless, judge can run it from the README in under a minute.

**Team X handles:** @Megalodon170 (adjust if needed)

## What the user must do (in order)

1. **Register** on Superteam Earn (email auth), complete profile, add Solana payout wallet. KYC only if you win.
2. **Create the GitHub repo** (public) named `solana-longtail-sentinel` under bansosairdrop, then push the prepared local repo:
   ```bash
   cd ~/workspace/superteam-longtail
   git remote add origin https://github.com/bansosairdrop/solana-longtail-sentinel.git
   git push -u origin main
   ```
   (Create the empty repo on github.com first — no README/license init, to avoid conflicts.)
3. **Record the demo video** ≤3 min following `docs/DEMO_SCRIPT.md`, upload to YouTube (unlisted is fine) or Loom, anyone-with-link.
4. **Submit** on the listing page before 16 Dec 06:59 WIB with the fields above.
5. Optional: claim a free CoinGecko Demo key and put it in your local `.env` for the demo recording (higher rate limits). The complimentary Analyst claim closed 12 Dec 23:59 UTC — missed, not needed; public API works.

## Honest odds note

~390 submissions were already in by 10 Dec for 5 prize places (only top 3 pay USDC). This is a solid, working, judge-runnable entry, but treat it as a lottery ticket with a real product attached, not expected income.
