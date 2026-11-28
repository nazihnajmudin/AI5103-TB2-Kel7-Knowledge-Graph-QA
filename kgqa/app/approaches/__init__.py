from app.settings import DEFAULT_EMBED, DEFAULT_SCHEMA_MODE, TOP_ENTITIES, TOP_RELATIONS, TOP_DOCUMENTS
from app.knowledge.graph import load_graph
from app.llm.client import get_llm
from app.retrieval.embedder import Embedder
from app.retrieval.linker import Linker
from app.retrieval.vector_store import VectorIndex
from app.approaches.no_context import NoContextQA
from app.approaches.sparql_generation import SparqlGenerationQA
from app.approaches.vector_rag import VectorRagQA

APPROACHES = {
    "none": "Tanpa konteks",
    "sparql": "SPARQL Generation",
    "vector": "Vector Index",
}


def build_approach(approach, llm_name, think=False, embed_name=DEFAULT_EMBED, schema_mode=DEFAULT_SCHEMA_MODE,
                   top_entities=TOP_ENTITIES, top_relations=TOP_RELATIONS, top_documents=TOP_DOCUMENTS,
                   graph=None, counter=None):
    """Build one QA approach with its LLM, KG, and retrieval components."""
    llm = get_llm(llm_name, think, counter)
    if approach == "none":
        return NoContextQA(llm)

    graph = graph or load_graph()

    # SPARQL Generation
    if approach == "sparql":
        linker = Linker(graph, Embedder(embed_name)) if schema_mode == "linked" else None
        return SparqlGenerationQA(graph, llm, schema_mode, linker, top_entities, top_relations)

    # Vector Index
    if approach == "vector":
        return VectorRagQA(llm, VectorIndex(graph, Embedder(embed_name)), top_documents)

    raise ValueError(f"approach tidak dikenal: {approach}")
