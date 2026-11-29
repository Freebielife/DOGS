"""Read-only independent pool comparison; never changes the published snapshot."""
import json
from decimal import Decimal
from assets import MASTER, fetch
from badges import raw_friendly
import pools
import time

def main():
    now = int(time.time())
    token = raw_friendly(MASTER)
    baseline = pools.collect_dexscreener(now)
    indexed = {raw_friendly(row["address"]): row for row in baseline["rows"]}
    print("DEXSCREENER", json.dumps(baseline, ensure_ascii=False))
    result = fetch("/v1/pools", attempts=1, api="https://api.ston.fi")
    matches = []
    for row in result["pool_list"]:
        sides = [raw_friendly(row["token0_address"]), raw_friendly(row["token1_address"])]
        if token not in sides:
            continue
        address = raw_friendly(row["address"])
        usd = row.get("lp_total_supply_usd")
        other = indexed.get(address)
        matches.append({"address": address, "reserve0":row["reserve0"], "reserve1":row["reserve1"],
                        "stonLpSupplyUsd":usd, "dexLiquidityUsd":other["liquidityUsd"] if other else None,
                        "matched":other is not None})
    print("STON_COMPARISON", json.dumps(matches, ensure_ascii=False))
    print("STON_COUNT",len(matches),"MATCHED",sum(row["matched"] for row in matches))

if __name__ == "__main__":
    main()
