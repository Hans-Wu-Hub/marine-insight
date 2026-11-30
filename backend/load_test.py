"""并发压测：在本地线程化服务上模拟多用户同时提问。"""

from __future__ import annotations

import concurrent.futures
import os
import threading
import time

import requests

HOST = "127.0.0.1"
PORT = 4199
BASE_URL = f"http://{HOST}:{PORT}"

QUESTIONS = [
    "主机滑油压力持续偏低，滑油温度升高",
    "主机排气温度异常升高怎么处理",
    "转舵时舵机液压压力周期性波动",
    "海水冷却泵流量下降，出口压力偏低",
    "增压器喘振并伴有异常振动",
]


def _percentile(values: list[float], percent: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = (len(ordered) - 1) * percent
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    weight = index - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def _start_server() -> None:
    from werkzeug.serving import make_server

    from .app import app

    server = make_server(HOST, PORT, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()


def _wait_until_ready(timeout: float = 60.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            response = requests.get(f"{BASE_URL}/api/health", timeout=2)
            if response.status_code == 200:
                requests.post(
                    f"{BASE_URL}/api/query",
                    json={"question": "预热模型", "deep": False},
                    timeout=10,
                )
                return
        except requests.RequestException:
            time.sleep(0.5)
    raise RuntimeError("服务未能在超时时间内就绪")


def _call(question: str) -> tuple[float, bool]:
    started = time.perf_counter()
    try:
        response = requests.post(
            f"{BASE_URL}/api/query",
            json={"question": question, "deep": False},
            timeout=30,
        )
        return (time.perf_counter() - started) * 1000, response.status_code == 200
    except Exception:
        return (time.perf_counter() - started) * 1000, False


def run(total: int = 100, concurrency: int = 10) -> dict:
    _start_server()
    _wait_until_ready()

    latencies = []
    errors = 0
    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = []
        for index in range(total):
            question = QUESTIONS[index % len(QUESTIONS)]
            futures.append(executor.submit(_call, question))
        for future in concurrent.futures.as_completed(futures):
            try:
                elapsed_ms, ok = future.result()
                latencies.append(elapsed_ms)
                if not ok:
                    errors += 1
            except Exception:
                errors += 1

    wall_seconds = time.perf_counter() - started
    return {
        "total": total,
        "concurrency": concurrency,
        "success": total - errors,
        "errors": errors,
        "rps": round(total / wall_seconds, 2) if wall_seconds else 0,
        "avg_response_ms": round(sum(latencies) / len(latencies), 1) if latencies else 0,
        "p50_response_ms": round(_percentile(latencies, 0.50), 1),
        "p95_response_ms": round(_percentile(latencies, 0.95), 1),
        "p99_response_ms": round(_percentile(latencies, 0.99), 1),
    }


if __name__ == "__main__":
    total = int(os.getenv("LOAD_TEST_TOTAL", "100"))
    concurrency = int(os.getenv("LOAD_TEST_CONCURRENCY", "10"))
    result = run(total, concurrency)
    print(
        f"并发压测: {result['total']} 请求 / {result['concurrency']} 并发\n"
        f"成功 {result['success']}, 失败 {result['errors']}, "
        f"吞吐 {result['rps']} req/s\n"
        f"延迟: 平均 {result['avg_response_ms']} ms, "
        f"P50 {result['p50_response_ms']} ms, "
        f"P95 {result['p95_response_ms']} ms, "
        f"P99 {result['p99_response_ms']} ms"
    )
