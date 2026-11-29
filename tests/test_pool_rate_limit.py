import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import pools

class PoolRateLimitTests(unittest.TestCase):
    def test_rate_limit_does_not_retry_immediately(self):
        error = HTTPError("https://api.geckoterminal.com", 429, "limited", {}, None)
        with patch.object(pools, "fetch", side_effect=error) as fetch:
            with self.assertRaises(HTTPError):
                pools.collect(2000000000)
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual(fetch.call_args.kwargs["attempts"], 1)
