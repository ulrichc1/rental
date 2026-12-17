#!/usr/bin/env python3
"""Black-box checks for the Java-to-Python HTTP contract."""

from __future__ import annotations

import json
import os
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

BASE_URL = os.environ.get("CAR_RENTAL_URL", "http://localhost:8080")


class InterServiceTest(unittest.TestCase):
    def test_quote_crosses_the_service_boundary(self) -> None:
        with urlopen(f"{BASE_URL}/cars/ABC123/quote?days=3", timeout=5) as response:
            payload = json.load(response)

        self.assertEqual(200, response.status)
        self.assertEqual("economy", payload["category"])
        self.assertEqual(3, payload["days"])
        self.assertEqual(120.0, payload["total"])
        self.assertEqual("EUR", payload["currency"])

    def test_unknown_car_does_not_call_pricing(self) -> None:
        with self.assertRaises(HTTPError) as context:
            urlopen(f"{BASE_URL}/cars/UNKNOWN/quote?days=3", timeout=5)

        self.assertEqual(404, context.exception.code)

    def test_invalid_duration_is_rejected_at_the_boundary(self) -> None:
        with self.assertRaises(HTTPError) as context:
            urlopen(f"{BASE_URL}/cars/ABC123/quote?days=0", timeout=5)

        self.assertEqual(400, context.exception.code)


if __name__ == "__main__":
    unittest.main(verbosity=2)
