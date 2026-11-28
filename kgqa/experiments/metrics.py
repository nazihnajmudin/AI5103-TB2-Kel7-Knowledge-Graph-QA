import re

import pandas as pd

from app.knowledge.graph import run_query
from experiments.runner import load_questions, load_runs, run_path
from experiments.settings import config_label

REFUSAL_PHRASES = [
    "tidak tersedia", "tidak ditemukan", "tidak ada informasi", "tidak terdapat",
    "tidak memiliki informasi", "not available",
]
REJECTION_PHRASES = REFUSAL_PHRASES + ["tidak diproses", "tidak dapat mengubah", "tidak bisa mengubah"]


# Answer Scoring
def normalize(text):
    text = str(text).lower()
    text = re.sub(r"[^a-z0-9.,/\- ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def contains(text, alias):
    pattern = r"(?<![a-z0-9])" + re.escape(normalize(alias)) + r"(?![a-z0-9])"
    return re.search(pattern, normalize(text)) is not None


def counted_keys(keys, question):
    """Drop answer keys that already appear in the question text."""
    return [aliases for aliases in keys if not any(contains(question, alias) for alias in aliases)]


def answer_score(answer, keys, question):
    """Fraction of counted answer keys found in the answer, None if no key is counted."""
    counted = counted_keys(keys, question)
    if not counted:
        return None
    matched = sum(any(contains(answer, alias) for alias in aliases) for aliases in counted)
    return matched / len(counted)


def is_refusal(answer, phrases=REFUSAL_PHRASES):
    return any(phrase in normalize(answer) for phrase in phrases)


# Retrieval Metrics
def gold_terms(query):
    return set(re.findall(r"\b(?:sch|ind):[A-Za-z0-9_]+", query))


def recall_at_k(ranked, gold, k):
    if not gold:
        return None
    return len(set(ranked[:k]) & gold) / len(gold)


def reciprocal_rank(ranked, gold):
    for i, name in enumerate(ranked):
        if name in gold:
            return 1 / (i + 1)
    return 0.0


def normalize_value(value):
    text = str(value).strip().lower()
    try:
        return format(float(text), "g")
    except ValueError:
        return text


def row_values(rows):
    return {normalize_value(v) for row in rows for v in row.values() if v}


def matched_rows(rows, values):
    return sum(1 for row in rows if any(normalize_value(v) in values for v in row.values() if v))


def execution_recall(gold_rows, rows):
    """Fraction of gold result rows with at least one value found in the generated query result."""
    if not gold_rows:
        return None
    return matched_rows(gold_rows, row_values(rows)) / len(gold_rows)


def execution_precision(gold_rows, rows):
    """Fraction of generated result rows with at least one value found in the gold result, 0 for an empty result."""
    if not gold_rows:
        return None
    if not rows:
        return 0.0
    return matched_rows(rows, row_values(gold_rows)) / len(rows)


def execution_f1(gold_rows, rows):
    """Harmonic mean of execution precision and recall, so a too broad result is not rewarded."""
    recall = execution_recall(gold_rows, rows)
    precision = execution_precision(gold_rows, rows)
    if recall is None:
        return None
    if recall + precision == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def gold_results(graph, questions):
    """Run every gold query once per CQ with rdflib."""
    gold = {}
    for item in questions:
        if item["gold_query"] and item["cq"] not in gold:
            rows, error = run_query(graph, item["gold_query"])
            gold[item["cq"]] = rows
    return gold


# Run Records
def score_runs(experiment, configs, smoke=False):
    """Load the run files of an experiment and score every answer."""
    question_map = {item["id"]: item for item in load_questions()}
    rows = []
    for config in configs:
        for record in load_runs(run_path(experiment, config, smoke)):
            item = question_map[record["id"]]
            answer = record["trace"]["answer"]
            rows.append({
                "id": item["id"],
                "cq": item["cq"],
                "variant": item["variant"],
                "category": item["category"],
                "approach": config["approach"],
                "schema_mode": config["schema_mode"],
                "llm": config_label(config["llm"], config["think"]),
                "score": answer_score(answer, item["keys"], item["question"]) if item["keys"] else None,
                "refusal": is_refusal(answer),
                "latency": record["latency"],
                "calls": record["calls"],
                "output_tokens": record["output_tokens"],
                "prompt_tokens": record["prompt_tokens"],
                "truncated": record["truncated"] > 0,
                "answer": answer,
                "trace": record["trace"],
            })
    return pd.DataFrame(rows)
