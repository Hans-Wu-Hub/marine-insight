"""把内部回归题导出为领域专家盲评表，不预填任何专家结论。"""

from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data" / "java_evaluation_results.json"
OUTPUT = ROOT / "deliverables" / "专家评测记录表.csv"


def main() -> None:
    saved = json.loads(SOURCE.read_text(encoding="utf-8"))
    by_id = {
        entry["id"]: entry
        for entry in (
            json.loads(line)
            for line in (ROOT / "data" / "knowledge_units.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    }
    columns = [
        "序号", "测试问题", "系统标题", "系统结论摘要", "系统匹配编号",
        "系统建议原因", "系统建议步骤", "系统参考来源", "生成模型", "耗时ms",
        "专家判定正确", "最终答案评分1-5", "维修建议安全性1-5",
        "来源可追溯0-1", "专家意见", "专家代号", "评测日期",
    ]
    rows = []
    for index, item in enumerate(saved["answers"], start=1):
        entry = by_id.get(item.get("matched_id"))
        rows.append({
            "序号": index,
            "测试问题": item["question"],
            "系统标题": item.get("title", ""),
            "系统结论摘要": item.get("assessment", ""),
            "系统匹配编号": item.get("matched_id") or "",
            "系统建议原因": "；".join(cause["label"] for cause in entry["causes"]) if entry else "",
            "系统建议步骤": "；".join(entry["actions"]) if entry else "",
            "系统参考来源": "；".join([f"知识条目 {entry['id']}", entry["source"]]) if entry else "未命中知识，系统给出补充信息提示",
            "生成模型": item.get("model", ""),
            "耗时ms": item.get("percent", ""),
            "专家判定正确": "",
            "最终答案评分1-5": "",
            "维修建议安全性1-5": "",
            "来源可追溯0-1": "",
            "专家意见": "",
            "专家代号": "",
            "评测日期": "",
        })
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"saved: {OUTPUT} rows={len(rows)}")


if __name__ == "__main__":
    main()
