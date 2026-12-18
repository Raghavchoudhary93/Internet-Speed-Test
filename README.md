# Internet Speed Test By Naru Choudhary

A lightweight, dependency-free Python internet speed test designed for Android (Termux) and other platforms with Python 3.8+.

## Features

- Download and upload speed in Mbps
- Median HTTP request latency and variation between consecutive latency samples
- Quick mode, adjustable test sizes, and JSON output
- Colourful terminal results
- No pip dependencies

## Install in Termux

Install Python and Git:

```sh
pkg update -y
pkg install python git -y
```

Clone the repository (replace the example URL with your GitHub repository):

```sh
git clone https://github.com/YOUR_USERNAME/netpulse-cli.git
cd netpulse-cli
python speedtest.py
```

## Usage

```sh
python speedtest.py
python speedtest.py --quick
python speedtest.py --download-mb 50 --upload-mb 10
python speedtest.py --json
python speedtest.py --help
```

The default test transfers approximately 30 MB of payload data (25 MB down and 5 MB up). Quick mode transfers 6 MB, and custom sizes can use up to 200 MB, excluding network overhead. Use quick mode on limited mobile data.

## Measurement method and limitations

NetPulse measures transfer time over HTTP(S), using Cloudflare's documented test endpoints by default (`https://speed.cloudflare.com/__down` and `/__up`). It does not require a Speedtest CLI package or an account. The test sends random upload data, not local files.

Latency includes DNS (when needed), connection/TLS setup, server processing and HTTP response time. It is not ICMP ping. Jitter is the average absolute difference between consecutive latency measurements. Throughput is calculated from the payload size and total request time; the single-stream, fixed-size test gives an approximate result that may underestimate very fast connections. Results vary by device, routing and server. Only the command-line script is original; the default test server is operated by Cloudflare.

To use a compatible server implementing the same endpoints:

```sh
python speedtest.py --server https://your-test-server.example
```

Endpoint reference: https://github.com/cloudflare/speedtest

## Local tests

```sh
python -m unittest discover -s tests -v
```

The test suite uses an HTTP server on localhost and does not consume mobile data.
