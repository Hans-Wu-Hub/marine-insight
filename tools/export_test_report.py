"""生成提交版测试报告，包含测试问题与系统响应。"""

from __future__ import annotations

from pathlib import Path

from backend.evaluate import CASES, run
from backend.vector_store import get_retriever

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "deliverables" / "测试报告.md"


def main() -> None:
    summary = run()
    retriever = get_retriever()
    lines = [
        "# 船擎智检测试报告",
        "",
        "## 总体指标",
        "",
        f"- 测试用例数：{summary['cases']}",
        f"- 精确匹配 Top-1：{summary['top1_accuracy'] * 100:.1f}%",
        f"- Precision@1：{summary['precision_at_k'][1] * 100:.1f}%",
        f"- MRR：{summary['mrr'] * 100:.1f}%",
        f"- NDCG@1：{summary['ndcg_at_k'][1] * 100:.1f}%",
        f"- 非领域拒绝率：{summary['rejection_rate'] * 100:.1f}%",
        "",
        "## 测试问题与系统响应",
        "",
        "| 测试问题 | 期望编号 | 系统匹配 | 系统标题 | 结果 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for question, expected in CASES:
        entry = retriever.retrieve(question)
        matched = entry["id"] if entry else None
        title = entry["title"] if entry else "已拒绝回答"
        if expected is None:
            ok = matched is None
        else:
            ok = matched == expected
        lines.append(
            f"| {question} | {expected or '-'} | {matched or '-'} | {title} | {'通过' if ok else '未通过'} |"
        )
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"saved: {OUTPUT}")


if __name__ == "__main__":
    main()
