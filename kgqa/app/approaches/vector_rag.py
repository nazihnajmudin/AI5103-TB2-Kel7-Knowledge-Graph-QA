from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.settings import TOP_DOCUMENTS
from app.llm.prompts import SYSTEM_TEXT, CONTEXT_TEXT


class VectorRagQA:
    """Vector index approach: top-k verbalized KG documents as context for the LLM."""

    def __init__(self, llm, index, k=TOP_DOCUMENTS):
        self.index = index
        self.k = k
        prompt = ChatPromptTemplate.from_messages([("system", SYSTEM_TEXT + CONTEXT_TEXT), ("human", "{input}")])
        self.chain = prompt | llm | StrOutputParser()

    def ask(self, question):
        # Retrieval
        documents = self.index.retrieve(question, self.k)
        context = "\n".join(documents)

        # Answer Generation
        answer = self.chain.invoke({"input": question, "context": context})
        return {"question": question, "documents": documents, "answer": answer}
