"""生成五人分工团队代码包：一套共享源码 + 五位成员职责与归属材料。"""

from __future__ import annotations

from datetime import datetime
import hashlib
from pathlib import Path
import subprocess
import zipfile


ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "deliverables"
OUTPUT = OUT_DIR / "船擎智检_五人分工代码包.zip"
ARCHIVE_ROOT = "船擎智检_五人分工代码包"

INCLUDE = [
    "团队分工",
    "backend",
    "java-backend",
    "data",
    "docs",
    "tools",
    ".github",
    "index.html",
    "app.js",
    "styles.css",
    "README.md",
    "PROJECT_STATUS.md",
    "REFERENCES.md",
    "Dockerfile",
    "docker-compose.yml",
    "start.ps1",
    "run_checks.ps1",
    ".dockerignore",
    ".gitignore",
    "deliverables/测试报告.md",
    "deliverables/专家评测记录表.csv",
]

EXCLUDE_PARTS = {
    "__pycache__",
    ".venv",
    ".pytest_cache",
    ".mypy_cache",
    "qdrant_local",
    ".git",
    "target",
}

# 运行配置可能包含用户填写过的API Key，不随团队源码分发。
EXCLUDE_RELATIVE = {"data/settings.json"}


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
    files: list[tuple[Path, str]] = []
    for name in INCLUDE:
        path = ROOT / name
        if path.is_file():
            files.append((path, name))
        elif path.is_dir():
            for file in sorted(path.rglob("*")):
                if not file.is_file():
                    continue
                relative = file.relative_to(ROOT).as_posix()
                if any(part in relative.split("/") for part in EXCLUDE_PARTS):
                    continue
                if relative in EXCLUDE_RELATIVE or file.suffix in {".pyc", ".pyo", ".npz", ".log"}:
                    continue
                files.append((file, relative))
    files.sort(key=lambda pair: pair[1])

    now = datetime.now().astimezone().isoformat(timespec="seconds")
    index_lines = [
        "船擎智检五人分工代码包文件索引",
        f"生成时间：{now}",
        f"代码版本：{_version()}",
        f"文件数量：{len(files)}",
        "",
        "说明：模型权重、API密钥、EXE、PPT、视频和大型提交压缩包不在本团队源码包内。",
        "",
        "相对路径 | 字节数",
        "--- | ---:",
        *[f"{relative} | {path.stat().st_size}" for path, relative in files],
        "",
    ]
    with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path, relative in files:
            archive.write(path, f"{ARCHIVE_ROOT}/{relative}")
        archive.writestr(f"{ARCHIVE_ROOT}/团队分工/包内文件索引.txt", "\n".join(index_lines).encode("utf-8"))
        archive.writestr(
            f"{ARCHIVE_ROOT}/团队分工/代码包版本.txt",
            f"生成时间：{now}\nGit版本：{_version()}\n".encode("utf-8"),
        )
    print(f"packaged: {OUTPUT}")
    print(f"files: {len(files) + 2}")
    print(f"size_mb: {OUTPUT.stat().st_size / 1048576:.2f}")
    print(f"sha256: {_sha256(OUTPUT)}")


if __name__ == "__main__":
    main()
