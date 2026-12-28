"""将课程答辩提交材料与纯代码文件导出到 D 盘。"""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DEST = Path(r"D:\船擎智检_课程答辩提交材料")

CLASS_NAME = "24 软工 03 班"
MEMBERS = [
    ("成员一", "吴忧", "20244350305", "项目负责人、Java RAG 与后端架构"),
    ("成员二", "李浚加", "20244350303", "Java 知识图谱与数据工程"),
    ("成员三", "邓荣祺", "20244350309", "前端与交互设计"),
    ("成员四", "李睿峰", "20244350320", "算法评测与质量保障"),
    ("成员五", "王晨屹", "20244350332", "部署、文档与展示"),
]

CORE_TOOLS = [
    "__init__.py",
    "download_models.py",
    "build_model_manifest.py",
    "export_bge_onnx.py",
    "evaluate_java_backend.py",
    "export_java_test_report.py",
    "export_expert_review.py",
    "telemetry_simulator.py",
    "verify_neo4j.py",
]

DATA_FILES = [
    "BAAI__bge-small-zh-v1.5_embeddings.npz",
    "fault_cases_annotated.json",
    "java_evaluation_cases.json",
    "java_evaluation_results.json",
    "knowledge_graph.json",
    "knowledge_units.jsonl",
    "neo4j_verification.json",
    "ontology_schema.json",
    "runtime_measurement.json",
    "sensor_snapshot.json",
    "settings.json",
    "uci_naval_propulsion.txt",
]


