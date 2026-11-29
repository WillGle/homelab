"""Emit a bounded public service sample without logging the response body."""

from datetime import datetime, timezone
import json
import subprocess


sample = {"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
separator = b"\nPLANK_PROBE "
result = subprocess.run(
    [
        "curl", "-6", "-sS", "--max-time", "10", "--connect-timeout", "5",
        "--max-filesize", "1048576", "-H", "Cache-Control: no-cache",
        "-w", separator.decode() + "%{http_code} %{time_total} %{ssl_verify_result} "
        "%header{cf-cache-status}",
        "https://openbranch.link/blog",
    ],
    capture_output=True,
    check=False,
)

body, marker, metrics = result.stdout.rpartition(separator)
sample["curl_exit"] = result.returncode
if marker:
    status, latency, tls_result, *edge_cache = metrics.decode().split()
    cache = edge_cache[0].upper() if edge_cache else "UNKNOWN"
    sample.update(
        status=int(status),
        seconds=float(latency),
        tls_verified=tls_result == "0" and status != "000",
        edge_cache=cache,
        expected_response=b"OpenBranch / Blog" in body,
    )
sample["good"] = (
    result.returncode == 0 and sample.get("status") == 200 and sample.get("tls_verified")
    and sample.get("edge_cache") in {"BYPASS", "DYNAMIC", "MISS"} and sample.get("expected_response")
)
print(json.dumps(sample, sort_keys=True))
raise SystemExit(0 if sample["good"] else 1)
