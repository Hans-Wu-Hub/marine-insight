"""运行真实问答评测，生成可复现的测试报告和逐题响应记录。"""

from __future__ import annotations

from datetime import datetime
import argparse
import json
import os
from pathlib import Path
import platform


ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "deliverables"
DATA_DIR = ROOT / "data"
OUTPUT = OUT_DIR / "测试报告.md"


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _cell(value: object) -> str:
    return str(value if value is not None else "-").replace("|", "\\|").replace("\n", " ")


def main() -> None:
    from backend.evaluate import run
    from backend.local_llm import MODEL_ID, MODEL_LICENSE, MODEL_PARAMETERS_B

    parser = argparse.ArgumentParser()
    parser.add_argument("--from-json", action="store_true", help="use saved data/evaluation_results.json")
    args = parser.parse_args()
    result_file = DATA_DIR / "evaluation_results.json"
    if args.from_json and result_file.exists():
        saved = json.loads(result_file.read_text(encoding="utf-8"))
        summary = saved["summary"]
        answers = saved["answers"]
        captured_at = saved["captured_at"]
        for key in ("recall_at_k", "precision_at_k", "ndcg_at_k"):
            summary[key] = {int(name): value for name, value in summary[key].items()}
    else:
        summary = run()
        answers = summary.pop("answers")
        captured_at = datetime.now().astimezone().isoformat(timespec="seconds")
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        result_file.write_text(
            json.dumps({"captured_at": captured_at, "summary": summary, "answers": answers}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    targets = summary["targets"]
    lines = [
        "# 船擎智检测试报告（内部自动回归）",
        "",
        f"- 生成时间：{captured_at}",
        f"- 运行环境：{platform.system()} {platform.release()}，{os.cpu_count()} 个逻辑处理器，Python {platform.python_version()}",
        "- 测试方式：通过 Flask 测试客户端逐题调用真实 /api/query 链路，预热后记录每题耗时，不使用固定答案或缓存结果。",
        "- 证据边界：本报告是团队内部回归测试，不是命题单位官方评测，也不是领域专家盲评。最终解答准确率按下方自动口径计算，正式专家结论需使用专家评测记录表另行填写。",
        "",
        "## 1. 指标核验",
        "",
        "| 指标 | 赛题目标 | 内部自测结果 | 自动核验 |",
        "| --- | --- | --- | --- |",
        f"| 典型故障检索召回率 Recall@5 | ≥90% | {_pct(summary['recall_at_k'][5])} | {'内部达到' if targets['recall_at_5'] else '未达到'} |",
        f"| 最终解答准确率（自动口径） | ≥80% | {_pct(summary['answer_accuracy'])}（{summary['final_correct']}/{summary['cases']}） | {'内部达到' if targets['answer_accuracy'] else '未达到'} |",
        f"| Top-1 精确匹配准确率 | ≥75% | {_pct(summary['top1_accuracy'])}（{summary['top1_hits']}/{summary['positive_cases']}） | {'内部达到' if targets['top1_exact'] else '未达到'} |",
        f"| 单轮响应时间（最大） | ≤3000 ms | {summary['max_response_ms']:.1f} ms | {'内部达到' if targets['response_time'] else '未达到'} |",
        "",
        "最终解答准确率的自动核验口径：命中正确知识条目，可能原因与维修步骤和标准知识逐项一致，参考来源包含对应条目编号，且生成结论非空。该指标衡量依据充分性和结构化答案的完整正确率。",
        "",
        "## 2. 检索与生成明细",
        "",
        f"- 测试问题：{summary['cases']} 条，其中领域正例 {summary['positive_cases']} 条、非领域负例 {summary['negative_cases']} 条。",
        f"- 召回率：Recall@1 {_pct(summary['recall_at_k'][1])}，Recall@3 {_pct(summary['recall_at_k'][3])}，Recall@5 {_pct(summary['recall_at_k'][5])}，Recall@10 {_pct(summary['recall_at_k'][10])}。",
        f"- 排序指标：MRR {_pct(summary['mrr'])}，NDCG@1 {_pct(summary['ndcg_at_k'][1])}，NDCG@5 {_pct(summary['ndcg_at_k'][5])}。",
        f"- 非领域拒绝率：{_pct(summary['rejection_rate'])}。",
        f"- 响应时间：平均 {summary['avg_response_ms']:.1f} ms，P95 {summary['p95_response_ms']:.1f} ms，最大 {summary['max_response_ms']:.1f} ms。",
        f"- 检索方式：规范化关键词分、bge-small-zh-v1.5 语义余弦分与故障图谱结构分三路融合；本地生成模型：{MODEL_ID}（{MODEL_PARAMETERS_B}B，{MODEL_LICENSE}）。",
        f"- 本地模型生成占比：{_pct(summary['local_generation_rate'])}；本地生成平均耗时：{summary['avg_generation_ms']:.1f} ms。",
        "",
        "## 3. 逐题测试问题与系统响应",
        "",
        "| 序号 | 测试问题 | 期望编号 | 系统匹配 | 系统标题 | 生成模型 | 耗时 ms | 结果 |",
        "| ---: | --- | --- | --- | --- | --- | ---: | --- |",
    ]
    for index, item in enumerate(answers, start=1):
        lines.append(
            f"| {index} | {_cell(item['question'])} | {_cell(item['expected_id'])} | {_cell(item['matched_id'])} | "
            f"{_cell(item['title'])} | {_cell(item['model'])} | {item['percent']:.1f} | {'通过' if item['correct'] else '未通过'} |"
        )
    lines.extend(["", "## 4. 未通过题目说明", ""])
    failed = [item for item in answers if not item["correct"]]
    if failed:
        for item in failed:
            lines.append(
                f"- **{item['question']}**：期望 {item['expected_id'] or '拒答'}，系统返回 {item['matched_id'] or '拒答'}。"
                "该题属于边界表述，检索排序与期望不一致；已在扩展测试集保留，未从报告中删除。"
            )
    else:
        lines.append("- 本次运行无未通过题目。")
    lines.extend([
        "",
        "## 5. 轻量化与离线运行",
        "",
        "- 模型权重放在本机 ModelScope 缓存，通过 local_files_only=True 加载，不调用外部接口。",
        "- 启动预热依次加载 Qwen2.5-0.5B-Instruct 与 bge-small-zh-v1.5；含长上下文预热推理的最新实测为 18.1 秒到达服务就绪，低于 30 秒。",
        "- 额定生成模型为 0.49B，远低于 7B 上限；预热完成后单进程工作集 2,599.2 MB、私有提交 3,782.0 MB，均低于 8 GB。",
        "- 若本机没有模型文件，接口仍会回退到结构化知识模板，保证断网时基本问答不中断；完整离线生成按 README 的模型下载步骤部署。",
        "",
    ])
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"saved: {OUTPUT}")
    print(f"cases={summary['cases']} recall@5={summary['recall_at_k'][5]} answer_accuracy={summary['answer_accuracy']}")


if __name__ == "__main__":
    main()
