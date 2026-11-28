import json

import numpy as np
from langchain_ollama import OllamaEmbeddings

from app.settings import OLLAMA_URL, QUERY_PREFIX, DOCUMENT_PREFIX, CACHE_DIR


def safe_name(name):
    return name.replace(":", "_").replace("/", "_").replace(".", "-")


class Embedder:
    """Ollama embedding model with model-specific prefixes and a cache for query vectors."""

    def __init__(self, name):
        self.name = name
        self.model = OllamaEmbeddings(base_url=OLLAMA_URL, model=name)
        self.query_prefix = QUERY_PREFIX.get(name, "")
        self.document_prefix = DOCUMENT_PREFIX.get(name, "")

        # Query Cache
        CACHE_DIR.mkdir(exist_ok=True)
        self.cache_file = CACHE_DIR / f"query_cache_{safe_name(name)}.json"
        self.cache = {}
        if self.cache_file.exists():
            self.cache = json.loads(self.cache_file.read_text(encoding="utf-8"))

    def embed_documents(self, texts, batch_size=64):
        vectors = []
        for start in range(0, len(texts), batch_size):
            batch = [self.document_prefix + text for text in texts[start:start + batch_size]]
            vectors.extend(self.model.embed_documents(batch))
        return np.array(vectors)

    def embed_query(self, text):
        if text not in self.cache:
            self.cache[text] = self.model.embed_query(self.query_prefix + text)
            self.cache_file.write_text(json.dumps(self.cache), encoding="utf-8")
        return np.array(self.cache[text])
