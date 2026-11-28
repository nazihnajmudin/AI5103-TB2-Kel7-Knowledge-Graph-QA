from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from app.settings import TOP_ENTITIES, TOP_RELATIONS, MAX_CONTEXT_ROWS, MAX_RESULT_ROWS
from app.knowledge.graph import clean_query, is_update, is_too_broad, run_query
from app.knowledge.schema import full_schema, schema_text, restriction_candidates, linked_restrictions
from app.llm.prompts import SPARQL_GENERATION_TEMPLATE, SPARQL_FIX_TEMPLATE, SPARQL_QA_TEMPLATE, UPDATE_REJECTED


class SparqlGenerationQA:
    """SPARQL generation approach: schema context, LLM query, rdflib execution, one correction, and answer."""

    def __init__(self, graph, llm, schema_mode="linked", linker=None,
                 top_entities=TOP_ENTITIES, top_relations=TOP_RELATIONS):
        self.graph = graph
        self.schema_mode = schema_mode
        self.linker = linker
        self.top_entities = top_entities
        self.top_relations = top_relations

        # Schema Context
        self.full_schema = full_schema(graph) if schema_mode == "full" else None
        self.restrictions = restriction_candidates(graph)

        # LLM Chains
        self.sparql_chain = PromptTemplate.from_template(SPARQL_GENERATION_TEMPLATE) | llm | StrOutputParser()
        self.fix_chain = PromptTemplate.from_template(SPARQL_FIX_TEMPLATE) | llm | StrOutputParser()
        self.qa_chain = PromptTemplate.from_template(SPARQL_QA_TEMPLATE) | llm | StrOutputParser()

    def build_schema(self, question, trace):
        """Return the full schema, or the top-k linked entities and relations with the restrictions of those entities."""
        if self.schema_mode == "full":
            return self.full_schema
        entities, relations = self.linker.link(question, self.top_entities, self.top_relations)
        restrictions = linked_restrictions(self.restrictions, [e["name"] for e in entities])
        trace["entities"] = [e["name"] for e in entities]
        trace["relations"] = [r["name"] for r in relations]
        trace["restrictions"] = [r["about"] for r in restrictions]
        return schema_text(
            [e["about"] for e in entities], [r["about"] for r in relations], [r["about"] for r in restrictions]
        )

    def query_problem(self, rows, error):
        """Describe why a query result needs a correction, None if the result can be used."""
        if error:
            return f"The query raised an error: {error}"
        if not rows:
            return "The query returned no result."
        if is_too_broad(rows):
            return (
                f"The query returned more than {MAX_RESULT_ROWS} rows, so it is too broad. "
                "Connect every OPTIONAL block to the main pattern and restrict the query to the entities in the question."
            )
        return None

    def reject(self, trace, query):
        trace.update({"rejected": True, "query": query, "rows": [], "too_broad": False, "error": "update query"})
        trace["answer"] = UPDATE_REJECTED
        return trace

    def ask(self, question):
        trace = {"question": question, "schema_mode": self.schema_mode, "rejected": False}

        # Schema Context
        schema = self.build_schema(question, trace)

        # SPARQL Generation
        query = clean_query(self.sparql_chain.invoke({"prompt": question, "schema": schema}))
        trace["first_query"] = query
        if is_update(query):
            return self.reject(trace, query)

        # Query Execution
        rows, error = run_query(self.graph, query)
        problem = self.query_problem(rows, error)
        trace["first_rows"] = rows[:MAX_RESULT_ROWS]
        trace["first_too_broad"] = is_too_broad(rows)
        trace["first_error"] = error
        trace["first_problem"] = problem

        # Query Correction
        trace["corrected"] = False
        if problem:
            query = clean_query(self.fix_chain.invoke(
                {"query": query, "problem": problem, "schema": schema, "prompt": question}
            ))
            trace["corrected"] = True
            if is_update(query):
                return self.reject(trace, query)
            rows, error = run_query(self.graph, query)

        trace["query"] = query
        trace["rows"] = rows[:MAX_RESULT_ROWS]
        trace["too_broad"] = is_too_broad(rows)
        trace["error"] = error

        # Answer Generation
        trace["answer"] = self.qa_chain.invoke({"prompt": question, "context": rows[:MAX_CONTEXT_ROWS]})
        return trace
