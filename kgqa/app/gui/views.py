import pandas as pd
import streamlit as st

from app.settings import MAX_RESULT_ROWS


# Text Helpers
def plain_text(text):
    return str(text).replace("$", "\\$")  # tanda $ tidak dibaca sebagai LaTeX


def cost_text(cost):
    text = f"{cost['latency']:.1f} detik | {cost['calls']} panggilan LLM | {cost['output_tokens']} token keluaran"
    if cost["truncated"]:
        text += " | terpotong batas token"
    return text


# Retrieval Steps
def show_linking(trace):
    st.markdown("**Entitas**")
    st.write(", ".join(trace["entities"]))
    st.markdown("**Relasi**")
    st.write(", ".join(trace["relations"]))
    st.markdown("**Restriction**")
    if trace["restrictions"]:
        st.code("\n".join(trace["restrictions"]), language="turtle")
    else:
        st.write("-")


def show_sparql(trace):
    # Rejected Update
    if trace.get("rejected"):
        st.warning("Query mengubah data, sehingga tidak dieksekusi.")
        st.code(trace["query"], language="sparql")
        return

    # First and Final Query
    if trace.get("corrected"):
        st.markdown("**SPARQL awal**")
        st.code(trace["first_query"], language="sparql")
        st.caption("Masalah: " + trace["first_problem"])
        st.markdown("**SPARQL setelah koreksi**")
    else:
        st.markdown("**SPARQL**")
    st.code(trace["query"], language="sparql")

    # Query Result
    if trace.get("error"):
        st.error("Error: " + trace["error"])
    elif trace.get("too_broad"):
        st.warning(f"Hasil lebih dari {MAX_RESULT_ROWS} baris, query terlalu luas.")
    st.markdown(f"**Hasil query ({len(trace['rows'])} baris)**")
    if trace["rows"]:
        st.dataframe(pd.DataFrame(trace["rows"]), hide_index=True)


def show_documents(trace):
    st.markdown(f"**Dokumen konteks ({len(trace['documents'])})**")
    for i, document in enumerate(trace["documents"], start=1):
        st.markdown(f"{i}. {plain_text(document)}")


def show_trace(trace):
    """Show the retrieval steps of one answer inside an expander."""
    if "query" not in trace and "documents" not in trace:
        st.caption("Tanpa retrieval, LLM menjawab dari pengetahuan internal.")
        return
    with st.expander("Langkah retrieval"):
        if "entities" in trace:
            show_linking(trace)
        if "query" in trace:
            show_sparql(trace)
        if "documents" in trace:
            show_documents(trace)


def show_thinking(thinking):
    if not thinking:
        return
    with st.expander(f"Thinking ({len(thinking)} panggilan LLM)"):
        for i, text in enumerate(thinking, start=1):
            if len(thinking) > 1:
                st.markdown(f"**Panggilan {i}**")
            st.text(text)


# Answer
def show_result(result):
    """Show the answer, cost, thinking text, and retrieval steps of one approach."""
    trace = result["trace"]
    st.markdown(plain_text(trace["answer"]))
    if "exception" in trace:
        st.error("Exception: " + trace["exception"])
    st.caption(cost_text(result["cost"]))
    show_thinking(result["thinking"])
    show_trace(trace)
