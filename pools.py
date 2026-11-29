"""Discover indexed trading pools by jetton master without changing the trade feed."""
from decimal import Decimal
import time
from urllib.parse import urlencode

from assets import MASTER, fetch
from badges import raw_friendly

API = "https://api.geckoterminal.com/api/v2"
NATIVE = "EQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAM9c"


def collect_gecko(now, master=MASTER):
    token = raw_friendly(master)
    rows = {}
    for page in range(1, 11):
        query = urlencode({"include": "base_token,quote_token,dex", "page": page})
        if page > 1:
            time.sleep(3)
        result = fetch(f"/networks/ton/tokens/{master}/pools?{query}", attempts=1, api=API)
        included = {item["id"]: item["attributes"] for item in result.get("included", [])}
        for entry in result["data"]:
            attributes, relations = entry["attributes"], entry["relationships"]
            bases = [relations[k]["data"]["id"] for k in ("base_token", "quote_token")]
            tokens = [id_.removeprefix("ton_") for id_ in bases]
            sides = [raw_friendly(address) for address in tokens]
            if sides.count(token) != 1:
                raise ValueError("Unexpected assets in pool")
            other = 1 - sides.index(token)
            address = attributes["address"]
            dex = relations["dex"]["data"]["id"]
            reserve = attributes.get("reserve_in_usd")
            if reserve is not None and (not Decimal(reserve).is_finite() or Decimal(reserve) < 0):
                raise ValueError("Invalid liquidity")
            rows[raw_friendly(address)] = {
                "address": address,
                "token": tokens[other],
                "symbol": "TON" if tokens[other] == NATIVE else included[bases[other]]["symbol"],
                "dex": included.get(dex, {}).get("name", dex),
                "liquidityUsd": reserve,
            }
        if len(result["data"]) < 20:
            return {"asOf": now, "rows": list(rows.values()), "source": "geckoterminal"}
    raise RuntimeError("Pool pagination limit reached")

def collect_dexscreener(now, master=MASTER):
    token = raw_friendly(master)
    data = fetch(f"/token-pairs/v1/ton/{master}", attempts=1, api="https://api.dexscreener.com")
    if not isinstance(data, list) or not data:
        raise ValueError("Empty or invalid DEX Screener pool response")
    rows = {}
    for entry in data:
        if entry["chainId"] != "ton":
            raise ValueError("Unexpected chain")
        sides = [entry["baseToken"], entry["quoteToken"]]
        addresses = [raw_friendly(side["address"]) for side in sides]
        if addresses.count(token) != 1:
            raise ValueError("Unexpected pool assets")
        other = sides[1 - addresses.index(token)]
        address = entry["pairAddress"]
        reserve = Decimal(str(entry["liquidity"]["usd"]))
        if not reserve.is_finite() or reserve < 0:
            raise ValueError("Invalid liquidity")
        rows[raw_friendly(address)] = {
            "address": address, "token": other["address"],
            "symbol": "TON" if raw_friendly(other["address"]) == raw_friendly(NATIVE) else other["symbol"],
            "dex": entry["dexId"], "liquidityUsd": str(reserve),
        }
    return {"asOf": now, "rows": list(rows.values()), "source": "dexscreener",
            "coverage": "provider-discovered"}

def collect(now, master=MASTER):
    try:
        result = collect_dexscreener(now, master)
        print("Pools source: dexscreener; rows:", len(result["rows"]), flush=True)
        return result
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, ArithmeticError) as error:
        print("DEX Screener unavailable:", type(error).__name__, str(error)[:160], flush=True)
    result = collect_gecko(now, master)
    print("Pools source: geckoterminal; rows:", len(result["rows"]), flush=True)
    return result
