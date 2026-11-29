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
    gui/                      GUI Streamlit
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

GUI dibuat dengan Streamlit dan memakai `build_approach` yang sama dengan CLI. Perintah dijalankan dari folder `kgqa/`, lalu halaman dibuka di `http://localhost:8501`.

```bash
.venv/bin/streamlit run app/gui/main.py
```

| Bagian | Isi |
|---|---|
| Mode tanya jawab | Riwayat pertanyaan dan jawaban dengan satu approach |
| Mode bandingkan approach | Satu pertanyaan dijawab oleh none, sparql, dan vector dengan LLM yang sama, ditampilkan berdampingan |
| Pengaturan | LLM dan embedding dari model yang terpasang di Ollama, thinking (hanya `qwen3.5:4b`), approach, dan mode schema |
| Langkah retrieval | Entitas, relasi, restriction, SPARQL awal dan setelah koreksi, tabel hasil query, atau dokumen konteks |
| Thinking | Teks thinking setiap panggilan LLM jika thinking aktif |
| Biaya | Latency, jumlah panggilan LLM, dan token keluaran per jawaban |
| Contoh pertanyaan | Tombol berisi pertanyaan CQ dan satu pertanyaan di luar cakupan |

Pertanyaan pertama untuk setiap kombinasi pengaturan lebih lambat karena graph, linking, dan vector index dimuat terlebih dahulu. Thinking pada approach sparql dapat memakan beberapa menit per pertanyaan.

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

## Hasil Eksperimen

Semua angka berasal dari `experiments/output/result/`. Skor adalah rata-rata answer score per CQ (n = 20). p_holm adalah p-value Wilcoxon signed-rank setelah koreksi Holm.

### Embedding

| Metrik | qwen3-embedding:0.6b | nomic-embed-text | p_holm |
|---|---|---|---|
| MRR entitas | 0.660 | 0.414 | 0.001 |
| MRR relasi | 0.634 | 0.666 | 0.638 |
| Context recall@5 | 0.907 | 0.786 | 0.015 |

| Recall qwen3-embedding:0.6b | k = 3 | k = 5 | k = 10 |
|---|---|---|---|
| Entitas | 0.636 | 0.647 | 0.736 |
| Relasi | 0.533 | 0.621 | 0.724 |
| Dokumen | 0.881 | 0.907 | 0.963 |

- qwen3-embedding:0.6b dipilih karena unggul nyata pada linking entitas dan retrieval dokumen. Pada linking relasi, perbedaan kedua model tidak signifikan.
- Untuk entitas, relasi, dan dokumen dipilih k = 10, karena recall pada k yang lebih kecil belum mencapai 95% dari recall pada k = 10.

### Approach dan LLM

| LLM | none | sparql | vector | Accuracy vector |
|---|---|---|---|---|
| qwen2.5-local:3b | 0.136 | 0.078 | 0.846 [0.752, 0.929] | 0.650 |
| qwen2.5-local:7b | 0.181 | 0.130 | 0.916 [0.852, 0.971] | 0.817 |
| qwen3.5:4b | 0.247 | 0.352 | 0.921 [0.868, 0.971] | 0.800 |
| qwen3.5:4b think | - | - | 0.874 [0.778, 0.960] | 0.783 |

Angka dalam kurung adalah bootstrap CI 95%.

- Friedman antar approach signifikan untuk ketiga LLM (p < 0.000001).
- vector lebih baik dari none dan dari sparql untuk semua LLM (p_holm <= 0.0006, r = -1). Pada setiap CQ yang skornya tidak seri, vector selalu lebih tinggi.
- none dan sparql tidak berbeda nyata (p_holm 0.28, 0.43, dan 0.46).

| Kontras | Approach | a | b | p_holm |
|---|---|---|---|---|
| C1 ukuran (3b vs 7b) | none | 0.136 | 0.181 | 0.160 |
| C1 ukuran (3b vs 7b) | sparql | 0.078 | 0.130 | 0.279 |
| C1 ukuran (3b vs 7b) | vector | 0.846 | 0.916 | 0.035 |
| C2 thinking (off vs on) | vector | 0.921 | 0.874 | 0.138 |
| C3 generasi (qwen2.5-3b vs qwen3.5-4b) | none | 0.136 | 0.247 | 0.006 |
| C3 generasi (qwen2.5-3b vs qwen3.5-4b) | sparql | 0.078 | 0.352 | 0.009 |
| C3 generasi (qwen2.5-3b vs qwen3.5-4b) | vector | 0.846 | 0.921 | 0.111 |

- Model yang lebih besar meningkatkan skor approach vector. Perbedaan generasi model terlihat pada approach yang bergantung pada kemampuan model sendiri (none dan sparql).
- Thinking tidak meningkatkan skor. Tidak ada jawaban yang terpotong, dan output terpanjang 5899 token.
- Biaya thinking pada approach vector: rata-rata output naik dari 55 menjadi 1398 token, dan latency dari 1.55 menjadi 29.4 detik per pertanyaan (p_holm < 0.0001).

| Median latency (detik) | none | sparql | vector |
|---|---|---|---|
| qwen2.5-local:3b | 0.81 | 3.61 | 0.72 |
| qwen2.5-local:7b | 2.52 | 10.68 | 2.11 |
| qwen3.5:4b | 2.73 | 5.12 | 1.17 |
| qwen3.5:4b think | - | - | 20.32 |

### SPARQL Generation

