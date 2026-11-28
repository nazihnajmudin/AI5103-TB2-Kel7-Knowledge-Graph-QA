import chromadb

from app.settings import CACHE_DIR, TOP_DOCUMENTS
from app.knowledge.verbalizer import build_documents
from app.retrieval.embedder import safe_name


class VectorIndex:
    """Chroma collection of verbalized KG documents for one embedding model."""

    def __init__(self, graph, embedder):
        self.embedder = embedder
        self.documents = build_documents(graph)

        # Collection
        self.client = chromadb.PersistentClient(path=str(CACHE_DIR / "chroma"))
        self.name = "kg_" + safe_name(embedder.name)
        self.collection = self.client.get_or_create_collection(name=self.name, metadata={"hnsw:space": "cosine"})

        # Indexing
        stored = self.collection.get(include=["documents"])
        stored_texts = dict(zip(stored["ids"], stored["documents"]))
        if stored_texts != {d["id"]: d["text"] for d in self.documents}:
            self.rebuild()

    def rebuild(self):
        self.client.delete_collection(self.name)
        self.collection = self.client.create_collection(name=self.name, metadata={"hnsw:space": "cosine"})
        texts = [d["text"] for d in self.documents]
        self.collection.add(
            ids=[d["id"] for d in self.documents],
            documents=texts,
            metadatas=[{"type": d["type"]} for d in self.documents],
            embeddings=self.embedder.embed_documents(texts).tolist(),
        )

    def retrieve(self, question, k=TOP_DOCUMENTS):
        """Return the text of the k documents most similar to the question."""
        vector = self.embedder.embed_query(question)
        result = self.collection.query(query_embeddings=[vector.tolist()], n_results=k)
        return result["documents"][0]
