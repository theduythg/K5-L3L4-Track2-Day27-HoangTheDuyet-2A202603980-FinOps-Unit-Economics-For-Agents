"""Đo prompt cache và TTFT trên llama-server chạy cục bộ."""

import argparse
import csv
import json
import math
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from statistics import median
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener


POLICY = "\n".join(
    f"Policy {i:02}: Read the current order record before quoting a delivery date. "
    "Use the published return window. Ask a human agent to handle disputed refunds."
    for i in range(24)
) + "\n"
QUESTION = "Question: Is my delivery on track? Answer:"
LAYOUTS = ("stable_first", "order_first")
HTTP = build_opener(ProxyHandler({}))


def request(base_url, path, payload=None):
    if payload is None:
        return HTTP.open(base_url + path, timeout=30)
    data = json.dumps(payload).encode("utf-8")
    req = Request(base_url + path, data=data, headers={"Content-Type": "application/json"})
    return HTTP.open(req, timeout=30)


def complete(base_url, prompt, stream, cache_prompt=True):
    payload = {
        "prompt": prompt,
        "n_predict": 1,
        "temperature": 0,
        "ignore_eos": True,
        "cache_prompt": cache_prompt,
        "id_slot": 0,
        "stream": stream,
    }
    started = time.perf_counter()
    with request(base_url, "/completion", payload) as response:
        if not stream:
            return json.load(response)
        ttft_ms = None
        timings = None
        for line in response:
            if not line.startswith(b"data:"):
                continue
            data = line[5:].strip()
            if data == b"[DONE]":
                break
            event = json.loads(data)
            if ttft_ms is None and event.get("content"):
                ttft_ms = 1000 * (time.perf_counter() - started)
            if "timings" in event:
                timings = event["timings"]
    if ttft_ms is None or timings is None:
        raise RuntimeError("llama-server did not return a streamed token and timings")
    return ttft_ms, timings


def wait_until_ready(base_url, server, log_path):
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise RuntimeError(log_path.read_text(encoding="utf-8", errors="replace"))
        try:
            with request(base_url, "/health") as response:
                if json.load(response).get("status") == "ok":
                    return
        except URLError:
            time.sleep(0.2)
    raise RuntimeError("llama-server did not become ready")


def benchmark(base_url, trials):
    with request(base_url, "/tokenize", {"content": POLICY}) as response:
        stable_tokens = len(json.load(response)["tokens"])
    min_cached = math.ceil(stable_tokens * 0.90)
    rows = []
    for trial in range(1, trials + 1):
        layouts = LAYOUTS if trial % 2 else LAYOUTS[::-1]
        for layout in layouts:
            prime_id = f"AX-{trial:03}"
            measured_id = f"QZ-{trial:03}"
            prime_order = f"Order ID: {prime_id}\n"
            measured_order = f"Order ID: {measured_id}\n"
            if layout == "stable_first":
                prime = POLICY + prime_order + QUESTION
                measured = POLICY + measured_order + QUESTION
            else:
                prime = prime_order + POLICY + QUESTION
                measured = measured_order + POLICY + QUESTION
            primed = complete(base_url, prime, stream=False, cache_prompt=False)
            if primed["timings"]["cache_n"]:
                raise RuntimeError("the priming request unexpectedly reused cached tokens")
            ttft_ms, timings = complete(base_url, measured, stream=True)
            cached_tokens = timings["cache_n"]
            rows.append({
                "trial": trial,
                "layout": layout,
                "prefix_hit": int(cached_tokens >= min_cached),
                "cached_tokens": cached_tokens,
                "processed_tokens": timings["prompt_n"],
                "ttft_ms": round(ttft_ms, 3),
            })
    return stable_tokens, min_cached, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server", type=Path, help="Path to llama-server")
    parser.add_argument("model", type=Path, help="Path to a local GGUF file")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=12)
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be positive")

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    command = [
        str(args.server.resolve()), "-m", str(args.model.resolve()),
        "--host", "127.0.0.1", "--port", str(port),
        "--parallel", "1", "--ctx-size", "2048", "--cache-ram", "0",
        "--threads", "4", "--threads-batch", "4", "-ngl", "0", "--no-webui",
    ]
    with tempfile.TemporaryDirectory() as temporary:
        log_path = Path(temporary) / "llama-server.log"
        with log_path.open("wb") as log:
            server = subprocess.Popen(
                command, stdout=log, stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            try:
                wait_until_ready(base_url, server, log_path)
                stable_tokens, min_cached, rows = benchmark(base_url, args.trials)
            finally:
                server.terminate()
                server.wait(timeout=10)

    with args.output.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Stable block: {stable_tokens} tokens, hit threshold: {min_cached} tokens")
    for layout in LAYOUTS:
        group = [row for row in rows if row["layout"] == layout]
        hits = sum(row["prefix_hit"] for row in group)
        ttft = sorted(row["ttft_ms"] for row in group)
        p95 = ttft[math.ceil(0.95 * len(ttft)) - 1]
        cached = median(row["cached_tokens"] for row in group)
        print(f"{layout}: {hits}/{len(group)} hits, {cached:g} median cached tokens, "
              f"TTFT p50 {median(ttft):.1f} ms, p95 {p95:.1f} ms")


if __name__ == "__main__":
    main()
