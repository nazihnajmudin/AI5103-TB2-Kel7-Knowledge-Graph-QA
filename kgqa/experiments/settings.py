import os
from pathlib import Path

# Paths
EXPERIMENTS_DIR = Path(__file__).resolve().parent
QUESTIONS_FILE = EXPERIMENTS_DIR / "questions.json"
OUTPUT_DIR = EXPERIMENTS_DIR / "output"

# Smoke Test
SMOKE = os.environ.get("SMOKE") == "1"
SMOKE_IDS = ["CQ-1-P0", "CQ-17-P0", "CQ-18-P0", "OOS-1", "UPD-1"]

# Embedding Comparison
EMBED_MODELS = ["qwen3-embedding:0.6b", "nomic-embed-text:latest"]
K_VALUES = [3, 5, 10]
RECALL_RATIO = 0.95

# LLM Configurations
LLM_CONFIGS = [
    {"llm": "qwen2.5-local:3b", "think": False},
    {"llm": "qwen2.5-local:7b", "think": False},
    {"llm": "qwen3.5:4b", "think": False},
    {"llm": "qwen3.5:4b", "think": True},
]
E2_APPROACHES = ["none", "sparql", "vector"]
THINK_APPROACHES = ["vector"]  # sparql thinking terpotong pada smoke test
CONTRASTS = {
    "C1 ukuran": ("qwen2.5-local:3b", "qwen2.5-local:7b"),
    "C2 thinking": ("qwen3.5:4b", "qwen3.5:4b think"),
    "C3 generasi": ("qwen2.5-local:3b", "qwen3.5:4b"),
}


def output_dirs(smoke):
    """Return (runs_dir, result_dir), smoke output is kept apart from the full run."""
    base = OUTPUT_DIR / "smoke" if smoke else OUTPUT_DIR
    return base / "runs", base / "result"


def config_label(llm, think):
    return llm + (" think" if think else "")


def e2_configs():
    """List E2 runs: every approach for every LLM, thinking mode only for THINK_APPROACHES."""
    configs = []
    for llm_config in LLM_CONFIGS:
        for approach in E2_APPROACHES:
            if llm_config["think"] and approach not in THINK_APPROACHES:
                continue
            configs.append({"approach": approach, "schema_mode": "linked", **llm_config})
    return configs


def e3_configs():
    """List E3 runs: SPARQL generation with the full schema for every LLM without thinking."""
    return [
        {"approach": "sparql", "schema_mode": "full", **llm_config}
        for llm_config in LLM_CONFIGS
        if not llm_config["think"]
    ]
