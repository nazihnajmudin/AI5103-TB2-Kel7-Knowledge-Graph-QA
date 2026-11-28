# KGQA Pengelolaan Sampah Rumah Tangga

Aplikasi tanya jawab di atas knowledge graph pengelolaan sampah rumah tangga (ontologi PP 81/2012 dan Permen PU 03/PRT/M/2013, data SIPSN dan TPS Kabupaten Probolinggo). Pertanyaan bahasa Indonesia dijawab oleh LLM lokal melalui Ollama. Folder ini berisi program CLI (`app/`) dan eksperimen evaluasi (`experiments/`).

## Approach

| Approach | Opsi CLI | Retrieval | Generation |
|---|---|---|---|
| Tanpa konteks | `none` | Tidak ada | LLM menjawab dari pengetahuan internal |
| SPARQL Generation | `sparql` | LLM menyusun SPARQL dari konteks schema (entitas, relasi, dan jalur restriction class) dengan contoh few-shot dan chain of thought, query dieksekusi dengan rdflib, satu kali koreksi jika error, kosong, atau terlalu luas | LLM menyusun jawaban dari hasil query |
| Vector Index | `vector` | Hasil SPARQL diverbalisasi menjadi dokumen, di-embed, disimpan di Chroma, diambil top-k | LLM menjawab dari dokumen konteks |

| Mode schema (`sparql`) | Opsi CLI | Konteks schema |
|---|---|---|
| Linked | `--schema linked` | Top-k entitas dan relasi hasil entity dan relation linking dengan embedding, ditambah restriction yang class atau nilainya termasuk entitas hasil linking |
| Full | `--schema full` | Seluruh class, ringkasan individu, seluruh property, dan seluruh restriction |

Restriction ditulis sebagai jalur dari class ke node `owl:Restriction`, misalnya `sch:SampahB3 rdfs:subClassOf [owl:onProperty sch:ditampungDalam ; owl:hasValue ind:WadahSampahB3]`, karena sebagian besar relasi di KG hanya dipakai di dalam restriction.

Query yang mengubah data (INSERT, DELETE, dan sejenisnya) tidak dieksekusi, sehingga KG hanya dibaca. Hasil query dibaca paling banyak 1000 baris, hasil yang lebih banyak dianggap terlalu luas dan memicu koreksi.

## Struktur Folder

```
kgqa/
  README.md
  requirements.txt
  modelfiles/                 Modelfile Ollama untuk GGUF Qwen2.5
  cache/                      cache embedding dan Chroma, dibuat otomatis
  app/
    main.py                   CLI: index, ask, chat
    settings.py               konfigurasi aplikasi
    knowledge/                akses KG, deskripsi schema, verbalisasi dokumen
    retrieval/                embedding, entity dan relation linking, vector store
    llm/                      klien Ollama, template prompt
    approaches/               none, sparql, vector, dan build_approach
    gui/                      placeholder GUI
  experiments/
    settings.py               konfigurasi eksperimen dan mode smoke
    questions.json            test set
    runner.py                 eksekusi test set per konfigurasi
    metrics.py                skor jawaban dan metrik retrieval
    stats.py                  uji statistik
    notebooks/                01 sampai 04
    output/runs/              log jsonl per konfigurasi
    output/result/            tabel hasil untuk notebook lain dan laporan
```

## Kebutuhan

| Komponen | Versi |
|---|---|
| Python | 3.12 |
| Ollama | 0.40 atau lebih baru |
| LLM | `qwen2.5-local:3b`, `qwen2.5-local:7b` (GGUF Qwen2.5-Instruct Q4_K_M), `qwen3.5:4b` |
| Embedding | `qwen3-embedding:0.6b`, `nomic-embed-text` |
| KG | `../ontology/AI5103-TB2-Kelompok7-Ontology-RML.ttl` |

## Instalasi

```bash
cd kgqa
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Model Ollama:

```bash
ollama pull qwen3.5:4b
ollama pull qwen3-embedding:0.6b
ollama pull nomic-embed-text
```

Model Qwen2.5 dibuat dari file GGUF Qwen2.5-Instruct Q4_K_M dengan Modelfile di `modelfiles/` (template chat Qwen2.5). File GGUF diletakkan di folder yang sama dengan Modelfile, atau path pada baris `FROM` disesuaikan.

```bash
cd modelfiles
ollama create qwen2.5-local:3b -f Modelfile-qwen2.5-3b
ollama create qwen2.5-local:7b -f Modelfile-qwen2.5-7b
```

GGUF 7B yang terpecah dua digabung terlebih dahulu dengan alat `llama-gguf-split` dari llama.cpp:

```bash
llama-gguf-split --merge qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf qwen2.5-7b-instruct-q4_k_m.gguf
```

Alamat Ollama bawaan adalah `http://172.21.208.1:11434` (Ollama Windows diakses dari WSL). Alamat lain diatur dengan variabel lingkungan:

```bash
export OLLAMA_URL=http://localhost:11434
```

## Penggunaan CLI

Semua perintah dijalankan dari folder `kgqa/`.

```bash
# Cache linking dan vector index
.venv/bin/python -m app.main index

# Satu pertanyaan
.venv/bin/python -m app.main ask "Termasuk jenis sampah apa botol minuman?" --approach sparql --verbose

# Schema lengkap tanpa linking
.venv/bin/python -m app.main ask "Berapa luas lahan dan radius pelayanan TPS 3R?" --schema full --verbose

# Tanya jawab interaktif
.venv/bin/python -m app.main chat --approach vector --llm qwen3.5:4b --think
```

