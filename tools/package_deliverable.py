"""生成可提交压缩包，排除缓存与本地索引。"""

from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "deliverables"
OUTPUT = OUT_DIR / "船擎智检_提交包_full.zip"

INCLUDE = [
    "backend",
    "java-backend",
    "data",
    "deliverables",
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
]

EXCLUDE_PARTS = {
    "__pycache__",
    ".venv",
    "qdrant_local",
    ".git",
    "target",
}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("船擎智检_提交包*.zip"):
        if old != OUTPUT:
            old.unlink()
    with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in INCLUDE:
            path = ROOT / name
            if path.is_file():
                archive.write(path, name)
            elif path.is_dir():
                for file in path.rglob("*"):
                    if not file.is_file():
                        continue
                    relative = file.relative_to(ROOT).as_posix()
                    if any(part in relative for part in EXCLUDE_PARTS):
                        continue
                    if file.suffix == ".npz":
                        continue
                    if file.suffix == ".zip" and relative.startswith("deliverables/"):
                        continue
                    if relative.startswith("deliverables/legacy-python/"):
                        continue
                    archive.write(file, relative)
    size_mb = OUTPUT.stat().st_size / 1048576
    print(f"packaged: {OUTPUT}")
    print(f"size_mb: {size_mb:.2f}")


if __name__ == "__main__":
    main()
