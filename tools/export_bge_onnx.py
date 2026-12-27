"""把本机缓存的bge-small-zh-v1.5导出为Java ONNX Runtime可加载的模型。"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import time

os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")


def default_model_dir() -> Path:
    configured = os.getenv("MARINE_EMBEDDING_MODEL_PATH", "").strip()
    if configured:
        return Path(configured)
    return Path.home() / ".cache/modelscope/models/BAAI--bge-small-zh-v1.5/snapshots/master"


def export(model_dir: Path, output: Path | None = None) -> Path:
    import torch
    from transformers import AutoModel, AutoTokenizer

    output = output or model_dir / "onnx/model.onnx"
    output.parent.mkdir(parents=True, exist_ok=True)
    model = AutoModel.from_pretrained(model_dir, local_files_only=True).eval()
    tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
    sample = tokenizer(["主机滑油压力偏低"], padding=True, truncation=True, max_length=128, return_tensors="pt")
    args = (sample["input_ids"], sample["attention_mask"], sample["token_type_ids"])

    class Encoder(torch.nn.Module):
        def __init__(self, inner):
            super().__init__()
            self.inner = inner

        def forward(self, input_ids, attention_mask, token_type_ids):
            return self.inner(input_ids=input_ids, attention_mask=attention_mask, token_type_ids=token_type_ids).last_hidden_state

    started = time.perf_counter()
    torch.onnx.export(
        Encoder(model).eval(),
        args,
        str(output),
        input_names=["input_ids", "attention_mask", "token_type_ids"],
        output_names=["last_hidden_state"],
        dynamic_axes={
            "input_ids": {0: "batch", 1: "sequence"},
            "attention_mask": {0: "batch", 1: "sequence"},
            "token_type_ids": {0: "batch", 1: "sequence"},
            "last_hidden_state": {0: "batch", 1: "sequence"},
        },
        opset_version=17,
        do_constant_folding=True,
        dynamo=False,
    )
    print(f"exported: {output} bytes={output.stat().st_size} seconds={time.perf_counter()-started:.2f}")
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", default=str(default_model_dir()))
    parser.add_argument("--output", default="")
    args = parser.parse_args()
    export(Path(args.model_dir), Path(args.output) if args.output else None)


if __name__ == "__main__":
    main()
