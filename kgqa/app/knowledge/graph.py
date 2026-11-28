import re
from itertools import islice

import pandas as pd
from rdflib import Graph
from rdflib.namespace import RDFS

from app.settings import TTL_FILE, PREFIXES, PREFIX_TEXT, MAX_RESULT_ROWS

UPDATE_KEYWORDS = r"\b(INSERT|DELETE|DROP|CLEAR|LOAD|CREATE)\b"


# Graph Loading
def bind_prefixes(graph):
    for name, uri in PREFIXES.items():
        graph.bind(name, uri, override=True)


def load_graph(path=TTL_FILE):
    """Load the knowledge graph from Turtle and bind the standard prefixes."""
    graph = Graph()
    graph.parse(str(path), format="turtle")
    bind_prefixes(graph)
    return graph


# Term Formatting
def short(term):
    if term is None:
        return ""
    text = str(term)
    for uri in PREFIXES.values():
        text = text.replace(uri, "")
    return text


def prefixed(term):
    text = str(term)
    for name, uri in PREFIXES.items():
        if text.startswith(uri):
            return f"{name}:{text[len(uri):]}"
    return text


def label_of(graph, node):
    label = graph.value(node, RDFS.label)
    return str(label) if label else short(node)


# Query Preparation
def clean_query(text):
    """Take the SPARQL query out of an LLM answer, with or without a code block."""
    match = re.search(r"```(?:sparql)?(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if match:
        text = match.group(1)
    return text.strip()


def add_prefixes(query):
    missing = []
    for name, uri in PREFIXES.items():
        if not re.search(rf"PREFIX\s+{name}\s*:", query, re.IGNORECASE):
            missing.append(f"PREFIX {name}: <{uri}>")
    return "\n".join(missing + [query])


def is_update(query):
    return re.search(UPDATE_KEYWORDS, query, re.IGNORECASE) is not None


# Query Execution
def run_query(graph, query, limit=MAX_RESULT_ROWS):
    """Run a read-only SPARQL query and return (rows, error), reading at most limit + 1 rows so a too broad result is detected."""
    if is_update(query):
        return [], "update query is not allowed"
    try:
        result = graph.query(add_prefixes(query))
        rows = [{str(var): short(row[var]) for var in result.vars} for row in islice(result, limit + 1)]
        return rows, None
    except Exception as e:
        return [], str(e)


def is_too_broad(rows, limit=MAX_RESULT_ROWS):
    return len(rows) > limit


def sparql_to_df(graph, query):
    result = graph.query(PREFIX_TEXT + "\n" + query)
    rows = [[short(value) for value in row] for row in result]
    return pd.DataFrame(rows, columns=[str(var) for var in result.vars])
