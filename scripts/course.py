#!/usr/bin/env python3
"""Portable commands used by students and by the course documentation."""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CAR_SERVICE = ROOT / "apps" / "car-rental-service"
PRICING_SERVICE = ROOT / "apps" / "pricing-service"
WORKFLOWS = ROOT / ".github" / "workflows"
CAR_RENTAL_URL = os.environ.get("CAR_RENTAL_URL", "http://localhost:8080")
PRICING_URL = os.environ.get("PRICING_URL", "http://localhost:8000")

KIND_CLUSTER = "rental-e2e"
KIND_CONFIG = ROOT / "infra" / "kind" / "cluster.yaml"
K8S_DIR = ROOT / "infra" / "k8s"
# Every call names its context so that no other cluster can be targeted by mistake.
KUBECTL = ["kubectl", "--context", f"kind-{KIND_CLUSTER}", "--namespace", "rental"]
LOCAL_IMAGES = {
    "rental/car-rental-service:e2e": CAR_SERVICE,
    "rental/pricing-service:e2e": PRICING_SERVICE,
}

ACTION_SHA = re.compile(r"^[0-9a-f]{40}$")
IMAGE_DIGEST = re.compile(r"@sha256:[0-9a-f]{64}(?:\s|$)")


def run(command: list[str], *, cwd: Path = ROOT) -> None:
    print(f"+ {' '.join(command)}", flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def gradle_command() -> list[str]:
    if os.name == "nt":
        return ["cmd", "/c", "gradlew.bat"]
    return ["./gradlew"]


def test_java() -> None:
    run([*gradle_command(), "clean", "test"], cwd=CAR_SERVICE)


def test_python() -> None:
    run([sys.executable, "-m", "pytest"], cwd=PRICING_SERVICE)
    run(
        [
            sys.executable,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-p",
            "test_course.py",
        ]
    )


def test() -> None:
    test_java()
    test_python()


def lint_java() -> None:
    run([*gradle_command(), "checkstyleMain", "checkstyleTest"], cwd=CAR_SERVICE)


def lint_python() -> None:
    targets = ["app", "tests", "../../scripts/course.py", "../../tests"]
    run([sys.executable, "-m", "ruff", "check", *targets], cwd=PRICING_SERVICE)
    run(
        [sys.executable, "-m", "ruff", "format", "--check", "app", "tests"],
        cwd=PRICING_SERVICE,
    )


def lint() -> None:
    lint_java()
    lint_python()


def supply_chain_policy() -> None:
    errors: list[str] = []
    workflows = sorted([*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")])

    for workflow in workflows:
        for line_number, line in enumerate(
            workflow.read_text(encoding="utf-8").splitlines(), start=1
        ):
            stripped = line.strip()
            if not stripped.startswith("uses:"):
                continue
            reference = stripped.removeprefix("uses:").split("#", maxsplit=1)[0].strip()
            if reference.startswith("./"):
                continue
            if "@" not in reference or not ACTION_SHA.fullmatch(reference.rsplit("@", 1)[1]):
                errors.append(
                    f"{workflow.relative_to(ROOT)}:{line_number}: action not pinned to a SHA"
                )

    for dockerfile in sorted((ROOT / "apps").glob("*/Dockerfile")):
        for line_number, line in enumerate(
            dockerfile.read_text(encoding="utf-8").splitlines(), start=1
        ):
            if line.strip().upper().startswith("FROM ") and not IMAGE_DIGEST.search(line):
                errors.append(
                    f"{dockerfile.relative_to(ROOT)}:{line_number}: "
                    "base image not pinned to a digest"
                )

    compose_file = ROOT / "docker-compose.yml"
    if compose_file.exists():
        for line_number, line in enumerate(
            compose_file.read_text(encoding="utf-8").splitlines(), start=1
        ):
            if line.strip().startswith("image:") and not IMAGE_DIGEST.search(line):
                errors.append(
                    f"{compose_file.relative_to(ROOT)}:{line_number}: image not pinned to a digest"
                )

    for manifest in [KIND_CONFIG, *sorted(K8S_DIR.glob("*.yaml"))]:
        if not manifest.exists():
            continue
        for line_number, line in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
            stripped = line.strip().removeprefix("- ")
            if not stripped.startswith("image:"):
                continue
            image = stripped.removeprefix("image:").strip()
            if image not in LOCAL_IMAGES and not IMAGE_DIGEST.search(image):
                errors.append(
                    f"{manifest.relative_to(ROOT)}:{line_number}: image not pinned to a digest"
                )

    if errors:
        raise RuntimeError("Supply-chain policy failed:\n" + "\n".join(errors))
    print("OK supply-chain policy")


def verify() -> None:
    test()
    lint()
    supply_chain_policy()


def compose_up() -> None:
    require_command("docker")
    run(["docker", "compose", "up", "--build", "--detach", "--wait"])


def compose_down() -> None:
    require_command("docker")
    run(["docker", "compose", "down"])


def wait_for(url: str, *, timeout_seconds: int = 45) -> None:
    deadline = time.monotonic() + timeout_seconds
    last_error: Exception | None = None

    while time.monotonic() < deadline:
        try:
            with urlopen(url, timeout=3) as response:
                if 200 <= response.status < 300:
                    print(f"OK {url}")
                    return
        # A process can accept a TCP connection just before its HTTP server is
        # ready and reset that connection while it finishes starting. Treat
        # every transport-level OS error as transient until the deadline.
        except (OSError, HTTPException) as error:
            last_error = error
        time.sleep(1)

    raise RuntimeError(f"Service unavailable at {url}: {last_error}")


def smoke() -> None:
    wait_for(f"{CAR_RENTAL_URL}/health")
    wait_for(f"{CAR_RENTAL_URL}/cars")
    wait_for(f"{PRICING_URL}/health")

    with urlopen(f"{CAR_RENTAL_URL}/cars/ABC123/quote?days=3", timeout=5) as response:
        quote = json.load(response)
    if quote.get("total") != 120.0 or quote.get("currency") != "EUR":
        raise RuntimeError(f"Unexpected inter-service response: {quote}")
    print("OK Java to Python pricing call")


def integration() -> None:
    smoke()
    run([sys.executable, "tests/integration/test_inter_service.py"])


def degraded() -> None:
    try:
        urlopen(f"{CAR_RENTAL_URL}/cars/ABC123/quote?days=3", timeout=8)
    except HTTPError as error:
        if error.code == 503:
            print("OK pricing failure mapped to HTTP 503")
            return
        raise RuntimeError(f"Expected HTTP 503, received HTTP {error.code}") from error
    except URLError as error:
        raise RuntimeError(f"Car rental service unavailable: {error}") from error
    raise RuntimeError("Expected HTTP 503 while pricing-service is stopped")


def compose_test() -> None:
    require_command("docker")
    try:
        compose_up()
        integration()
        run(["docker", "compose", "stop", "pricing-service"])
        degraded()
    finally:
        compose_down()


def persistence_check() -> None:
    """Rent a car, restart the Java container, and check the state survived."""
    require_command("docker")
    plate_url = f"{CAR_RENTAL_URL}/cars/XYZ789"
    wait_for(f"{CAR_RENTAL_URL}/health")

    def call(method: str, url: str, body: bytes | None = None) -> dict | str:
        request = Request(
            url, data=body, headers={"Content-Type": "application/json"}, method=method
        )
        with urlopen(request, timeout=5) as response:
            raw = response.read().decode()
        return json.loads(raw) if raw.startswith("{") else raw

    call("PUT", f"{plate_url}?rent=true", b"{}")
    try:
        run(["docker", "compose", "restart", "car-rental-service"])
        wait_for(f"{CAR_RENTAL_URL}/health")
        car = call("GET", plate_url)
        if not isinstance(car, dict) or car.get("rented") is not True:
            raise RuntimeError(f"Rented state lost after restart: {car}")
        print("OK rented state survived a restart of car-rental-service")
    finally:
        call("PUT", f"{plate_url}?rent=false", b"{}")


def kind_up() -> None:
    for command in ("docker", "kind", "kubectl"):
        require_command(command)
    clusters = subprocess.run(
        ["kind", "get", "clusters"], capture_output=True, text=True, check=True
    ).stdout.split()
    if KIND_CLUSTER not in clusters:
        run(["kind", "create", "cluster", "--name", KIND_CLUSTER, "--config", str(KIND_CONFIG)])


def ensure_database_secret() -> None:
    """Create a random database password once; it is never written to the repository."""
    run([*KUBECTL, "apply", "-f", str(K8S_DIR / "namespace.yaml")])
    found = subprocess.run([*KUBECTL, "get", "secret", "rental-db"], capture_output=True)
    if found.returncode == 0:
        return
    print("+ kubectl create secret generic rental-db", flush=True)
    subprocess.run(
        [*KUBECTL, "create", "secret", "generic", "rental-db", "--from-env-file=/dev/stdin"],
        input=f"password={secrets.token_urlsafe(24)}\n",
        text=True,
        check=True,
    )


def kind_deploy() -> None:
    kind_up()
    for image, context in LOCAL_IMAGES.items():
        run(["docker", "build", "--tag", image, str(context)])
        run(["kind", "load", "docker-image", image, "--name", KIND_CLUSTER])
    ensure_database_secret()
    run([*KUBECTL, "apply", "--kustomize", str(K8S_DIR)])
    # The image tag never changes, so pods must be replaced to pick up a rebuild.
    run(
        [
            *KUBECTL,
            "rollout",
            "restart",
            "deployment/car-rental-service",
            "deployment/pricing-service",
        ]
    )
    for workload in (
        "statefulset/postgres",
        "deployment/pricing-service",
        "deployment/car-rental-service",
    ):
        run([*KUBECTL, "rollout", "status", workload, "--timeout=300s"])


def e2e() -> None:
    run([sys.executable, "tests/e2e/test_kind.py"])


def kind_diagnostics() -> None:
    """Best effort: print what is needed to understand a failed deployment."""
    for arguments in (
        ["get", "pods", "-o", "wide"],
        ["get", "events", "--sort-by=.lastTimestamp"],
        ["logs", "deployment/car-rental-service", "--tail=80"],
        ["logs", "deployment/pricing-service", "--tail=40"],
        ["logs", "statefulset/postgres", "--tail=40"],
    ):
        subprocess.run([*KUBECTL, *arguments], check=False)


def kind_down() -> None:
    require_command("kind")
    run(["kind", "delete", "cluster", "--name", KIND_CLUSTER])


def kind_test() -> None:
    try:
        kind_deploy()
        e2e()
    except subprocess.CalledProcessError:
        kind_diagnostics()
        raise
    finally:
        kind_down()


def require_command(command: str) -> None:
    if shutil.which(command) is None:
        raise RuntimeError(f"Required command not found: {command}")


def prerequisites() -> None:
    checks = {
        "Python": sys.executable,
        "Java": shutil.which("java"),
        "Docker": shutil.which("docker"),
    }
    missing = False

    for name, location in checks.items():
        if location:
            print(f"OK {name}: {location}")
        else:
            print(f"MISSING {name}")
            missing = True

    if missing:
        raise RuntimeError("One or more prerequisites are missing")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=[
            "prerequisites",
            "test",
            "test-java",
            "test-python",
            "lint",
            "lint-java",
            "lint-python",
            "supply-chain-policy",
            "verify",
            "compose-up",
            "compose-down",
            "compose-test",
            "degraded",
            "integration",
            "smoke",
            "persistence-check",
            "kind-up",
            "kind-deploy",
            "e2e",
            "kind-down",
            "kind-test",
        ],
    )
    args = parser.parse_args()

    commands = {
        "prerequisites": prerequisites,
        "test": test,
        "test-java": test_java,
        "test-python": test_python,
        "lint": lint,
        "lint-java": lint_java,
        "lint-python": lint_python,
        "supply-chain-policy": supply_chain_policy,
        "verify": verify,
        "compose-up": compose_up,
        "compose-down": compose_down,
        "compose-test": compose_test,
        "degraded": degraded,
        "integration": integration,
        "smoke": smoke,
        "persistence-check": persistence_check,
        "kind-up": kind_up,
        "kind-deploy": kind_deploy,
        "e2e": e2e,
        "kind-down": kind_down,
        "kind-test": kind_test,
    }

    try:
        commands[args.command]()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
