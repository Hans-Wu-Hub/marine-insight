"""按五人分工生成五份成员代码包，保留主项目目录结构。"""

from __future__ import annotations

from datetime import datetime
import hashlib
from pathlib import Path
import subprocess
import zipfile


ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "deliverables" / "团队成员代码包"

SPECS = [
    {
        "member": "成员一",
        "archive": "成员一_项目负责人与RAG",
        "filename": "成员一_项目负责人与RAG_代码包.zip",
        "role": "项目负责人、RAG与后端架构",
        "owned": [
            "团队分工/02_成员一_项目负责人与RAG.md",
            "团队分工/学习与操作/成员一_使用说明.md",
            "团队分工/学习与操作/成员一_学习与操作文档.md",
            "团队分工/网站快照/01_智能诊断工作台.png",
            "团队分工/网站快照/02_主机故障诊断结果.png",
            "团队分工/网站快照/03_历史对话管理.png",
            "java-backend/pom.xml",
            "java-backend/README.md",
            "java-backend/src/main/resources/application.properties",
            "java-backend/src/main/java/com/marineinsight/MarineInsightApplication.java",
            "java-backend/src/main/java/com/marineinsight/config/AppPaths.java",
            "java-backend/src/main/java/com/marineinsight/config/SettingsService.java",
            "java-backend/src/main/java/com/marineinsight/config/WebConfig.java",
            "java-backend/src/main/java/com/marineinsight/retrieval/KeywordRetriever.java",
            "java-backend/src/main/java/com/marineinsight/retrieval/RetrieverService.java",
            "java-backend/src/main/java/com/marineinsight/ml/BertTokenizer.java",
            "java-backend/src/main/java/com/marineinsight/ml/OnnxEmbeddingService.java",
            "java-backend/src/main/java/com/marineinsight/ml/LocalLlamaService.java",
            "java-backend/src/main/java/com/marineinsight/rag/QaService.java",
            "java-backend/src/main/java/com/marineinsight/web/ApiController.java",
            "java-backend/src/main/java/com/marineinsight/web/StaticController.java",
            "docs/01-需求分析与技术选型报告.md",
            "docs/05-RAG系统开发.md",
        ],
        "note": "当前实现为Java 17 Spring Boot、ONNX Runtime Java与llama.cpp Java绑定；入口MarineInsightApplication，问答编排QaService，三路融合RetrieverService。",
    },
    {
        "member": "成员二",
        "archive": "成员二_知识图谱与数据工程",
        "filename": "成员二_知识图谱与数据工程_代码包.zip",
        "role": "知识图谱与数据工程",
        "owned": [
            "团队分工/03_成员二_知识图谱与数据工程.md",
            "团队分工/学习与操作/成员二_使用说明.md",
            "团队分工/学习与操作/成员二_学习与操作文档.md",
            "团队分工/网站快照/04_故障知识库.png",
            "团队分工/网站快照/05_知识图谱_主机滑油.png",
            "团队分工/网站快照/06_知识图谱_电气绝缘.png",
            "团队分工/网站快照/07_设备监测.png",
            "团队分工/网站快照/09_数据源管理.png",
            "java-backend/src/main/java/com/marineinsight/data/KnowledgeRepository.java",
            "java-backend/src/main/java/com/marineinsight/graph/OntologyService.java",
            "java-backend/src/main/java/com/marineinsight/graph/GraphDatabaseService.java",
            "java-backend/src/main/java/com/marineinsight/sensor/SensorService.java",
            "java-backend/src/main/java/com/marineinsight/sensor/UciNavalService.java",
            "tools/__init__.py",
            "tools/build_artifacts.py",
            "tools/verify_neo4j.py",
            "tools/telemetry_simulator.py",
            "tools/neo4j_harness/pom.xml",
            "tools/neo4j_harness/src/main/java/local/marine/neo4j/VerifyServer.java",
            "data/knowledge_units.jsonl",
            "data/knowledge_graph.json",
            "data/ontology_schema.json",
            "data/fault_cases_annotated.json",
            "data/neo4j_verification.json",
            "data/sensor_snapshot.json",
            "data/uci_naval_propulsion.txt",
            "docs/知识体系与术语规范.md",
            "docs/知识图谱设计文档.md",
            "docs/数据来源与标注审计说明.md",
            "docs/Neo4j验证报告.md",
            "docs/02-知识图谱设计与数据处理.md",
            "docs/03-实体抽取与关系标注.md",
            "docs/04-构建知识图谱与导入数据.md",
            "docs/code_ontology.png",
            "docs/code_graph_store.png",
            "docs/code_retrieval_fusion.png",
        ],
        "note": "当前实现为Java本体OntologyService、Neo4j Java Driver GraphDatabaseService与Java遥测SensorService；数据文件保持645条与7,248条关系。",
    },
    {
        "member": "成员三",
        "archive": "成员三_前端与交互设计",
        "filename": "成员三_前端与交互设计_代码包.zip",
        "role": "前端与交互设计",
        "owned": [
            "团队分工/04_成员三_前端与交互设计.md",
            "团队分工/学习与操作/成员三_使用说明.md",
            "团队分工/学习与操作/成员三_学习与操作文档.md",
            "团队分工/网站快照/01_智能诊断工作台.png",
            "团队分工/网站快照/02_主机故障诊断结果.png",
            "团队分工/网站快照/03_历史对话管理.png",
            "团队分工/网站快照/04_故障知识库.png",
            "团队分工/网站快照/05_知识图谱_主机滑油.png",
            "团队分工/网站快照/06_知识图谱_电气绝缘.png",
            "团队分工/网站快照/07_设备监测.png",
            "团队分工/网站快照/08_诊断报告.png",
            "团队分工/网站快照/09_数据源管理.png",
            "团队分工/网站快照/10_系统设置.png",
            "index.html",
            "styles.css",
            "app.js",
            "docs/06-交互界面说明.md",
            "docs/code_app.png",
        ],
        "note": "前端为原生HTML/CSS/JS，无构建步骤；接口字段以成员一、成员二后端返回为准。历史对话和报告状态通过浏览器localStorage保存。",
    },
    {
        "member": "成员四",
        "archive": "成员四_算法评测与质量保障",
        "filename": "成员四_算法评测与质量保障_代码包.zip",
        "role": "算法评测与质量保障",
        "owned": [
            "团队分工/05_成员四_算法评测与质量保障.md",
            "团队分工/学习与操作/成员四_使用说明.md",
            "团队分工/学习与操作/成员四_学习与操作文档.md",
            "团队分工/网站快照/02_主机故障诊断结果.png",
            "团队分工/网站快照/08_诊断报告.png",
            "java-backend/src/test/java/com/marineinsight/JavaBackendIntegrationTest.java",
            "tools/__init__.py",
            "tools/evaluate_java_backend.py",
            "tools/export_test_report.py",
            "tools/export_expert_review.py",
            "tools/telemetry_simulator.py",
            "deliverables/测试报告.md",
            "deliverables/专家评测记录表.csv",
            "data/java_evaluation_results.json",
            "data/java_evaluation_cases.json",
            "data/evaluation_results.json",
            "data/runtime_measurement.json",
            "docs/07-系统测试与优化.md",
            "docs/专家评测说明.md",
        ],
        "note": "Java后端测试使用JUnit 5与Spring Boot Test，74题HTTP回归脚本为tools/evaluate_java_backend.py；结果均为内部自动回归，专家表保持空白。",
    },
    {
        "member": "成员五",
        "archive": "成员五_部署文档与展示",
        "filename": "成员五_部署文档与展示_代码包.zip",
        "role": "部署交付、文档与展示",
        "owned": [
            "团队分工/06_成员五_部署文档与展示.md",
            "团队分工/学习与操作/成员五_使用说明.md",
            "团队分工/学习与操作/成员五_学习与操作文档.md",
            "团队分工/网站快照/01_智能诊断工作台.png",
            "团队分工/网站快照/10_系统设置.png",
            "团队分工/00_先看这里.md",
            "团队分工/01_五人分工总表.md",
            "团队分工/08_协作规则与验收节点.md",
            "java-backend/pom.xml",
            "java-backend/README.md",
            "java-backend/src/main/resources/application.properties",
            "java-backend/src/main/java/com/marineinsight/MarineInsightApplication.java",
            "tools/__init__.py",
            "tools/download_models.py",
            "tools/export_bge_onnx.py",
            "tools/build_model_manifest.py",
            "tools/draw_call_graph.py",
            "tools/make_code_screenshots.py",
            "tools/capture_team_snapshots.py",
            "tools/make_video.py",
            "tools/package_deliverable.py",
            "tools/package_team_code.py",
            "tools/package_member_codes.py",
            "data/model_manifest.json",
            "docs/项目概要介绍.md",
            "docs/项目详细方案.md",
            "docs/08-文档撰写与成果封装.md",
            "docs/离线部署与模型清单.md",
            "docs/源代码调用关系图.png",
            "docs/code_local_llm.png",
            "docs/code_qa_chain.png",
            "README.md",
            "PROJECT_STATUS.md",
            "REFERENCES.md",
            "start.ps1",
            "run_checks.ps1",
            "Dockerfile",
            "docker-compose.yml",
            ".dockerignore",
            ".github/workflows/ci.yml",
        ],
        "note": "当前部署为Java 17 Maven/Spring Boot JAR，Docker为Maven多阶段构建；Python仅保留作模型下载/ONNX导出与旧版对照，不参与Java后端运行。",
    },
]

