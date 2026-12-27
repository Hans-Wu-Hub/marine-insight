"""下载一次离线模型；部署到断网电脑时在联网环境执行本脚本。"""

from __future__ import annotations

import argparse


EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"
GENERATION_MODEL = "Qwen/Qwen2.5-0.5B-Instruct-GGUF"


def main() -> None:
    parser = argparse.ArgumentParser(description="下载船擎智检离线模型")
    parser.add_argument("--only", choices=["all", "embedding", "generation"], default="all")
    parser.add_argument("--skip-onnx", action="store_true", help="只下载，不导出Java向量模型")
    args = parser.parse_args()
    from modelscope import snapshot_download

    downloaded = []
    if args.only in {"all", "embedding"}:
        print(f"downloading {EMBEDDING_MODEL} ...", flush=True)
        downloaded.append(("embedding", snapshot_download(EMBEDDING_MODEL)))
    if args.only in {"all", "generation"}:
        print(f"downloading {GENERATION_MODEL} q4_k_m ...", flush=True)
        path = snapshot_download(
            GENERATION_MODEL,
            allow_patterns=["*q4_k_m.gguf", "LICENSE", "README.md", "configuration.json"],
        )
        downloaded.append(("generation", path))
    for kind, path in downloaded:
        print(f"ready: {kind}\n  {path}", flush=True)
    if not args.skip_onnx and args.only in {"all", "embedding"}:
        try:
            from .export_bge_onnx import export
        except ImportError:
            from export_bge_onnx import export
        from pathlib import Path
        embedding_dir = Path(next(path for kind, path in downloaded if kind == "embedding"))
        export(embedding_dir)
    print("Java后端离线模型已缓存：bge ONNX + Qwen2.5-0.5B-Instruct GGUF Q4_K_M。", flush=True)


if __name__ == "__main__":
    main()
