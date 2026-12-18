#!/usr/bin/env python3
"""NetPulse: a small HTTP-based internet speed tester for Termux."""

import argparse
import json
import os
import statistics
import sys
import time
from urllib.error import URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

DEFAULT_SERVER = "https://speed.cloudflare.com"
MB = 1_000_000
CHUNK_SIZE = 64 * 1024


def measure_download(server, size, timeout):
    query = urlencode({"bytes": size, "nonce": time.time_ns()})
    request = Request(
        f"{server}/__down?{query}",
        headers={"User-Agent": "NetPulse/1.0", "Cache-Control": "no-cache",
                 "Accept-Encoding": "identity"},
    )
    start = time.perf_counter()
    received = 0
    with urlopen(request, timeout=timeout) as response:
        while True:
            chunk = response.read(CHUNK_SIZE)
            if not chunk:
                break
            received += len(chunk)
    elapsed = time.perf_counter() - start
    if received != size:
        raise ValueError(f"Expected {size} download bytes, got {received}.")
    return elapsed


def measure_upload(server, size, timeout):
    payload = os.urandom(size)  # Prepare data before starting the timer.
    request = Request(
        f"{server}/__up",
        data=payload,
        headers={"User-Agent": "NetPulse/1.0",
                 "Content-Type": "application/octet-stream"},
        method="POST",
    )
    start = time.perf_counter()
    with urlopen(request, timeout=timeout) as response:
        response.read()
    return time.perf_counter() - start


def mbps(size, elapsed):
    return size * 8 / max(elapsed, 1e-9) / MB


def bounded_int(minimum, maximum):
    def parse(value):
        try:
            number = int(value)
        except ValueError:
            raise argparse.ArgumentTypeError("Expected an integer") from None
        if not minimum <= number <= maximum:
            raise argparse.ArgumentTypeError(f"Expected {minimum} to {maximum}")
        return number
    return parse


def main(argv=None):
    parser = argparse.ArgumentParser(description="NetPulse internet speed test")
    parser.add_argument("--quick", action="store_true", help="Use just 6 MB of test data")
    parser.add_argument("--download-mb", type=bounded_int(1, 100), default=None)
    parser.add_argument("--upload-mb", type=bounded_int(1, 100), default=None)
    parser.add_argument("--samples", type=bounded_int(2, 20), default=5,
                        help="Number of HTTPS latency samples (default: 5)")
    parser.add_argument("--timeout", type=bounded_int(1, 120), default=30,
                        help="Socket timeout in seconds (default: 30)")
    parser.add_argument("--server", default=DEFAULT_SERVER,
                        help="Compatible HTTP(S) test server")
    parser.add_argument("--json", action="store_true", help="Print machine-readable results")
    args = parser.parse_args(argv)

    server = args.server.rstrip("/")
    parsed = urlparse(server)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.query or parsed.fragment:
        parser.error("--server must be a valid HTTP(S) base URL")
    down_size = (args.download_mb or (5 if args.quick else 25)) * MB
    up_size = (args.upload_mb or (1 if args.quick else 5)) * MB

    color = sys.stdout.isatty() and "NO_COLOR" not in os.environ

    def display(message, code=""):
        if not args.json:
            print(f"\033[{code}m{message}\033[0m" if color and code else message, flush=True)

    display("NetPulse  /  Internet Speed Test", "1;36")
    display(f"Server: {server}")
    display(f"Test payload: {(down_size + up_size) / MB:g} MB (+ protocol overhead)")
    try:
        display("Measuring HTTPS latency...", "36")
        samples = [measure_download(server, 1, args.timeout) * 1000
                   for _ in range(args.samples)]
        latency = statistics.median(samples)
        jitter = statistics.mean(abs(b - a) for a, b in zip(samples, samples[1:]))
        display(f"Latency : {latency:.2f} ms", "32")
        display(f"Jitter  : {jitter:.2f} ms", "32")

        display("Testing download...", "36")
        download = mbps(down_size, measure_download(server, down_size, args.timeout))
        display(f"Download: {download:.2f} Mbps", "32")

        display("Testing upload...", "36")
        upload = mbps(up_size, measure_upload(server, up_size, args.timeout))
        display(f"Upload  : {upload:.2f} Mbps", "32")
    except (URLError, OSError, ValueError) as exc:
        print(f"Speed test failed: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({
            "server": server,
            "latency_ms": round(latency, 2),
            "jitter_ms": round(jitter, 2),
            "download_mbps": round(download, 2),
            "upload_mbps": round(upload, 2),
            "download_bytes": down_size,
            "upload_bytes": up_size,
            "latency_samples": len(samples),
        }, indent=2))
    else:
        display("Test complete.", "1;36")
    return 0


if __name__ == "__main__":
    sys.exit(main())
