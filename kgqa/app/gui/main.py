import sys
import time
from pathlib import Path

# Project Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # streamlit run hanya menambahkan folder app/gui

import requests
import streamlit as st

from app.settings import OLLAMA_URL, DEFAULT_LLM, DEFAULT_EMBED, DEFAULT_SCHEMA_MODE, THINKING_MODELS
from app.approaches import APPROACHES, build_approach
from app.knowledge.graph import load_graph
from app.llm.client import UsageCounter
from app.gui.views import show_result

MODES = ["Tanya jawab", "Bandingkan approach"]
SCHEMA_MODES = {"linked": "Linked (hasil linking)", "full": "Full (schema lengkap)"}
EXAMPLE_QUESTIONS = [
    "Termasuk jenis sampah apa botol minuman?",
    "wadah sampah B3 labelnya apa dan warnanya apa?",
    "Siapa saja yang melakukan pemilahan sampah?",
    "Berapa luas lahan dan radius pelayanan TPS 3R?",
    "Kabupaten/kota mana saja yang TPA-nya menggunakan metode lahan urug saniter?",
    "Berapa timbulan sampah dan persentase sampah terkelola di Kota Surabaya, dan metode apa yang digunakan TPA-nya?",
    "Berapa jumlah TPS yang disediakan Pemerintah Kabupaten Probolinggo, dan kecamatan mana yang memiliki TPS terbanyak?",
    "Siapa menteri lingkungan hidup Indonesia saat ini?",
]


# Cached Resources
@st.cache_resource(show_spinner="Memuat knowledge graph...")
def get_graph():
    return load_graph()


@st.cache_resource(show_spinner="Menyiapkan approach...")
def get_approach(approach, llm, think, embed, schema_mode):
    """Build one approach per setting combination, shared across reruns."""
    counter = UsageCounter()
    qa = build_approach(approach, llm, think, embed, schema_mode, graph=get_graph(), counter=counter)
    return qa, counter


@st.cache_data(ttl=30, show_spinner=False)
def ollama_models():
    """Return the model names installed in Ollama, None if Ollama cannot be reached."""
    try:
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=3)
        response.raise_for_status()
        return sorted(model["name"] for model in response.json()["models"])
    except requests.RequestException:
        return None


# Question Answering
def ask(approach, settings, question):
    """Answer one question with one approach and return the trace, cost, and thinking text."""
    start = time.time()
    counter = None
    try:
        qa, counter = get_approach(approach, settings["llm"], settings["think"], settings["embed"],
                                   settings["schema_mode"])
        counter.reset()
        trace = qa.ask(question)
    except Exception as e:
        trace = {"question": question, "answer": "Pertanyaan tidak dapat dijawab.", "exception": str(e)}

    cost = {"latency": time.time() - start, "calls": 0, "output_tokens": 0, "truncated": 0}
    thinking = []
    if counter:
        cost.update({"calls": counter.calls, "output_tokens": counter.output_tokens, "truncated": counter.truncated})
        thinking = list(counter.reasoning)
    return {"approach": approach, "trace": trace, "cost": cost, "thinking": thinking}


def settings_label(settings, approach=None):
    parts = [APPROACHES[approach]] if approach else []
    parts.append(settings["llm"] + (" think" if settings["think"] else ""))
    if approach in (None, "sparql"):
        parts.append("schema " + settings["schema_mode"])
    return " | ".join(parts)


# Sidebar
def option_index(options, default):
    return options.index(default) if default in options else 0


