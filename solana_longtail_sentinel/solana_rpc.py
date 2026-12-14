"""Minimal Solana JSON-RPC client (read-only).

Used for the onchain half of due diligence: is the mint authority still
live, is freeze authority set, what is the real onchain supply, and how
concentrated are the largest token accounts. No keys, no signing.
"""
from __future__ import annotations

import base64
import json
import os
import struct
import time
import urllib.error
import urllib.request

DEFAULT_RPC = "https://api.mainnet-beta.solana.com"
TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"


class SolanaError(RuntimeError):
    pass


class SolanaRPC:
    def __init__(self, url: str | None = None, timeout: float = 20.0):
        self.url = url or os.getenv("SOLANA_RPC_URL", DEFAULT_RPC)
        self.timeout = timeout

    def call(self, method: str, params: list | None = None):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                           "params": params or []}).encode()
        req = urllib.request.Request(self.url, data=body,
                                     headers={"content-type": "application/json"})
        delay = 1.5
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = json.loads(resp.read().decode())
                break
            except urllib.error.HTTPError as e:
                if e.code in (308, 429, 502, 503) and attempt < 3:  # rate limit / transient
                    time.sleep(delay); delay *= 2; continue
                raise SolanaError(f"Solana RPC HTTP {e.code}") from e
            except Exception as e:  # network / decode
                if attempt < 3:
                    time.sleep(delay); continue
                raise SolanaError(f"Solana RPC unreachable: {e}") from e
        if "error" in data:
            raise SolanaError(f"Solana RPC {method}: {data['error']}")
        return data.get("result")

    def health(self) -> str:
        return self.call("getHealth")

    def token_supply(self, mint: str) -> dict | None:
        r = self.call("getTokenSupply", [mint])
        return (r or {}).get("value")

    def largest_accounts(self, mint: str) -> list:
        r = self.call("getTokenLargestAccounts", [mint])
        return (r or {}).get("value") or []

    def mint_info(self, mint: str) -> dict | None:
        """Parse an SPL mint account: authorities + decimals + supply.

        Layout: mint_authority COption<Pubkey> (4 + 32), supply u64,
        decimals u8, is_initialized u8, freeze_authority COption<Pubkey>.
        """
        r = self.call("getAccountInfo", [mint, {"encoding": "base64"}])
        value = (r or {}).get("value")
        if not value:
            return None
        raw = base64.b64decode(value["data"][0])
        if len(raw) < 82:
            return {"owner": value.get("owner"), "parsed": False}
        mint_auth_tag = struct.unpack_from("<I", raw, 0)[0]
        supply = struct.unpack_from("<Q", raw, 36)[0]
        decimals = raw[44]
        freeze_tag = struct.unpack_from("<I", raw, 46)[0]
        return {
            "owner": value.get("owner"),
            "parsed": True,
            "mint_authority_live": mint_auth_tag == 1,
            "freeze_authority_live": freeze_tag == 1,
            "supply_raw": supply,
            "decimals": decimals,
        }
