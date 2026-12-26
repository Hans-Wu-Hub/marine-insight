"""本地开源生成模型：Qwen2.5-0.5B-Instruct，完全离线、只依据检索知识作答。"""

from __future__ import annotations

from functools import lru_cache
import os
from pathlib import Path
import re
import threading
import time


MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct"
MODEL_CACHE_NAME = "Qwen--Qwen2.5-0.5B-Instruct"
MODEL_PARAMETERS_B = 0.49
MODEL_LICENSE = "Apache-2.0"


def local_model_path() -> Path | None:
    configured = os.getenv("MARINE_LOCAL_LLM_PATH", "").strip()
    if configured and (Path(configured) / "config.json").exists():
        return Path(configured)
    roots = [
        Path.home() / ".cache" / "modelscope" / "models" / MODEL_CACHE_NAME,
        Path.home() / ".cache" / "huggingface" / "hub" / f"models--{MODEL_CACHE_NAME}",
    ]
    for root in roots:
        snapshots = root / "snapshots"
        if snapshots.exists():
            candidates = sorted(
                (child for child in snapshots.iterdir() if (child / "config.json").exists()),
                key=lambda child: child.stat().st_mtime,
                reverse=True,
            )
            if candidates:
                return candidates[0]
        if (root / "config.json").exists():
            return root
    return None


def local_llm_info() -> dict:
    path = local_model_path()
    return {
        "provider": "local",
        "model": MODEL_ID,
        "parameters_b": MODEL_PARAMETERS_B,
        "license": MODEL_LICENSE,
        "available": path is not None,
        "loaded": _generator.loaded,
        "path": str(path) if path else "",
        "offline": True,
    }


