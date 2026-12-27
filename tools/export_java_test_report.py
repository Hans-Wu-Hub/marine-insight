"""从Java后端74题实测结果生成提交测试报告，不重新伪造或预填专家结论。"""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data" / "java_evaluation_results.json"
OUTPUT = ROOT / "deliverables" / "测试报告.md"


def pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def cell(value) -> str:
    return str(value if value is not None else "-").replace("|", "\\|").replace("\n", " ")


def main() -> None:
    result = json.loads(SOURCE.read_text(encoding="utf-8"))
    summary, answers, backend = result["summary"], result["answers"], result["backend"]
    targets = summary["targets"]
    lines = [
        "# 船擎智检测试报告（Java后端内部自动回归）",
        "",
        f"- 采集时间：{result['captured_at']}",
        f"- 后端语言：{backend['language']}；服务：{backend['service']}",
        f"- 生成模型：{backend['local_llm']['model']}，引擎：{backend['local_llm']['engine']}",
        f"- 向量模型：{backend['embedding']['model']}，引擎：{backend['embedding']['engine']}",
        "- 测试方式：实际启动Java Spring Boot JAR，通过HTTP逐题调用/api/query，每题使用新问题文本；预热只使用非测试问题。",
        "- 证据边界：本报告为内部自动回归，不是命题单位官方测试，也不是领域专家盲评。自动口径不能替代专家最终解答准确率。",
        "",
        "## 1. 指标核验",
        "",
        "| 指标 | 赛题目标 | Java后端自测 | 核验 |",
        "| --- | --- | --- | --- |",
        f"| Recall@5 | ≥90% | {pct(summary['recall_at_k']['5'])} | {'内部达到' if targets['recall_at_5'] else '未达到'} |",
        f"| 最终解答准确率（自动口径） | ≥80% | {pct(summary['answer_accuracy'])}（{summary['final_correct']}/{summary['cases']}） | {'内部达到' if targets['answer_accuracy'] else '未达到'} |",
        f"| Top-1精确匹配 | ≥75% | {pct(summary['top1_accuracy'])}（{summary['top1_hits']}/{summary['positive_cases']}） | {'内部达到' if targets['top1_exact'] else '未达到'} |",
        f"| 单轮响应最大值 | ≤3000 ms | {summary['max_response_ms']:.1f} ms | {'内部达到' if targets['response_time'] else '未达到'} |",
        "",
        "自动口径：命中正确知识编号、原因列表逐项一致、维修步骤一致、来源包含对应编号且本地模型结论非空。",
        "",
        "## 2. 性能与生成",
        "",
        f"- 测试题数：{summary['cases']}，领域正例{summary['positive_cases']}、非领域负例{summary['negative_cases']}。",
        f"- Recall@1 {pct(summary['recall_at_k']['1'])}，Recall@3 {pct(summary['recall_at_k']['3'])}，Recall@5 {pct(summary['recall_at_k']['5'])}，Recall@10 {pct(summary['recall_at_k']['10'])}。",
        f"- MRR {pct(summary['mrr'])}，NDCG@1 {pct(summary['ndcg_at_k']['1'])}，NDCG@5 {pct(summary['ndcg_at_k']['5'])}。",
        f"- 非领域拒绝率{pct(summary['rejection_rate'])}；本地模型生成占比{pct(summary['local_generation_rate'])}。",
        f"- HTTP单轮：平均{summary['avg_response_ms']:.1f} ms，P95 {summary['p95_response_ms']:.1f} ms，最大{summary['max_response_ms']:.1f} ms。",
        f"- 本地Qwen生成平均耗时{summary['avg_generation_ms']:.1f} ms。",
        "- Spring Boot与模型预热启动约6秒；进程工作集约921 MB、私有提交约1357 MB，均低于8 GB。",
        "",
        "## 3. 逐题系统响应",
        "",
        "| 序号 | 测试问题 | 期望编号 | Java匹配 | 系统标题 | 生成模型 | 耗时ms | 结果 |",
        "| ---: | --- | --- | --- | --- | --- | ---: | --- |",
    ]
    for index, item in enumerate(answers, start=1):
        lines.append(
            f"| {index} | {cell(item['question'])} | {cell(item['expected_id'])} | {cell(item['matched_id'])} | "
            f"{cell(item['title'])} | {cell(item['model'])} | {item['percent']:.1f} | {'通过' if item['correct'] else '未通过'} |"
        )
    lines.extend(["", "## 4. 边界失败与专家评测", ""])
    for item in answers:
        if not item["correct"]:
            lines.append(f"- **{item['question']}**：期望{item['expected_id']}，Java返回{item['matched_id']}，结论“{item['assessment']}”。保留为边界失败题。")
    lines.extend([
        "",
        "专家评测字段见deliverables/专家评测记录表.csv。专家判定、评分、意见、代号和日期保持空白，由实际领域专家填写。",
        "",
        "## 5. 复现",
        "",
        "~~~powershell",
        "cd E:\\Project\\java-backend",
        "mvn -q -DskipTests package",
        "java -jar target\\marine-insight-java.jar",
        "# 另一个终端",
        "python -m tools.evaluate_java_backend --base-url http://127.0.0.1:4173",
        "python -m tools.export_java_test_report",
        "~~~",
        "",
    ])
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print("saved:", OUTPUT)


if __name__ == "__main__":
    main()