EXCLUDE_PARTS = {"__pycache__", ".pytest_cache", "target"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".npz"}
COMMON_FILES = [
    "团队分工/07_代码归属清单.csv",
    "团队分工/快照/代码归属清单_快照.png",
]


def _version() -> str:
    try:
        commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, encoding="utf-8").strip()
        subject = subprocess.check_output(["git", "log", "-1", "--pretty=%s"], cwd=ROOT, encoding="utf-8", errors="replace").strip()
        return f"{commit} {subject}"
    except (OSError, subprocess.CalledProcessError):
        return "未从Git读取版本"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    version = _version()
    summaries = []
    for spec in SPECS:
        output = OUT_DIR / spec["filename"]
        files: list[tuple[Path, str]] = []
        seen = set()
        for relative in spec["owned"] + COMMON_FILES:
            path = ROOT / relative
            if not path.is_file():
                raise FileNotFoundError(f"{spec['member']} 缺少归属文件: {relative}")
            if any(part in Path(relative).parts for part in EXCLUDE_PARTS) or path.suffix in EXCLUDE_SUFFIXES:
                continue
            if relative not in seen:
                files.append((path, relative))
                seen.add(relative)
        files.sort(key=lambda pair: pair[1])
        readme = [
            f"# {spec['member']}代码包：{spec['role']}",
            "",
            f"- 生成时间：{now}",
            f"- 仓库版本：{version}",
            f"- 主责文件数量：{len(files)}",
            "",
            "## 使用方法",
            "",
            "1. 解压后目录结构与主项目一致，可将本包文件覆盖回同一版本的完整仓库。",
            "2. 本包是该成员主责的代码切片，不保证脱离其他成员模块独立运行；完整运行请使用船擎智检_五人分工代码包.zip。",
            "3. 先阅读 团队分工/学习与操作 目录下的使用说明.md，了解环境、运行和排错。",
            "4. 再按同目录的学习与操作文档完成源码阅读、动手任务、七日计划和验收。",
            "5. 本成员负责板块的最终网站截图位于 团队分工/网站快照，可用于对照界面、验收功能和编写报告。",
            "6. 模型权重、API密钥、缓存和大型交付成品不在本包中。",
            "",
            "## 职责提示",
            "",
            spec["note"],
            "",
            "## 包内主责文件",
            "",
            *[f"- {relative}" for _, relative in files],
            "",
        ]
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for path, relative in files:
                archive.write(path, f"{spec['archive']}/{relative}")
            archive.writestr(f"{spec['archive']}/成员包说明.md", "\n".join(readme).encode("utf-8"))
            archive.writestr(
                f"{spec['archive']}/成员包文件清单.txt",
                "\n".join([f"{relative} | {path.stat().st_size}" for path, relative in files]).encode("utf-8"),
            )
        summaries.append((spec, output, len(files) + 2))

    index_lines = [
        "# 五人成员代码包清单",
        "",
        f"- 生成时间：{now}",
        f"- 仓库版本：{version}",
        "",
        "| 成员 | 角色 | 压缩包 | 文件条目 | 大小 | SHA-256 |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    for spec, output, entries in summaries:
        index_lines.append(
            f"| {spec['member']} | {spec['role']} | {output.name} | {entries} | {output.stat().st_size / 1024:.1f} KB | {_sha256(output)} |"
        )
    (OUT_DIR / "00_成员代码包清单.md").write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    for spec, output, entries in summaries:
        print(f"{spec['member']}: {output.name} entries={entries} bytes={output.stat().st_size} sha256={_sha256(output)}")


if __name__ == "__main__":
    main()
