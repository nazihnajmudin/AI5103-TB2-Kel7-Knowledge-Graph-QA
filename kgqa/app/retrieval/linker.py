import numpy as np

from app.settings import CACHE_DIR
from app.knowledge.schema import entity_candidates, relation_candidates
from app.retrieval.embedder import safe_name


def cosine_similarity(vector, matrix):
    return matrix @ vector / (np.linalg.norm(matrix, axis=1) * np.linalg.norm(vector))


class Linker:
    """Entity and relation linking by cosine similarity between the question and candidate descriptions."""

    def __init__(self, graph, embedder):
        self.embedder = embedder
        self.entities = entity_candidates(graph)
        self.relations = relation_candidates(graph)
        self.entity_vectors = self.load_vectors("entities", self.entities)
        self.relation_vectors = self.load_vectors("relations", self.relations)

    def load_vectors(self, kind, candidates):
        # Cached Vectors
        CACHE_DIR.mkdir(exist_ok=True)
        path = CACHE_DIR / f"linking_{kind}_{safe_name(self.embedder.name)}.npy"
        if path.exists():
            vectors = np.load(path)
            if len(vectors) == len(candidates):
                return vectors

        # New Vectors
        vectors = self.embedder.embed_documents([c["about"] for c in candidates])
        np.save(path, vectors)
        return vectors

    def rank(self, question, kind):
        """Return all candidates of one kind sorted from the most similar to the question."""
        candidates = self.entities if kind == "entities" else self.relations
        vectors = self.entity_vectors if kind == "entities" else self.relation_vectors
        scores = cosine_similarity(self.embedder.embed_query(question), vectors)
        order = np.argsort(scores)[::-1]
        return [candidates[i] for i in order]

    def link(self, question, top_entities, top_relations):
        entities = self.rank(question, "entities")[:top_entities]
        relations = self.rank(question, "relations")[:top_relations]
        return entities, relations
