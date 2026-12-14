import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from solana_longtail_sentinel.scoring import score_market, score_onchain

def test_liquid_uptrend_scores_high():
    coin = {"symbol": "test", "current_price": 2.0, "market_cap": 5e8,
            "total_volume": 1.5e8, "price_change_percentage_1h_in_currency": 1.0,
            "price_change_percentage_24h_in_currency": 8.0,
            "price_change_percentage_7d_in_currency": 20.0,
            "ath_change_percentage": -30.0}
    r = score_market(coin)
    assert r["score"] >= 65 and r["verdict"] == "watchlist" and r["reasons"]

def test_thin_microcap_flagged():
    coin = {"symbol": "dust", "current_price": 0.0000001, "market_cap": 2e6,
            "total_volume": 1e4, "price_change_percentage_24h_in_currency": -20.0,
            "ath_change_percentage": -95.0}
    r = score_market(coin)
    assert r["verdict"] == "avoid" and r["flags"]

def test_live_mint_authority_penalised():
    info = {"parsed": True, "mint_authority_live": True, "freeze_authority_live": True}
    r = score_onchain(info, [{"uiAmount": 600}], 1000)
    assert r["delta"] < 0 and len(r["flags"]) >= 3

def test_renounced_authorities_rewarded():
    info = {"parsed": True, "mint_authority_live": False, "freeze_authority_live": False}
    r = score_onchain(info, [{"uiAmount": 50}], 1000)
    assert r["delta"] > 0 and r["reasons"]
