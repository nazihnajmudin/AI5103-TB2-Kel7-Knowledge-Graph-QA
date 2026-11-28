from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.llm.prompts import SYSTEM_TEXT


class NoContextQA:
    """Baseline without KG context: the LLM answers from its internal knowledge."""

    def __init__(self, llm):
        prompt = ChatPromptTemplate.from_messages([("system", SYSTEM_TEXT), ("human", "{input}")])
        self.chain = prompt | llm | StrOutputParser()

    def ask(self, question):
        return {"question": question, "answer": self.chain.invoke({"input": question})}