def iter_files(base: Path):
    return sorted(p for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def add_file(zf: zipfile.ZipFile, src: Path, arc: str) -> None:
    data = src.read_bytes()
    if src.name == "java_evaluation_results.json":
        data = data.decode("utf-8").replace("C:\\\\Users\\\\39621", "<USER_HOME>").encode("utf-8")
    zf.writestr(arc, data)


def source_entries() -> list[tuple[Path, str]]:
    entries: list[tuple[Path, str]] = []
    root_files = [
        "README.md", "index.html", "styles.css", "app.js",
        "start.ps1", "run_checks.ps1", "Dockerfile", "docker-compose.yml", ".gitignore",
    ]
    for name in root_files:
        p = ROOT / name
        if p.exists():
            entries.append((p, name))
    # Java backend source
    for p in iter_files(ROOT / "java-backend"):
        rel = p.relative_to(ROOT)
        if "target" in rel.parts:
            continue
        entries.append((p, rel.as_posix()))
    # Runtime data needed for a local run/test
    for name in DATA_FILES:
        p = ROOT / "data" / name
        if p.exists():
            entries.append((p, f"data/{name}"))
    # Docs
    for p in iter_files(ROOT / "docs"):
        entries.append((p, p.relative_to(ROOT).as_posix()))
    # Team collaboration docs (text only)
    team = ROOT / "团队分工"
    for p in sorted(team.iterdir()):
        if p.is_file() and p.suffix.lower() in {".md", ".csv"}:
            entries.append((p, p.relative_to(ROOT).as_posix()))
    for sub in ("学习与操作", "快照"):
        d = team / sub
        if d.exists():
            for p in sorted(d.iterdir()):
                if p.is_file() and p.suffix.lower() in {".md", ".csv"}:
                    entries.append((p, p.relative_to(ROOT).as_posix()))
    # Core tools
    for name in CORE_TOOLS:
        p = ROOT / "tools" / name
        if p.exists():
            entries.append((p, f"tools/{name}"))
    return entries


def make_source_zip(dest: Path) -> None:
    entries = source_entries()
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for src, rel in entries:
            add_file(zf, src, f"船擎智检_源代码/{rel}")
        zf.writestr("船擎智检_源代码/提交说明.md", submission_note(source_zip=True))


def docs_entries() -> list[tuple[Path, str]]:
    entries: list[tuple[Path, str]] = []
    for p in iter_files(ROOT / "docs"):
        entries.append((p, p.relative_to(ROOT).as_posix()))
    for name in ("测试报告.md", "专家评测记录表.csv", "船擎智检答辩问答准备.docx", "船擎智检演示讲解文稿.docx", "船擎智检演示讲解文稿.md", "船擎智检演示口播稿.md", "船擎智检_非SpringBoot技术教程.docx", "船擎智检_非SpringBoot技术教程.md"):
        p = ROOT / "deliverables" / name
        if p.exists():
            entries.append((p, f"deliverables/{name}"))
    readme = ROOT / "README.md"
    if readme.exists():
        entries.append((readme, "README.md"))
    return entries


def make_docs_zip(dest: Path) -> None:
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for src, rel in docs_entries():
            zf.write(src, f"船擎智检_项目文档材料/{rel}")
        zf.writestr("船擎智检_项目文档材料/00_文档材料清单.md", docs_note())


def copy_pure_code(dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "styles.css", "app.js", "start.ps1", "run_checks.ps1", "Dockerfile", "docker-compose.yml"):
        p = ROOT / name
        if p.exists():
            shutil.copy2(p, dest / name)
    jb_dst = dest / "java-backend"
    jb_dst.mkdir(exist_ok=True)
    for name in ("pom.xml", "README.md"):
        shutil.copy2(ROOT / "java-backend" / name, jb_dst / name)
    shutil.copytree(ROOT / "java-backend" / "src", jb_dst / "src", dirs_exist_ok=True)
    # The uncompressed copy is also a directly runnable folder. Include the
    # runtime data and the already-built executable JAR so start.ps1 does not
    # depend on E:\Project or on rebuilding with Maven.
    data_dst = dest / "data"
    data_dst.mkdir(exist_ok=True)
    for name in DATA_FILES:
        p = ROOT / "data" / name
        if p.exists():
            shutil.copy2(p, data_dst / name)
    jar = ROOT / "java-backend" / "target" / "marine-insight-java.jar"
    if jar.exists():
        target_dst = jb_dst / "target"
        target_dst.mkdir(exist_ok=True)
        shutil.copy2(jar, target_dst / jar.name)
    t_dst = dest / "tools"
    t_dst.mkdir(exist_ok=True)
    for name in CORE_TOOLS:
        p = ROOT / "tools" / name
        if p.exists():
            shutil.copy2(p, t_dst / name)
    (dest / "README_纯代码目录.txt").write_text(
        "本目录是“船擎智检”项目未压缩的代码副本：前端 index.html / styles.css / app.js，"
        "Java 后端 java-backend/src 与 pom.xml，模型/评测工具 tools/，以及启动脚本。\n"
        "为便于直接演示，目录同时附带运行所需的 data 数据文件和已构建的 java-backend/target/marine-insight-java.jar。\n"
        "在 PowerShell 进入本目录运行 .\\start.ps1，然后访问 http://127.0.0.1:4173 。\n"
        "本地模型权重约743 MB，使用当前用户的 ~/.cache/modelscope 缓存，不在本目录内；"
        "缺少模型时后端会给出降级提示，完整离线部署方法见 02_源代码 压缩包内的 README.md。\n"
        "完整文档、模型说明和团队分工见 02_源代码/船擎智检_源代码.zip 与 README.md。\n",
        encoding="utf-8",
    )


def submission_note(source_zip: bool = False) -> str:
    lines = [
        "# 船擎智检课程答辩提交说明",
        "",
        f"班级：{CLASS_NAME}",
        "",
        "| 成员 | 姓名 | 学号 | 角色 |",
        "| --- | --- | --- | --- |",
    ]
    for role, name, sid, duty in MEMBERS:
        lines.append(f"| {role} | {name} | {sid} | {duty} |")
    lines += [
        "",
        "## 提交文件对应关系",
        "",
        "1. 答辩 PPT（pptx）：01_答辩PPT/船擎智检_答辩PPT.pptx；首页已注明小组成员姓名、班级、学号。",
        "2. 带 README 的源代码（zip）：02_源代码/船擎智检_源代码.zip；README.md 含小组成员分工，压缩包内含 Java 后端、前端、数据、文档与核心工具。",
        "3. 服务外包赛题相关文档材料（选交）：03_项目文档材料_选交/船擎智检_项目文档材料.zip；包含项目概要、详细方案、知识体系规范、图谱设计、实体标注、RAG 开发、界面说明、测试报告、专家评测表、答辩问答、演示讲解文稿与非SpringBoot技术教程。",
        "4. 管理后端开发小组心得及课程改进建议（doc）：04_心得报告/船擎智检_管理小组心得与课程改进建议.doc。",
        "5. 纯代码文件：05_纯代码文件/，为前端、Java 后端源码/测试、核心 tools 与启动脚本的未压缩副本，并附带运行数据与已构建的可执行 JAR，可直接运行 start.ps1 演示。",
        "",
        "说明：模型权重文件（bge ONNX、Qwen GGUF，缓存约 742 MB）不随源代码压缩包提交，下载与离线部署方法见源代码包 README.md 和 docs/离线部署与模型清单.md。",
    ]
    return "\n".join(lines) + "\n"


def docs_note() -> str:
    return """# 船擎智检项目文档材料清单（选交）

本压缩包为服务外包赛题相关的项目文档性材料，供需要时选择和查阅。

- docs/01-需求分析与技术选型报告.md
- docs/02-知识图谱设计与数据处理.md
- docs/03-实体抽取与关系标注.md
- docs/04-构建知识图谱与导入数据.md
- docs/05-RAG系统开发.md
- docs/06-交互界面说明.md
- docs/07-系统测试与优化.md
- docs/08-文档撰写与成果封装.md
- docs/知识体系与术语规范.md、知识图谱设计文档.md、数据来源与标注审计说明.md、专家评测说明.md、Neo4j验证报告.md、离线部署与模型清单.md
- docs/源代码调用关系图.png 与代码截图（如 code_*.png）
- deliverables/测试报告.md、专家评测记录表.csv
- deliverables/船擎智检答辩问答准备.docx
- deliverables/船擎智检演示讲解文稿.docx / .md、船擎智检演示口播稿.md
- deliverables/船擎智检_非SpringBoot技术教程.docx / .md（ONNX、bge、WordPiece、混合检索、llama.cpp、GGUF、遥测与离线运行教程）
- README.md（含班级与成员分工）

注意：测试报告中的 97.3% / 97.1% 等为团队内部自动回归指标，不是领域专家盲评；专家评测记录表判定栏留空，待真实专家填写。
"""


def main() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    if DEST.exists():
        resolved = DEST.resolve()
        if resolved != Path(r"D:\船擎智检_课程答辩提交材料").resolve():
            raise RuntimeError(f"unexpected destination: {resolved}")
        # Keep the root and the pure-code directory itself. The user's
        # PowerShell may currently be inside 05_纯代码文件, which prevents
        # Windows from removing that directory even though its contents can
        # be replaced in place.
        for child in DEST.iterdir():
            if child.name == "05_纯代码文件" and child.is_dir():
                for nested in child.iterdir():
                    if nested.is_dir():
                        shutil.rmtree(nested)
                    else:
                        nested.unlink()
            elif child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    (DEST / "01_答辩PPT").mkdir(parents=True)
    (DEST / "02_源代码").mkdir(parents=True)
    (DEST / "03_项目文档材料_选交").mkdir(parents=True)
    (DEST / "04_心得报告").mkdir(parents=True)

    shutil.copy2(ROOT / "deliverables" / "船擎智检_项目简介_Java版.pptx", DEST / "01_答辩PPT" / "船擎智检_答辩PPT.pptx")
    shutil.copy2(ROOT / "deliverables" / "船擎智检_管理小组心得与课程改进建议.doc", DEST / "04_心得报告" / "船擎智检_管理小组心得与课程改进建议.doc")
    make_source_zip(DEST / "02_源代码" / "船擎智检_源代码.zip")
    make_docs_zip(DEST / "03_项目文档材料_选交" / "船擎智检_项目文档材料.zip")
    for name in ("船擎智检_非SpringBoot技术教程.docx", "船擎智检_非SpringBoot技术教程.md"):
        shutil.copy2(ROOT / "deliverables" / name, DEST / "03_项目文档材料_选交" / name)
    copy_pure_code(DEST / "05_纯代码文件")
    (DEST / "00_提交清单与说明.md").write_text(submission_note(), encoding="utf-8")
    print(f"destination: {DEST}")
    for p in sorted(DEST.rglob("*")):
        if p.is_file():
            print(f"{p.stat().st_size:>10}  {p.relative_to(DEST)}")


if __name__ == "__main__":
    main()
