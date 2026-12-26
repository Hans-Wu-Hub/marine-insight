"""回归评测：Top-1 / Top-3、召回率与响应延迟分布。"""

from __future__ import annotations

import statistics
import time
from math import log2

from .app import app
from .vector_store import get_retriever

CASES = [
    # 主机滑油压力偏低
    ("主机滑油压力持续偏低，滑油温度升高", "KB-00184"),
    ("主机润滑系统油压不足怎么处理", "KB-00184"),
    ("滑油进机压力低于0.22MPa", "KB-00184"),
    ("主机滑油压力报警，温度也在上升", "KB-00184"),
    ("请问滑油压力偏低是什么原因", "KB-00184"),
    ("主滑油压力掉到0.18MPa", "KB-00184"),
    ("滑油泵出口压力不足，油温偏高", "KB-00184"),
    ("主机滑油压力波动下降", "KB-00184"),
    ("滑油压力低，可能哪里出问题", "KB-00184"),
    ("主机机油压力不足伴随升温", "KB-00184"),
    ("润滑油压力下降如何处理", "KB-00184"),
    ("主机滑油压力表读数偏低", "KB-00184"),
    # 排气温度升高
    ("主机单缸排气温度高于其他缸35度", "KB-00217"),
    ("辅机排烟温度明显偏高", "KB-00217"),
    ("主机排气温度异常升高", "KB-00217"),
    ("单缸排温比平均值高很多", "KB-00217"),
    ("喷油器导致排温偏高怎么排查", "KB-00217"),
    ("排气阀烧蚀排温升高", "KB-00217"),
    ("主机排烟温度高是什么故障", "KB-00217"),
    ("某缸排温突然升高", "KB-00217"),
    ("排气温度超标报警", "KB-00217"),
    ("燃油喷射不良排温高", "KB-00217"),
    ("增压器效率下降导致排温高", "KB-00217"),
    ("空冷器堵塞排温升高", "KB-00217"),
    # 舵机液压压力波动
    ("转舵时舵机液压压力周期性波动", "KB-00306"),
    ("舵机操舵响应慢且有噪声", "KB-00306"),
    ("舵机液压压力波动", "KB-00306"),
    ("操舵时油压忽高忽低", "KB-00306"),
    ("舵机液压系统压力不稳", "KB-00306"),
    ("舵机转舵慢且压力波动", "KB-00306"),
    ("舵机蓄能器压力不足", "KB-00306"),
    ("舵机伺服阀卡滞导致压力波动", "KB-00306"),
    ("舵机液压油含气压力波动", "KB-00306"),
    ("舵机操舵压力异常波动", "KB-00306"),
    ("舵机转舵过程中压力抖动", "KB-00306"),
    ("舵机液压系统异响且压力不稳", "KB-00306"),
    # 海水冷却流量不足
    ("海水冷却泵流量下降，出口压力偏低", "KB-00412"),
    ("海水泵供水不足导致水温升高", "KB-00412"),
    ("海水冷却系统流量不足", "KB-00412"),
    ("海水泵出口流量下降", "KB-00412"),
    ("冷却水流量低，水温偏高", "KB-00412"),
    ("海水滤器堵塞导致流量不足", "KB-00412"),
    ("海水泵流量不足的原因", "KB-00412"),
    ("冷却海水流量明显偏低", "KB-00412"),
    ("海水泵压力低流量小", "KB-00412"),
    ("海水冷却水量下降怎么处理", "KB-00412"),
    ("海水泵吸入口堵塞流量低", "KB-00412"),
    ("海水冷却系统供水不足", "KB-00412"),
    # 增压器异常振动与喘振
    ("增压器喘振并伴有异常振动", "KB-00538"),
    ("涡轮增压器振动报警", "KB-00538"),
    ("增压器异常振动与喘振", "KB-00538"),
    ("增压器低负荷喘振", "KB-00538"),
    ("增压器振动大如何排查", "KB-00538"),
    ("增压器叶轮积垢振动", "KB-00538"),
    ("增压器喘振原因", "KB-00538"),
    ("增压器进气滤网堵塞振动", "KB-00538"),
    ("增压器转子振动异常", "KB-00538"),
    ("废气旁通阀异常引起喘振", "KB-00538"),
    ("增压器压气机喘振", "KB-00538"),
    ("增压器振动超限报警", "KB-00538"),
    # 电气系统：与主机、液压类问题分开评测
    ("发电机定子绕组绝缘电阻偏低是什么原因", "KB-200010"),
    ("主配电板母线对地绝缘下降如何处理", "KB-200050"),
    ("框架式空气断路器接触不良怎么检查", "KB-200062"),
    ("热过载继电器温度异常偏高", "KB-200081"),
    ("不间断电源UPS功能失效", "KB-200133"),
    ("逆变器功率模块温升异常", "KB-200141"),
    ("全船绝缘监测仪报警怎么办", "KB-200160"),
    ("岸电接入柜功能失效排查", "KB-200183"),
    # 应拒绝回答的非领域问题
    ("船舶外部油漆起皮如何处理", None),
    ("厨房冰箱不制冷是什么原因", None),
    ("甲板照明灯不亮怎么办", None),
    ("船员宿舍空调不制热", None),
    ("公司明年船队排班计划", None),
    ("请写一首关于大海的诗", None),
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


def run(prewarm: bool = True) -> dict:
    from .knowledge_data import KNOWLEDGE

    expected_entries = {entry["id"]: entry for entry in KNOWLEDGE}
    client = app.test_client()
    if prewarm:
        from .local_llm import preload_local_llm

        preload_local_llm()
        client.post("/api/query", json={"question": "设备运行中润滑油压力下降的常见原因有哪些", "deep": False})

    positive_cases = sum(1 for _, expected in CASES if expected is not None)
    negative_cases = len(CASES) - positive_cases
    top1_hits = 0
    rejected = 0
    final_correct = 0
    local_generated = 0
    latencies = []
    generation_latencies = []
    ranks = []
    answers = []
    hits_at_k = {k: 0 for k in (1, 3, 5, 10)}
    ndcg_at_k = {k: 0.0 for k in (1, 3, 5, 10)}

    for question, expected in CASES:
        started = time.perf_counter()
        response = client.post("/api/query", json={"question": question, "deep": False})
        elapsed_ms = (time.perf_counter() - started) * 1000
        latencies.append(elapsed_ms)
        answer = response.get_json() or {}
        matched = answer.get("matched_id")
        if answer.get("generation_ms"):
            generation_latencies.append(float(answer["generation_ms"]))

        if expected is None:
            correct = matched is None
            if correct:
                rejected += 1
                final_correct += 1
            rank = None
        else:
            if matched == expected:
                top1_hits += 1
            retrieved_ids = [item.get("id") for item in answer.get("retrieved", [])]
            rank = retrieved_ids.index(expected) + 1 if expected in retrieved_ids else None
            ranks.append(rank)
            if rank:
                for k in hits_at_k:
                    if rank <= k:
                        hits_at_k[k] += 1
                for k in ndcg_at_k:
                    if rank <= k:
                        ndcg_at_k[k] += 1 / log2(rank + 1)
            reference = expected_entries[expected]
            cause_match = [item.get("label") for item in answer.get("causes", [])] == [item["label"] for item in reference["causes"]]
            action_match = answer.get("actions", []) == reference["actions"]
            source_match = any(expected in str(source) for source in answer.get("sources", []))
            assessment_present = len(str(answer.get("assessment", "")).strip()) >= 4
            correct = bool(matched == expected and cause_match and action_match and source_match and assessment_present)
            if correct:
                final_correct += 1
            if answer.get("model_provider") == "local":
                local_generated += 1
        answers.append({
            "question": question,
            "expected_id": expected,
            "matched_id": matched,
            "title": answer.get("title", ""),
            "model": answer.get("model", ""),
            "percent": round(elapsed_ms, 1),
            "correct": correct,
            "assessment": answer.get("assessment", ""),
        })

    recall_at_k = {k: round(hits_at_k[k] / positive_cases, 4) for k in hits_at_k}
    precision_at_k = {k: round(hits_at_k[k] / positive_cases / k, 4) for k in hits_at_k}
    reciprocal_ranks = [1 / rank for rank in ranks if rank]
    mrr = round(sum(reciprocal_ranks) / positive_cases, 4)
    ndcg = {k: round(ndcg_at_k[k] / positive_cases, 4) for k in ndcg_at_k}
    top1_accuracy = round(top1_hits / positive_cases, 4)
    answer_accuracy = round(final_correct / len(CASES), 4)
    retrieval_recall = recall_at_k[5]
    return {
        "cases": len(CASES),
        "positive_cases": positive_cases,
        "negative_cases": negative_cases,
        "top1_hits": top1_hits,
        "top1_accuracy": top1_accuracy,
        "rejection_rate": round(rejected / negative_cases, 4),
        "recall_at_k": recall_at_k,
        "precision_at_k": precision_at_k,
        "mrr": mrr,
        "ndcg_at_k": ndcg,
        "final_correct": final_correct,
        "answer_accuracy": answer_accuracy,
        "local_generation_rate": round(local_generated / positive_cases, 4),
        "avg_response_ms": round(statistics.fmean(latencies), 1),
        "p95_response_ms": round(_percentile(latencies, 0.95), 1),
        "max_response_ms": round(max(latencies), 1),
        "avg_generation_ms": round(statistics.fmean(generation_latencies), 1) if generation_latencies else 0,
        "targets": {
            "recall_at_5": retrieval_recall >= 0.90,
            "answer_accuracy": answer_accuracy >= 0.80,
            "top1_exact": top1_accuracy >= 0.75,
            "response_time": max(latencies) <= 3000,
        },
        "answers": answers,
    }


if __name__ == "__main__":
    result = run()
    print(f"测试问题: {result['cases']}（正例 {result['positive_cases']}，负例 {result['negative_cases']}）")
    print(f"召回率 Recall@5: {result['recall_at_k'][5] * 100:.1f}%")
    print(f"最终解答准确率: {result['answer_accuracy'] * 100:.1f}% ({result['final_correct']}/{result['cases']})")
    print(f"精确匹配 Top-1 准确率: {result['top1_accuracy'] * 100:.1f}% ({result['top1_hits']}/{result['positive_cases']})")
    print("Recall@k: " + ", ".join(f"R@{k}={value * 100:.1f}%" for k, value in result["recall_at_k"].items()))
    print("Precision@k: " + ", ".join(f"P@{k}={value * 100:.1f}%" for k, value in result["precision_at_k"].items()))
    print(f"MRR: {result['mrr'] * 100:.1f}%")
    print("NDCG@k: " + ", ".join(f"NDCG@{k}={value * 100:.1f}%" for k, value in result["ndcg_at_k"].items()))
    print(f"非领域问题拒绝率: {result['rejection_rate'] * 100:.1f}%")
    print(f"本地模型生成占比: {result['local_generation_rate'] * 100:.1f}%")
    print(f"响应时间: 平均 {result['avg_response_ms']} ms, P95 {result['p95_response_ms']} ms, 最大 {result['max_response_ms']} ms")
    print("目标核验: " + str(result["targets"]))