class LocalGenerator:
    """进程内单例。模型只在首次使用或预热时加载，后续请求复用。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._infer_lock = threading.Lock()
        self._tokenizer = None
        self._model = None
        self._torch = None
        self.loaded = False
        self.load_error = ""
        self.load_seconds = 0.0

    @property
    def enabled(self) -> bool:
        flag = os.getenv("MARINE_LOCAL_LLM", "1").strip().lower()
        return flag not in {"0", "false", "off", "no"}

    def load(self) -> bool:
        if self.loaded:
            return True
        if not self.enabled:
            return False
        path = local_model_path()
        if not path:
            self.load_error = "local model files are not available"
            return False
        with self._lock:
            if self.loaded:
                return True
            started = time.perf_counter()
            try:
                os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
                os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
                import torch
                from transformers import AutoModelForCausalLM, AutoTokenizer

                threads = max(1, int(os.getenv("MARINE_LLM_THREADS", "16")))
                torch.set_num_threads(threads)
                dtype_name = os.getenv("MARINE_LLM_DTYPE", "float32").lower()
                dtype = torch.bfloat16 if dtype_name == "bfloat16" else torch.float32
                self._tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
                try:
                    self._model = AutoModelForCausalLM.from_pretrained(
                        path,
                        local_files_only=True,
                        dtype=dtype,
                    )
                except Exception:
                    self._model = AutoModelForCausalLM.from_pretrained(
                        path,
                        local_files_only=True,
                        dtype=torch.float32,
                    )
                self._model.eval()
                self._torch = torch
                self.loaded = True
                self.load_error = ""
                self.load_seconds = round(time.perf_counter() - started, 3)
                return True
            except Exception as exc:  # 模型或依赖缺失时由调用方回退到模板
                self.load_error = f"{type(exc).__name__}: {exc}"
                self.loaded = False
                return False

    def _raw_generate(self, messages: list[dict], max_new_tokens: int) -> tuple[str, int]:
        if not self.loaded and not self.load():
            return "", 0
        tokenizer = self._tokenizer
        inputs = tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_dict=True,
            return_tensors="pt",
        )
        input_length = inputs["input_ids"].shape[1]
        with self._torch.inference_mode():
            output = self._model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                repetition_penalty=1.05,
                pad_token_id=tokenizer.eos_token_id,
            )
        generated = output[0][input_length:]
        text = tokenizer.decode(generated, skip_special_tokens=True).strip()
        return text, int(generated.shape[0])

    def generate(self, question: str, entry: dict) -> dict | None:
        if not self.enabled or not entry:
            return None
        cached = _cached_generation(question.strip(), entry["id"])
        if cached:
            return dict(cached, cached=True)
        if not self.load():
            return None
        causes = "；".join(item["label"] for item in entry.get("causes", []))
        symptoms = "；".join(entry.get("symptoms", []))
        actions = "；".join(entry.get("actions", [])[:2])
        messages = [
            {
                "role": "system",
                "content": (
                    "你是船舶装备故障诊断专家。只能使用用户消息中提供的知识，"
                    "不得补充知识外的事实、参数或原因。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"知识条目：{entry['title']}。\n"
                    f"现象与说明：{entry.get('summary', '')}\n"
                    f"典型表现：{symptoms}\n"
                    f"可能原因：{causes}\n"
                    f"处置要点：{actions}\n"
                    f"用户问题：{question}\n"
                    "请直接回答最可能的一项原因，不超过24个汉字；不要罗列其他原因，"
                    "不要包含处置步骤、编号、标题、解释或免责声明。"
                ),
            },
        ]
        started = time.perf_counter()
        try:
            with self._infer_lock:
                text, tokens = self._raw_generate(messages, max_new_tokens=28)
        except Exception as exc:
            self.load_error = f"generate: {type(exc).__name__}: {exc}"
            return None
        text = re.sub(r"^\s*(?:答|结论|诊断结论)[：:]\s*", "", text)
        text = re.sub(r"\s+", "", text).strip("“”\"'。 ")
        if len(text) < 4:
            return None
        if len(text) > 100:
            text = text[:100].rstrip("，；、") + "。"
        elif not text.endswith(("。", "！", "？")):
            text += "。"
        result = {
            "text": text,
            "model": MODEL_ID,
            "provider": "local",
            "tokens": tokens,
            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            "cached": False,
        }
        return _store_generation(question.strip(), entry["id"], result)

    def warmup(self) -> dict:
        """启动时加载权重并做一次短推理，避免首个业务请求承担冷启动成本。"""
        started = time.perf_counter()
        if not self.load():
            return {"loaded": False, "error": self.load_error, "seconds": 0.0}
        try:
            # 使用与业务请求相同的长上下文模板和最大 token 数预热，避免首个真实问题承担额外开销。
            from .knowledge_data import KNOWLEDGE
            warmed = self.generate("主机润滑油压力偏低通常有哪些原因？", KNOWLEDGE[0])
            if not warmed:
                return {"loaded": False, "error": self.load_error or "warmup returned empty", "seconds": round(time.perf_counter() - started, 3)}
            return {
                "loaded": True,
                "seconds": round(time.perf_counter() - started, 3),
                "sample": warmed["text"],
                "generation_ms": warmed["latency_ms"],
            }
        except Exception as exc:
            self.load_error = f"warmup: {type(exc).__name__}: {exc}"
            return {"loaded": False, "error": self.load_error, "seconds": round(time.perf_counter() - started, 3)}


_generation_cache: dict[tuple[str, str], dict] = {}


def _cached_generation(question: str, entry_id: str) -> dict | None:
    value = _generation_cache.get((question, entry_id))
    return dict(value) if value else None


def _store_generation(question: str, entry_id: str, result: dict) -> dict:
    if len(_generation_cache) >= 256:
        _generation_cache.pop(next(iter(_generation_cache)))
    stored = dict(result)
    stored.pop("cached", None)
    _generation_cache[(question, entry_id)] = stored
    return dict(result)


_generator = LocalGenerator()


def generate_local_diagnosis(question: str, entry: dict) -> dict | None:
    return _generator.generate(question, entry)


def preload_local_llm() -> dict:
    return _generator.warmup()
