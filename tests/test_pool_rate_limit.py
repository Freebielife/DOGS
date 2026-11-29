import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import pools

class PoolRateLimitTests(unittest.TestCase):
    def test_gecko_rate_limit_does_not_retry_immediately(self):
        error = HTTPError("https://api.geckoterminal.com", 429, "limited", {}, None)
        with patch.object(pools, "fetch", side_effect=error) as fetch:
            with self.assertRaises(HTTPError):
                pools.collect_gecko(2000000000)
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual(fetch.call_args.kwargs["attempts"], 1)

    def test_dexscreener_normalizes_and_deduplicates(self):
        row = {"chainId":"ton","pairAddress":pools.MASTER,
               "baseToken":{"address":pools.MASTER,"symbol":"DOGS"},
               "quoteToken":{"address":pools.NATIVE,"symbol":"TON"},
               "dexId":"stonfi","liquidity":{"usd":123.45}}
        with patch.object(pools,"fetch",return_value=[row,row]):
            result = pools.collect(2000000000)
        self.assertEqual(result["source"],"dexscreener")
        self.assertEqual(len(result["rows"]),1)
        self.assertEqual(result["rows"][0]["liquidityUsd"],"123.45")

    def test_fallback(self):
        with patch.object(pools,"collect_dexscreener",side_effect=ValueError("empty")), patch.object(pools,"collect_gecko",return_value={"source":"geckoterminal","rows":[]}) as fallback:
            self.assertEqual(pools.collect(2000000000)["source"],"geckoterminal")
            fallback.assert_called_once()
