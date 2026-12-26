"""下载一次离线模型；部署到断网电脑时在联网环境执行本脚本。"""

from __future__ import annotations

import argparse


EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"
GENERATION_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"


def main() -> None:
    parser = argparse.ArgumentParser(description="下载船擎智检离线模型")
    parser.add_argument("--only", choices=["all", "embedding", "generation"], default="all")
    args = parser.parse_args()
    from modelscope import snapshot_download

    models = []
    if args.only in {"all", "embedding"}:
        models.append(EMBEDDING_MODEL)
    if args.only in {"all", "generation"}:
        models.append(GENERATION_MODEL)
    for model in models:
        print(f"downloading {model} ...", flush=True)
        path = snapshot_download(model)
        print(f"ready: {model}\n  {path}", flush=True)
    print("模型已缓存到本机，后续可在断网环境运行。", flush=True)


if __name__ == "__main__":
    main()