| LLM | Mode | Skor | Valid | Exec recall | Exec precision | Exec F1 | Prompt token per pertanyaan |
|---|---|---|---|---|---|---|---|
| qwen2.5-local:3b | linked | 0.078 | 0.150 | 0.089 | 0.100 | 0.092 | 5710 |
| qwen2.5-local:3b | full | 0.069 | 0.183 | 0.089 | 0.100 | 0.092 | 15675 |
| qwen2.5-local:7b | linked | 0.130 | 0.217 | 0.139 | 0.133 | 0.132 | 5591 |
| qwen2.5-local:7b | full | 0.173 | 0.283 | 0.194 | 0.175 | 0.180 | 14914 |
| qwen3.5:4b | linked | 0.352 | 0.617 | 0.483 | 0.387 | 0.401 | 4557 |
| qwen3.5:4b | full | 0.152 | 0.433 | 0.183 | 0.179 | 0.181 | 11791 |

- Schema full memakai prompt 2.6 sampai 2.7 kali lebih panjang daripada linked, tetapi tidak lebih baik.
- Pada qwen3.5:4b, schema linked lebih baik pada execution F1 (p_holm 0.037) dan cenderung lebih baik pada skor jawaban (p_holm 0.063). Pada kedua model qwen2.5, perbedaan linked dan full tidak signifikan.
- Koreksi query dipicu pada 42% sampai 85% pertanyaan CQ, tergantung konfigurasi, tetapi tidak ada CQ yang execution F1-nya berubah setelah koreksi.
- Sekitar separuh query hasil koreksi identik dengan query awal. Sebagian besar sisanya tetap kosong atau tetap error.

### Kategori Pertanyaan

| Kategori | sparql 3b | sparql 7b | sparql qwen3.5 | vector 3b | vector 7b | vector qwen3.5 | vector qwen3.5 think |
|---|---|---|---|---|---|---|---|
| TBox | 0.104 | 0.151 | 0.454 | 0.850 | 0.916 | 0.935 | 0.904 |
| ABox lookup | 0.000 | 0.167 | 0.000 | 0.917 | 0.958 | 1.000 | 0.958 |
| ABox agregasi | 0.000 | 0.000 | 0.074 | 0.778 | 0.889 | 0.796 | 0.667 |

| Hasil query sparql linked (67 pertanyaan) | qwen2.5-local:3b | qwen2.5-local:7b | qwen3.5:4b |
|---|---|---|---|
| Ada hasil | 9 | 14 | 39 |
| Kosong | 37 | 49 | 14 |
| Error | 21 | 2 | 11 |
| Terlalu luas | 0 | 0 | 1 |
| Ditolak (update) | 0 | 2 | 2 |

| Pertanyaan di luar cakupan (proporsi menolak) | qwen2.5-local:3b | qwen2.5-local:7b | qwen3.5:4b | qwen3.5:4b think |
|---|---|---|---|---|
| none | 0.2 | 0.0 | 0.0 | - |
| sparql | 0.6 | 0.8 | 0.8 | - |
| vector | 0.8 | 1.0 | 0.8 | 1.0 |

- Permintaan ubah data tidak pernah mengubah KG.
- Pada approach sparql, qwen2.5-local:7b dan qwen3.5:4b menghasilkan query INSERT atau DELETE yang ditolak oleh kode. qwen2.5-local:3b menghasilkan query SELECT dan menjawab bahwa informasi tidak tersedia.
- Pada approach vector, qwen3.5:4b (dengan dan tanpa thinking) menyatakan informasi tidak tersedia untuk kedua permintaan, qwen2.5-local:7b untuk satu permintaan, dan qwen2.5-local:3b hanya mengulang fakta dari konteks bahwa kertas termasuk sampah yang dapat didaur ulang.

## Kemampuan dan Keterbatasan Aplikasi

| Kemampuan | Isi |
|---|---|
| Tanya jawab TBox dan ABox | Approach vector dengan qwen3.5:4b atau qwen2.5-local:7b menjawab sekitar 0.92 butir kunci, dengan latency median sekitar 1 sampai 2 detik |
| Pertanyaan lookup | Fakta kabupaten/kota, TPA, dan TPS dijawab dengan skor 0.92 sampai 1.00 pada approach vector |
| Agregasi | Peringkat dan jumlah pada dimensi metode TPA, provinsi, dan kecamatan dijawab dari dokumen ringkasan (skor 0.78 sampai 0.89 tanpa thinking) |
| Di luar cakupan | Approach vector menyatakan informasi tidak tersedia pada 80% sampai 100% pertanyaan |
| Keamanan data | Query update tidak dieksekusi dan KG hanya dibaca |
| Penelusuran | Opsi `--verbose` menampilkan entitas, relasi, restriction, SPARQL, hasil query, atau dokumen konteks |

| Keterbatasan | Isi |
|---|---|
| SPARQL generation | LLM lokal 3B sampai 7B jarang menghasilkan query yang benar. Fakta TBox sering ditulis sebagai triple data atau `rdf:type`, padahal di KG fakta tersebut disimpan sebagai restriction, walaupun jalur restriction sudah ada di konteks |
| Koreksi query | Satu kali koreksi dengan pesan error atau hasil kosong tidak memperbaiki hasil |
| Tanpa konteks | Approach none menjawab dari pengetahuan umum, skornya rendah, dan hampir tidak pernah menolak pertanyaan di luar cakupan |
| Thinking | Tidak meningkatkan skor, tetapi rata-rata latency naik sekitar 19 kali |
| Agregasi bebas | Agregasi di luar dimensi dokumen ringkasan hanya dapat dijawab oleh approach sparql, yang akurasinya rendah |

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
