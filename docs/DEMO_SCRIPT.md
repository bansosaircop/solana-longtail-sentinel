# Demo video script (≤3:00) — Solana Long-Tail Sentinel

Record screen + voice (or captions). Terminal, large font, dark theme.
Run each command live; if CoinGecko rate-limits, use the screenshots in
`docs/screenshots/` as cutaways. Total spoken words ≈ 330 ≈ 2:30.

## 0:00–0:25 — Hook (face or title card)
"Solana has millions of long-tail tokens. Screening one properly means
price, liquidity, momentum, holder concentration, and mint authority —
five tabs, every time. I built an agent that does it autonomously, and
shows its work. This is Solana Long-Tail Sentinel."
[Show repo README top.]

## 0:25–1:05 — Scan (live terminal)
Run: `python3 sentinel.py scan`
"One command. It pulls the Solana-ecosystem universe from CoinGecko,
filters out stablecoins and bridged majors, and ranks the long tail.
Every score comes with reasons — healthy turnover, aligned momentum —
and red flags, like thin liquidity or ninety-nine percent below ATH.
No black box, no invented numbers."

## 1:05–1:50 — Token memo (the Solana moment)
Run: `python3 sentinel.py token bonk`
"Give it a token — or a raw mint address. CoinGecko gives market data
and the Solana mint. Then the agent checks Solana itself: mint
authority renounced, no freeze authority, real onchain supply, holder
concentration. BONK scores 58 on market data alone, 70 combined —
because onchain, its supply is fixed. A token with a live mint
authority gets downgraded automatically. That's the rug check most
agents skip."

## 1:50–2:25 — Ask + brief + watch (fast cuts)
Run: `python3 sentinel.py ask "what should I watch on Solana today?"`
then flash `brief` output and `watch` baseline lines.
"It answers questions grounded only in data it just fetched, writes a
daily movers-watchlist-avoid brief, and watches tokens for threshold
moves — alerting only when something actually moves."

## 2:25–3:00 — Close
"Zero dependencies, Python standard library, runs keyless on
CoinGecko's public API, Demo and Pro keys supported. Clone it and
you're running in under a minute. Sentinel: the long tail, screened —
with receipts. Data by CoinGecko."
[Show repo URL + `python3 sentinel.py scan` one last time.]

## Shot list
1. README header (0:00)
2. `scan` output full screen (0:25)
3. `token bonk` memo, zoom on onchain section (1:05)
4. `ask` answer (1:50), `brief` markdown (2:05), `watch` lines (2:15)
5. Repo URL end card (2:45)
