#!/usr/bin/env python3
"""End-to-end checks against the system deployed in the Kind cluster."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.course import KUBECTL, wait_for  # noqa: E402


def kubectl(*args: str) -> None:
    subprocess.run([*KUBECTL, *args], check=True)


@contextmanager
def forwarded():
    """Expose the Java service on a free local port for the duration of a block."""
    process = subprocess.Popen(
        [*KUBECTL, "port-forward", "service/car-rental-service", ":8080"],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        line = process.stdout.readline()
        match = re.search(r"127\.0\.0\.1:(\d+)", line)
        if not match:
            raise RuntimeError(f"port-forward did not start: {line!r}")
        url = f"http://127.0.0.1:{match[1]}"
        wait_for(f"{url}/health")
        yield url
    finally:
        process.terminate()
        process.wait(timeout=10)


def request(method: str, url: str) -> str:
    body = b"{}" if method == "PUT" else None
    headers = {"Content-Type": "application/json"}
    with urlopen(Request(url, data=body, headers=headers, method=method), timeout=10) as response:
        return response.read().decode()


def replace_pod(workload: str) -> None:
    kubectl("rollout", "restart", workload)
    kubectl("rollout", "status", workload, "--timeout=180s")


class KindEndToEndTest(unittest.TestCase):
    def test_inter_service_contract(self) -> None:
        with forwarded() as url:
            wait_for(f"{url}/cars/ABC123/quote?days=3")
            subprocess.run(
                [sys.executable, str(ROOT / "tests/integration/test_inter_service.py")],
                env={**os.environ, "CAR_RENTAL_URL": url},
                check=True,
            )

    def test_rented_state_survives_pod_replacement(self) -> None:
        with forwarded() as url:
            request("PUT", f"{url}/cars/XYZ789?rent=true")
        try:
            for workload in ("deployment/car-rental-service", "statefulset/postgres"):
                replace_pod(workload)
                with forwarded() as url:
                    # The service is allowed a moment to reconnect, not to lose data.
                    wait_for(f"{url}/cars/XYZ789")
                    self.assertIn('"rented":true', request("GET", f"{url}/cars/XYZ789"), workload)
        finally:
            with forwarded() as url:
                request("PUT", f"{url}/cars/XYZ789?rent=false")

    def test_pricing_outage_is_reported_then_recovers(self) -> None:
        deployment = "deployment/pricing-service"
        try:
            kubectl("scale", deployment, "--replicas=0")
            kubectl("wait", "--for=delete", "pod", "-l", "app=pricing-service", "--timeout=90s")
            with forwarded() as url:
                with self.assertRaises(HTTPError) as context:
                    request("GET", f"{url}/cars/ABC123/quote?days=3")
                self.assertEqual(503, context.exception.code)
                context.exception.close()
        finally:
            kubectl("scale", deployment, "--replicas=1")
            kubectl("rollout", "status", deployment, "--timeout=120s")
        with forwarded() as url:
            wait_for(f"{url}/cars/ABC123/quote?days=3")
            self.assertIn('"total":120', request("GET", f"{url}/cars/ABC123/quote?days=3"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
