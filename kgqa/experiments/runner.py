import json
import time

from app.approaches import build_approach
from app.knowledge.graph import load_graph
from app.llm.client import UsageCounter
from app.retrieval.embedder import safe_name
from experiments.settings import QUESTIONS_FILE, SMOKE_IDS, output_dirs


# Questions and Run Files
def load_questions(smoke=False):
    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    if smoke:
        questions = [q for q in questions if q["id"] in SMOKE_IDS]
    return questions


def run_path(experiment, config, smoke=False):
    runs_dir, _ = output_dirs(smoke)
    mode = "think" if config["think"] else "nothink"
    name = f"{config['approach']}__{config['schema_mode']}__{safe_name(config['llm'])}__{mode}.jsonl"
    return runs_dir / experiment / name


def load_runs(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


# Experiment Execution
def run_config(experiment, config, embed, top_k, smoke=False):
    """Answer every question of the test set with one configuration, skipping questions already in the run file."""
    questions = load_questions(smoke)
    path = run_path(experiment, config, smoke)
    path.parent.mkdir(parents=True, exist_ok=True)

    # Remaining Questions
    done = {record["id"] for record in load_runs(path)}
    todo = [q for q in questions if q["id"] not in done]
    if not todo:
        return path

    # Approach Setup
    counter = UsageCounter()
    qa = build_approach(
        config["approach"], config["llm"], config["think"], embed, config["schema_mode"],
        top_k["entities"], top_k["relations"], top_k["documents"], load_graph(), counter,
    )

    # Question Loop
    config_start = time.time()
    for i, item in enumerate(todo, start=1):
        counter.reset()
        start = time.time()
        try:
            trace = qa.ask(item["question"])
        except Exception as e:
            trace = {"question": item["question"], "answer": "-", "exception": str(e)}

        record = {
            "id": item["id"],
            **config,
            "embed": embed,
            "top_k": top_k,
            "latency": round(time.time() - start, 2),
            "calls": counter.calls,
            "output_tokens": counter.output_tokens,
            "prompt_tokens": counter.prompt_tokens,
            "truncated": counter.truncated,
            "llm_outputs": counter.outputs,
            "trace": trace,
        }
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

        # Progress
        if i % 10 == 0 or i == len(todo):
            minutes = (time.time() - config_start) / 60
            print(f"[{path.stem}] {i}/{len(todo)} pertanyaan, {minutes:.1f} menit", flush=True)
    return path


def run_all(experiment, configs, embed, top_k, smoke=False):
    """Run every configuration and return the number of finished questions per run file."""
    finished = {}
    for config in configs:
        path = run_config(experiment, config, embed, top_k, smoke)
        finished[path.stem] = len(load_runs(path))
    return finished
