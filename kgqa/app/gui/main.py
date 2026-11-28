from app.approaches import APPROACHES

# Planned Layout
PLANNED_FEATURES = [
    "kolom pertanyaan dan riwayat tanya jawab",
    "pilihan approach, LLM, thinking, dan mode schema",
    "panel langkah retrieval: entitas, relasi, SPARQL, hasil query, atau dokumen konteks",
]


def main():
    """Placeholder GUI, rencana antarmuka grafis di atas build_approach yang sama dengan CLI."""
    print("GUI belum tersedia. Gunakan CLI: python -m app.main chat")
    print("Approach yang akan didukung:", ", ".join(APPROACHES.values()))
    print("Rencana fitur:")
    for feature in PLANNED_FEATURES:
        print("  -", feature)


if __name__ == "__main__":
    main()
