"""记录离线模型来源、许可、大小与 SHA-256，便于技术报告和迁移校验。"""

from __future__ import annotations

from datetime import datetime
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "data" / "model_manifest.json"
CACHE = Path.home() / ".cache" / "modelscope" / "models"

SPECS = [
    {
        "id": "BAAI/bge-small-zh-v1.5",
        "cache_dir": "BAAI--bge-small-zh-v1.5",
        "role": "Java ONNX Runtime中文语义向量嵌入",
        "parameters": "约 24M",
        "license": "MIT",
        "source": "https://modelscope.cn/models/BAAI/bge-small-zh-v1.5",
    },
    {
        "id": "Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        "cache_dir": "Qwen--Qwen2.5-0.5B-Instruct-GGUF",
        "role": "Java llama.cpp离线诊断结论生成",
        "parameters": "0.49B",
        "license": "Apache-2.0",
        "quantization": "Q4_K_M",
        "source": "https://modelscope.cn/models/Qwen/Qwen2.5-0.5B-Instruct-GGUF",
    },
]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    models = []
    for spec in SPECS:
        model_root = CACHE / spec["cache_dir"]
        snapshots = model_root / "snapshots"
        snapshot = next((path for path in snapshots.iterdir() if path.is_dir()), None)
        if not snapshot:
            raise SystemExit(f"模型缓存不存在: {model_root}")
        files = []
        for path in sorted(snapshot.rglob("*")):
            if not path.is_file() or path.name.startswith("."):
                continue
            files.append({
                "relative_path": path.relative_to(snapshot).as_posix(),
                "size_bytes": path.stat().st_size,
                "sha256": _sha256(path),
            })
        model = dict(spec)
        model.update({
            "cache_snapshot": str(snapshot),
            "file_count": len(files),
            "total_bytes": sum(item["size_bytes"] for item in files),
            "files": files,
        })
        models.append(model)
    manifest = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "note": "权重不进入 Git 和源码压缩包，首次联网下载后复制 ModelScope 缓存即可离线部署。",
        "models": models,
        "total_bytes": sum(model["total_bytes"] for model in models),
    }
    OUTPUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"saved: {OUTPUT}")
    for model in models:
        print(model["id"], model["file_count"], model["total_bytes"])


if __name__ == "__main__":
    main()
