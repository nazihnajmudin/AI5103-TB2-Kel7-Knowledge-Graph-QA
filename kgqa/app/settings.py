import os
from pathlib import Path

# Paths
KGQA_DIR = Path(__file__).resolve().parent.parent
TTL_FILE = KGQA_DIR.parent / "ontology" / "AI5103-TB2-Kelompok7-Ontology-RML.ttl"
CACHE_DIR = KGQA_DIR / "cache"

# Ollama Models
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://172.21.208.1:11434")
DEFAULT_LLM = "qwen2.5-local:7b"
THINKING_MODELS = ["qwen3.5:4b"]
DEFAULT_EMBED = "qwen3-embedding:0.6b"

# LLM Parameters
TEMPERATURE = 0
SEED = 42
NUM_CTX = 12288
NUM_PREDICT = 512
NUM_PREDICT_THINK = 8192

# Embedding Prefixes
QUERY_PREFIX = {
    "qwen3-embedding:0.6b": "Instruct: Given a question about waste management, retrieve relevant knowledge graph items\nQuery: ",
    "nomic-embed-text:latest": "search_query: ",
}
DOCUMENT_PREFIX = {
    "qwen3-embedding:0.6b": "",
    "nomic-embed-text:latest": "search_document: ",
}

# Retrieval Defaults
DEFAULT_SCHEMA_MODE = "linked"
TOP_ENTITIES = 10
TOP_RELATIONS = 10
TOP_DOCUMENTS = 10

# Context Limits
MAX_CONTEXT_ROWS = 50
MAX_RESULT_ROWS = 1000
LIST_LIMIT = 20

# Namespaces
SCH = "http://itb.ac.id/ontology/kelompok7/sampah/scheme#"
IND = "http://itb.ac.id/ontology/kelompok7/sampah/individu/"
PREFIXES = {
    "sch": SCH,
    "ind": IND,
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "owl": "http://www.w3.org/2002/07/owl#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
}
PREFIX_TEXT = "\n".join(f"PREFIX {name}: <{uri}>" for name, uri in PREFIXES.items())
