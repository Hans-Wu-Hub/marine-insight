"""对运行中的纯Java后端执行74题内部回归，结果不替代专家盲评。"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from math import log2
from pathlib import Path
import statistics
import time

import requests

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "data" / "java_evaluation_results.json"
CASES_FILE = ROOT / "data" / "java_evaluation_cases.json"
KNOWLEDGE_FILE = ROOT / "data" / "knowledge_units.jsonl"


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:4177")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    health = requests.get(base + "/api/health", timeout=10).json()
    if "Java" not in str(health.get("language", "")):
        raise SystemExit("目标不是Java后端: " + str(health.get("service")))
    cases = [(item["question"], item["expected_id"]) for item in json.loads(CASES_FILE.read_text(encoding="utf-8"))]
    entries = {
        item["id"]: item
        for item in (json.loads(line) for line in KNOWLEDGE_FILE.read_text(encoding="utf-8").splitlines() if line.strip())
    }
    rows = []
    latencies, generation = [], []
    positive = sum(expected is not None for _, expected in cases)
    negative = len(cases) - positive
    top1_hits = rejected = final_correct = local_generated = 0
    ranks = []
    hits = {k: 0 for k in (1, 3, 5, 10)}
    ndcg = {k: 0.0 for k in (1, 3, 5, 10)}
    for index, (question, expected) in enumerate(cases, start=1):
        started = time.perf_counter()
        response = requests.post(base + "/api/query", json={"question": question, "deep": False}, timeout=20)
        elapsed = (time.perf_counter() - started) * 1000
        response.raise_for_status()
        answer = response.json()
        latencies.append(elapsed)
        if answer.get("generation_ms") is not None:
            generation.append(float(answer["generation_ms"]))
        matched = answer.get("matched_id")
        if expected is None:
            correct = matched is None
            rejected += int(correct)
            rank = None
        else:
            top1_hits += int(matched == expected)
            retrieved = [item.get("id") for item in answer.get("retrieved", [])]
            rank = retrieved.index(expected) + 1 if expected in retrieved else None
            ranks.append(rank)
            if rank:
                for k in hits:
                    if rank <= k:
                        hits[k] += 1
                        ndcg[k] += 1 / log2(rank + 1)
            reference = entries[expected]
            correct = bool(
                matched == expected
                and [x.get("label") for x in answer.get("causes", [])] == [x["label"] for x in reference["causes"]]
                and answer.get("actions", []) == reference["actions"]
                and any(expected in str(source) for source in answer.get("sources", []))
                and len(str(answer.get("assessment", "")).strip()) >= 4
            )
            local_generated += int(answer.get("model_provider") == "local")
        final_correct += int(correct)
        rows.append({
            "question": question, "expected_id": expected, "matched_id": matched,
            "title": answer.get("title", ""), "assessment": answer.get("assessment", ""),
            "model": answer.get("model", ""), "provider": answer.get("model_provider", ""),
            "percent": round(elapsed, 1), "correct": correct,
            "retrieval_fusion": answer.get("retrieval_fusion", ""),
            "top_evidence": (answer.get("retrieved") or [{}])[0],
        })
        if index % 10 == 0:
            print(f"progress {index}/{len(cases)} correct={final_correct}", flush=True)
    recall = {k: round(hits[k] / positive, 4) for k in hits}
    summary = {
        "cases": len(cases), "positive_cases": positive, "negative_cases": negative,
        "top1_hits": top1_hits, "top1_accuracy": round(top1_hits / positive, 4),
        "rejection_rate": round(rejected / negative, 4),
        "recall_at_k": recall,
        "precision_at_k": {k: round(hits[k] / positive / k, 4) for k in hits},
        "mrr": round(sum(1 / rank for rank in ranks if rank) / positive, 4),
        "ndcg_at_k": {k: round(ndcg[k] / positive, 4) for k in hits},
        "final_correct": final_correct, "answer_accuracy": round(final_correct / len(cases), 4),
        "local_generation_rate": round(local_generated / positive, 4),
        "avg_response_ms": round(statistics.fmean(latencies), 1),
        "p95_response_ms": round(percentile(latencies, .95), 1),
        "max_response_ms": round(max(latencies), 1),
        "avg_generation_ms": round(statistics.fmean(generation), 1) if generation else 0,
        "targets": {
            "recall_at_5": recall[5] >= .90,
            "answer_accuracy": final_correct / len(cases) >= .80,
            "top1_exact": top1_hits / positive >= .75,
            "response_time": max(latencies) <= 3000,
        },
    }
    result = {
        "captured_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "backend": {"language": health.get("language"), "service": health.get("service"),
                    "local_llm": health.get("local_llm"), "embedding": health.get("embedding")},
        "summary": summary,
        "answers": rows,
    }
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Java后端内部回归: Recall@5={recall[5]*100:.1f}% 解答准确率={summary['answer_accuracy']*100:.1f}% "
          f"Top1={summary['top1_accuracy']*100:.1f}% 平均={summary['avg_response_ms']}ms 最大={summary['max_response_ms']}ms")
    print("saved:", OUTPUT)


if __name__ == "__main__":
    main()
