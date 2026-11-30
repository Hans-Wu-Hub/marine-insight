"""小型回归评测：统计 Top-1 命中率与平均响应时间。"""

from __future__ import annotations

import time

from .app import app

CASES = [
    ("主机滑油压力持续偏低，滑油温度升高", "KB-00184"),
    ("主机单缸排气温度高于其他缸 35 度", "KB-00217"),
    ("转舵时舵机液压压力周期性波动", "KB-00306"),
    ("海水冷却泵流量下降，出口压力偏低", "KB-00412"),
    ("增压器喘振并伴有异常振动", "KB-00538"),
    ("请问主机润滑系统油压不足怎么处理", "KB-00184"),
    ("辅机排烟温度明显偏高", "KB-00217"),
    ("舵机操舵响应慢且有噪声", "KB-00306"),
    ("海水泵供水不足导致水温升高", "KB-00412"),
    ("涡轮增压器振动报警", "KB-00538"),
]


def run() -> dict:
    client = app.test_client()
    client.post("/api/query", json={"question": "预热模型", "deep": False})
    hits = 0
    total_ms = 0.0
    for question, expected in CASES:
        started = time.perf_counter()
        response = client.post("/api/query", json={"question": question, "deep": False})
        elapsed_ms = (time.perf_counter() - started) * 1000
        data = response.get_json()
        matched = data.get("matched_id")
        if matched == expected:
            hits += 1
        total_ms += elapsed_ms
    return {
        "cases": len(CASES),
        "top1_hits": hits,
        "top1_accuracy": round(hits / len(CASES), 4),
        "avg_response_ms": round(total_ms / len(CASES), 1),
    }


if __name__ == "__main__":
    result = run()
    print(
        f"Top-1 准确率: {result['top1_accuracy'] * 100:.1f}% "
        f"({result['top1_hits']}/{result['cases']})"
    )
    print(f"平均响应时间: {result['avg_response_ms']} ms")