def sidebar(models):
    """Draw the settings, status, and example questions, and return the chosen settings."""
    st.sidebar.header("Pengaturan")
    mode = st.sidebar.radio("Mode", MODES)

    # Models
    llm_options = [m for m in models if "embed" not in m]
    embed_options = [m for m in models if "embed" in m]
    llm = st.sidebar.selectbox("LLM", llm_options, index=option_index(llm_options, DEFAULT_LLM))
    think = st.sidebar.checkbox("Thinking", disabled=llm not in THINKING_MODELS,
                                help="Hanya untuk " + ", ".join(THINKING_MODELS))
    embed = st.sidebar.selectbox("Embedding", embed_options, index=option_index(embed_options, DEFAULT_EMBED))

    # Approach and Schema
    approach = None
    if mode == MODES[0]:
        approach = st.sidebar.selectbox("Approach", list(APPROACHES), format_func=APPROACHES.get,
                                        index=list(APPROACHES).index("vector"))
    schema_mode = DEFAULT_SCHEMA_MODE
    if approach in (None, "sparql"):
        schema_mode = st.sidebar.selectbox("Schema SPARQL", list(SCHEMA_MODES), format_func=SCHEMA_MODES.get,
                                           index=list(SCHEMA_MODES).index(DEFAULT_SCHEMA_MODE))
        if think:
            st.sidebar.warning("Thinking pada SPARQL Generation dapat memakan beberapa menit per pertanyaan.")

    # Status
    st.sidebar.divider()
    st.sidebar.success(f"Ollama terhubung ({len(models)} model)")
    if not embed_options:
        st.sidebar.error("Belum ada model embedding di Ollama.")
    if st.sidebar.button("Hapus riwayat"):
        st.session_state.messages = []
        st.session_state.comparisons = []

    # Example Questions
    st.sidebar.divider()
    st.sidebar.subheader("Contoh pertanyaan")
    for i, question in enumerate(EXAMPLE_QUESTIONS):
        if st.sidebar.button(question, key=f"example_{i}", width="stretch"):
            st.session_state.pending = question

    return {"mode": mode, "llm": llm, "think": think and llm in THINKING_MODELS, "embed": embed,
            "approach": approach, "schema_mode": schema_mode}


def next_question(placeholder):
    question = st.chat_input(placeholder)
    return question or st.session_state.pop("pending", None)


# Chat Mode
def chat_page(settings):
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            if message["role"] == "user":
                st.markdown(message["content"])
            else:
                st.caption(message["label"])
                show_result(message["result"])

    question = next_question("Tulis pertanyaan tentang pengelolaan sampah rumah tangga")
    if not question:
        return
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    label = settings_label(settings, settings["approach"])
    with st.chat_message("assistant"):
        st.caption(label)
        with st.spinner("Menjawab..."):
            result = ask(settings["approach"], settings, question)
        show_result(result)
    st.session_state.messages.append({"role": "assistant", "label": label, "result": result})


# Compare Mode
def show_comparison(comparison):
    st.markdown("#### " + comparison["question"])
    st.caption(comparison["label"])
    for column, result in zip(st.columns(len(comparison["results"])), comparison["results"]):
        with column:
            st.markdown("##### " + APPROACHES[result["approach"]])
            show_result(result)
    st.divider()


def compare_page(settings):
    st.caption("Satu pertanyaan dijawab oleh ketiga approach dengan LLM yang sama.")
    for comparison in st.session_state.comparisons:
        show_comparison(comparison)

    question = next_question("Tulis pertanyaan untuk dibandingkan")
    if not question:
        return

    # Sequential Answers
    st.markdown("#### " + question)
    label = settings_label(settings)
    st.caption(label)
    results = []
    for column, approach in zip(st.columns(len(APPROACHES)), APPROACHES):
        with column:
            st.markdown("##### " + APPROACHES[approach])
            with st.spinner("Menjawab..."):
                result = ask(approach, settings, question)
            show_result(result)
            results.append(result)
    st.session_state.comparisons.append({"question": question, "label": label, "results": results})


# Page
def main():
    """Streamlit page for question answering and approach comparison on the waste management KG."""
    st.set_page_config(page_title="KGQA Sampah Rumah Tangga", layout="wide")
    st.title("KGQA Pengelolaan Sampah Rumah Tangga")
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("comparisons", [])

    # Ollama Check
    models = ollama_models()
    if models is None:
        st.error(f"Ollama tidak dapat dihubungi di {OLLAMA_URL}. Jalankan Ollama atau atur variabel OLLAMA_URL.")
        st.stop()

    settings = sidebar(models)
    if settings["mode"] == MODES[0]:
        chat_page(settings)
    else:
        compare_page(settings)


main()
