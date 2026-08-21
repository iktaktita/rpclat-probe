from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from statistics import median


@dataclass(frozen=True)
class Endpoint:
    label: str
    url: str


@dataclass(frozen=True)
class Sample:
    endpoint: str
    index: int
    latency_ms: float
    block: int | None
    error: str | None = None


def parse_endpoints(path: Path) -> list[Endpoint]:
    endpoints: list[Endpoint] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(maxsplit=1)
        if parts[0].startswith(("http://", "https://")):
            url = parts[0]
            label = parts[1].strip() if len(parts) == 2 else url
        elif len(parts) == 2 and parts[1].startswith(("http://", "https://")):
            label, url = parts[0], parts[1]
        else:
            raise ValueError(f"line {line_no}: expected URL or LABEL URL")
        endpoints.append(Endpoint(label=label, url=url))
    if not endpoints:
        raise ValueError("no endpoints found")
    return endpoints


def _post_json(url: str, payload: dict, timeout: float) -> dict:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": "rpclat/0.1"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_block_number(url: str, timeout: float = 5.0) -> tuple[int, float]:
    started = time.perf_counter()
    payload = {"jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []}
    response = _post_json(url, payload, timeout)
    latency_ms = (time.perf_counter() - started) * 1000.0
    if "error" in response:
        raise RuntimeError(str(response["error"]))
    result = response.get("result")
    if not isinstance(result, str):
        raise RuntimeError("response has no block number")
    return int(result, 16), latency_ms


def probe_endpoint(endpoint: Endpoint, samples: int, timeout: float = 5.0) -> list[Sample]:
    rows: list[Sample] = []
    for index in range(1, samples + 1):
        try:
            block, latency_ms = fetch_block_number(endpoint.url, timeout)
        except (OSError, ValueError, RuntimeError, urllib.error.URLError) as exc:
            rows.append(
                Sample(
                    endpoint=endpoint.label,
                    index=index,
                    latency_ms=0.0,
                    block=None,
                    error=f"{type(exc).__name__}: {exc}",
                )
            )
        else:
            rows.append(Sample(endpoint.label, index, latency_ms, block))
    return rows


def latency_stats(values: list[float]) -> tuple[float | None, float | None, float | None]:
    if not values:
        return None, None, None
    return min(values), median(values), max(values)