| Opsi | Nilai |
|---|---|
| `--approach` | `none`, `sparql`, `vector` |
| `--llm` | Nama model Ollama, bawaan `qwen2.5-local:7b` |
| `--think` | Thinking untuk `qwen3.5:4b` |
| `--embed` | Nama model embedding, bawaan `qwen3-embedding:0.6b` |
| `--schema` | `linked` atau `full` untuk approach `sparql` |
| `--verbose` | Tampilkan entitas, relasi, dan restriction hasil linking, SPARQL, hasil query, atau dokumen konteks |

Nilai bawaan embedding dan top-k (10 entitas, 10 relasi, 10 dokumen) berasal dari eksperimen embedding dan diatur di `app/settings.py`.

## GUI

GUI belum dibuat. `app/gui/main.py` adalah placeholder yang mencatat rencana fitur:

| Rencana | Isi |
|---|---|
| Masukan | Kolom pertanyaan dan riwayat tanya jawab |
| Pengaturan | Approach, LLM, thinking, dan mode schema |
| Panel retrieval | Entitas, relasi, SPARQL, hasil query, atau dokumen konteks |
| Backend | `build_approach` yang sama dengan CLI |

```bash
.venv/bin/python -m app.gui.main
```

## Eksperimen

| Notebook | Isi | Hasil di `output/result/` |
|---|---|---|
| `01_embedding` | Perbandingan embedding dan pemilihan k (tanpa LLM) | `embedding_metrics.csv`, `embedding_tests.csv`, `embedding_choice.json` |
| `02_approach_llm` | Perbandingan approach dan LLM, kontras ukuran, thinking (approach vector), dan generasi model | `scores.csv`, `summary.csv`, `approach_tests.csv`, `llm_contrasts.csv`, `thinking_sensitivity.csv`, `cost.csv`, `cost_tests.csv` |
| `03_sparql_ablation` | Mode schema linked vs full, efek koreksi query pada execution F1 | `schema_mode_scores.csv`, `schema_mode_tests.csv`, `correction.csv`, `correction_tests.csv` |
| `04_capabilities` | Skor per kategori, hasil query SPARQL, pertanyaan di luar cakupan, permintaan ubah data, contoh kegagalan | `category_scores.csv`, `query_outcomes.csv`, `out_of_scope.csv`, `update_requests.csv`, `failures.csv` |

Notebook dijalankan berurutan dari `experiments/notebooks/` karena notebook berikutnya membaca hasil notebook sebelumnya. Run yang terputus dapat dilanjutkan, pertanyaan yang sudah ada di log jsonl dilewati.

| Mode | Cara | Output |
|---|---|---|
| Penuh | Jalankan notebook seperti biasa | `output/runs/`, `output/result/` |
| Smoke | `SMOKE=1` sebelum menjalankan Jupyter, 5 pertanyaan (satu per kategori) untuk semua konfigurasi | `output/smoke/` |

```bash
cd experiments/notebooks
for nb in 01_embedding 02_approach_llm 03_sparql_ablation 04_capabilities; do
    SMOKE=1 ../../.venv/bin/jupyter nbconvert --to notebook --execute $nb.ipynb --output ../output/smoke/$nb.ipynb
done
```

| Aspek | Isi |
|---|---|
| Test set | 20 CQ x 3 varian (asli, parafrase leksikal, parafrase singkat), 5 pertanyaan di luar cakupan, 2 permintaan ubah data |
| Skor jawaban | Proporsi butir kunci expected answer yang muncul di jawaban, butir yang sudah ada di pertanyaan tidak dihitung |
| Kualitas query | Valid query rate, execution recall (baris emas yang ditemukan), precision (baris hasil yang memuat nilai emas), dan F1 |
| Unit analisis | CQ (n = 20), skor = rata-rata tiga varian |
| Uji | Friedman dan Wilcoxon signed-rank berpasangan dengan koreksi Holm, bootstrap CI 95% |
| Konfigurasi | 02: 3 approach x 3 LLM ditambah qwen3.5:4b think untuk vector (10 x 67 jawaban). 03: sparql full schema x 3 LLM (3 x 67 jawaban) |

## Keterbatasan Rancangan

| Aspek | Keterbatasan |
|---|---|
| Reasoning | rdflib tanpa reasoner, fakta yang hanya dapat diperoleh dari inferensi OWL tidak ditemukan oleh query |
| Skor jawaban | Pencocokan butir kunci tidak menghukum jawaban yang menyebut banyak alternatif sekaligus |
| Execution F1 | Baris dicocokkan dari nilai mana pun di baris tersebut, bukan per kolom |
| Langkah jawaban SPARQL | LLM kecil kadang menyatakan informasi tidak tersedia walaupun hasil query sudah memuat jawaban |
| Vector index | Dokumen ringkasan agregasi dibuat untuk dimensi data yang ada (metode TPA, provinsi, kecamatan), agregasi di luar dimensi tersebut tidak tersedia |
| Konteks | `num_ctx` 12288, hasil query yang dikirim ke LLM dibatasi 50 baris |
| Thinking | Dengan temperature 0 dan batas 4096 token, thinking qwen3.5:4b pada approach sparql terpotong pada 10 dari 15 panggilan di smoke test, sehingga thinking hanya dievaluasi pada approach vector dengan batas 8192 token. Pertanyaan yang jawabannya tetap terpotong dilaporkan terpisah di `thinking_sensitivity.csv` |
| Data | Kolom SIPSN yang tidak dipetakan ke ontologi (misalnya bank sampah) tidak dapat dijawab |
