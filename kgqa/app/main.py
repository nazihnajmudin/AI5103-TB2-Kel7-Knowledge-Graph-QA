import argparse
import time

from app.settings import DEFAULT_LLM, DEFAULT_EMBED, DEFAULT_SCHEMA_MODE, THINKING_MODELS
from app.approaches import APPROACHES, build_approach
from app.knowledge.graph import load_graph
from app.llm.client import UsageCounter
from app.retrieval.embedder import Embedder
from app.retrieval.linker import Linker
from app.retrieval.vector_store import VectorIndex


# Output Formatting
def print_trace(trace, verbose):
    """Print the retrieval steps (verbose) and the final answer."""
    if verbose:
        # Linking Result
        if "entities" in trace:
            print("Entitas   :", ", ".join(trace["entities"]))
            print("Relasi    :", ", ".join(trace["relations"]))
            print("Restriction:")
            for line in trace["restrictions"]:
                print("  ", line)

        # SPARQL Query
        if trace.get("corrected"):
            print("SPARQL awal:")
            print(trace["first_query"])
            print("Masalah   :", trace["first_problem"])
        if "query" in trace:
            print("SPARQL:")
            print(trace["query"])

        # Query Result
        if "rows" in trace:
            count = f"lebih dari {len(trace['rows'])}" if trace.get("too_broad") else str(len(trace["rows"]))
            print(f"Hasil query ({count} baris):")
            for row in trace["rows"][:10]:
                print("  ", row)

        # Vector Context
        if "documents" in trace:
            print("Dokumen konteks:")
            for doc in trace["documents"]:
                print("  -", doc)

        if "exception" in trace:
            print("Error     :", trace["exception"])

    print()
    print("Jawaban:")
    print(trace["answer"])


# Question Answering
def build_from_args(args):
    if args.think and args.llm not in THINKING_MODELS:
        print(f"Model {args.llm} tidak mendukung thinking, --think diabaikan.")
        args.think = False
    counter = UsageCounter()
    qa = build_approach(args.approach, args.llm, args.think, args.embed, args.schema, counter=counter)
    return qa, counter


def ask_once(qa, counter, question, verbose):
    counter.reset()
    start = time.time()
    try:
        trace = qa.ask(question)
    except Exception as e:
        trace = {"question": question, "answer": "-", "exception": str(e)}
    print_trace(trace, verbose)
    print(f"\n({time.time() - start:.1f} detik, {counter.calls} panggilan LLM, {counter.output_tokens} token keluaran)")


# Commands
def command_index(args):
    graph = load_graph()
    embedder = Embedder(args.embed)
    linker = Linker(graph, embedder)
    index = VectorIndex(graph, embedder)
    print(f"Kandidat entitas: {len(linker.entities)}, kandidat relasi: {len(linker.relations)}")
    print(f"Dokumen vector index: {index.collection.count()}")


def command_ask(args):
    qa, counter = build_from_args(args)
    ask_once(qa, counter, args.question, args.verbose)


def command_chat(args):
    qa, counter = build_from_args(args)
    print(f"Approach: {APPROACHES[args.approach]}, LLM: {args.llm}, thinking: {args.think}")
    print("Ketik pertanyaan, atau 'keluar' untuk berhenti.")
    while True:
        question = input("\n> ").strip()
        if question.lower() in ("keluar", "exit", "quit"):
            break
        if question:
            ask_once(qa, counter, question, args.verbose)


# Argument Parser
def main():
    parser = argparse.ArgumentParser(description="KGQA pengelolaan sampah rumah tangga")
    subparsers = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--approach", choices=list(APPROACHES), default="sparql")
    common.add_argument("--llm", default=DEFAULT_LLM, help="nama model Ollama")
    common.add_argument("--think", action="store_true", help="aktifkan thinking (qwen3.5:4b)")
    common.add_argument("--embed", default=DEFAULT_EMBED, help="nama model embedding")
    common.add_argument("--schema", choices=["linked", "full"], default=DEFAULT_SCHEMA_MODE,
                        help="konteks schema untuk approach sparql")
    common.add_argument("--verbose", action="store_true", help="tampilkan langkah retrieval")

    index_parser = subparsers.add_parser("index", help="bangun cache linking dan vector index")
    index_parser.add_argument("--embed", default=DEFAULT_EMBED)
    index_parser.set_defaults(func=command_index)

    ask_parser = subparsers.add_parser("ask", parents=[common], help="jawab satu pertanyaan")
    ask_parser.add_argument("question")
    ask_parser.set_defaults(func=command_ask)

    chat_parser = subparsers.add_parser("chat", parents=[common], help="tanya jawab interaktif")
    chat_parser.set_defaults(func=command_chat)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
