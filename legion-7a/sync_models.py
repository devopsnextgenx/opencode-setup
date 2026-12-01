#!/usr/bin/env python3
import json
import re
from pathlib import Path

MODELS_ROOT = Path("/home/shared/common/llama.cpp/models")
INI_PATH = Path("/home/shared/common/llama.cpp/models.ini")

# Tokens that get stripped to produce extra alias IDs (e.g. "-ud", "-it")
ALIAS_DROP_TOKENS = ("-ud", "-it")

# Matches a trailing quant suffix, e.g. q4_0, q4_k_m, iq4_xs, ud-q3_k_m, bf16
QUANT_RE = re.compile(
    r"^(?P<base>.+?)[-_](?P<quant>(?:ud[-_])?i?q\d(?:_[a-z0-9]+)*|bf16|f16|f32)$"
)

gguf_files = sorted(
    p for p in MODELS_ROOT.rglob("*.gguf")
    if "mmproj" not in p.name.lower()
)


def sanitize(s: str) -> str:
    return re.sub(r"[^a-z0-9.]+", "-", s).strip("-")


def make_id(path: Path) -> str:
    """Hyphens in the model name, underscores preserved inside the quant suffix.

    UNSEEN_Gemma_4_26B_NSFW_Q4_K_M -> unseen-gemma-4-26b-nsfw-q4_k_m
    Qwen3.6-35B-A3B-UD-Q3_K_M      -> qwen3.6-35b-a3b-ud-q3_k_m
    """
    stem = path.stem.lower()
    m = QUANT_RE.match(stem)
    if m:
        base = sanitize(m.group("base"))
        quant = m.group("quant").replace("ud_", "ud-")
        return f"{base}-{quant}"
    return sanitize(stem)


def make_aliases(model_id: str) -> list[str]:
    aliases = []
    for token in ALIAS_DROP_TOKENS:
        if token + "-" in model_id:
            alias = model_id.replace(token + "-", "-", 1)
            if alias != model_id and alias not in aliases:
                aliases.append(alias)
    return aliases

lines = [
    "[*]",
    "ctx-size = 32768",
    "sleep-idle-seconds = 1800",
    "cache-ram = 8192",
    "n-gpu-layers = auto",
    "flash-attn = auto",
    "cache-type-k = q8_0",
    "cache-type-v = q8_0",
    "jinja = true",
    "log-colors = off",
    "",
]

opencode_models = {}
seen_ids = set()


def unique(model_id: str, gguf: Path) -> str:
    if model_id in seen_ids:
        model_id = f"{model_id}-{gguf.parent.name[:7]}"
    seen_ids.add(model_id)
    return model_id


for gguf in gguf_files:
    primary = unique(make_id(gguf), gguf)
    ids = [primary]
    for alias in make_aliases(primary):
        if alias not in seen_ids:
            seen_ids.add(alias)
            ids.append(alias)

    is_gemma = "gemma-4" in primary
    temp = "1.0" if is_gemma else "0.7"
    top_p = "0.95" if is_gemma else "0.9"
    top_k = "64" if is_gemma else "40"

    for model_id in ids:
        lines.extend([
            f"[{model_id}]",
            f"model = {gguf}",
            f"temp = {temp}",
            f"top-p = {top_p}",
            f"top-k = {top_k}",
            "repeat-penalty = 1.0",
            "",
        ])
        opencode_models[model_id] = {
            "name": gguf.stem if model_id == primary else f"{gguf.stem} (alias)",
            "limit": {
                "context": 262144,
                "output": 8192,
            },
        }

INI_PATH.write_text("\n".join(lines), encoding="utf-8")
print(json.dumps({"models": opencode_models}, indent=2))
