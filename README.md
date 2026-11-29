# KGQA Klasifikasi dan Pengelolaan Sampah Rumah Tangga di Indonesia

Tugas proyek AI5103 Foundational AI, Program Magister Artificial Intelligence, Sekolah Teknik Elektro dan Informatika, Institut Teknologi Bandung.

## Kelompok 7

| NIM | Nama |
|---|---|
| 13523144 | Muhamad Nazih Najmudin |
| 13523145 | Andri Nurdianto |

## Domain

Domain proyek ini adalah klasifikasi dan pengelolaan sampah rumah tangga di Indonesia. Cakupannya dibatasi oleh dua regulasi:

- Peraturan Pemerintah Nomor 81 Tahun 2012 tentang Pengelolaan Sampah Rumah Tangga dan Sampah Sejenis Sampah Rumah Tangga
- Peraturan Menteri Pekerjaan Umum Nomor 03/PRT/M/2013 tentang Penyelenggaraan Prasarana dan Sarana Persampahan

Kedua regulasi mengatur beberapa hal berikut:

- jenis sampah hasil pemilahan
- label dan warna wadah
- kegiatan pengurangan dan penanganan sampah
- pihak yang bertanggung jawab
- persyaratan fasilitas seperti TPS, TPS 3R, TPST, SPA, dan TPA

Ketentuan tersebut tersebar di banyak pasal dan lampiran. Ontologi membuat ketentuan itu eksplisit dan dapat diproses mesin. Sebagai contoh, wadah dan warna wadah suatu barang diturunkan dari jenis sampahnya, dan sampah diklasifikasikan berdasarkan sumbernya.

Ontologi kemudian dipopulasi dengan data terbuka:

| Data | Isi | Sumber |
|---|---|---|
| Statistik pengelolaan sampah SIPSN | 510 kabupaten/kota di 38 provinsi: timbulan sampah, persentase sampah terkelola, dan metode TPA | [Kementerian Lingkungan Hidup](https://sampahnasional.kemenlh.go.id/) |
| TPS Kabupaten Probolinggo s/d 2022 | 72 TPS dengan kecamatan dan jumlah kontainer | [Satu Data Kabupaten Probolinggo](https://satudata.probolinggokab.go.id/dataset/jumlah-tps-sampah) |

## Sistem

Sistem yang dirancang adalah asisten pengelolaan sampah rumah tangga dengan empat fitur:

| Fitur | Isi |
|---|---|
| Panduan pemilahan | Jenis sampah suatu barang beserta label dan warna wadahnya |
| Alur penanganan sampah | Kegiatan, pelaku, dan fasilitas pada pengurangan dan penanganan sampah |
| Ketentuan fasilitas | Luas lahan, radius pelayanan, dan metode pemrosesan akhir |
| Tanya jawab | Pertanyaan bahasa Indonesia dijawab oleh LLM lokal di atas knowledge graph |

| Step | Hasil |
|---|---|
| 1. Ontology Engineering | Ontologi OWL dengan 45 Class, 18 Object Property, 12 Data Property, 24 Individual, dan 54 restriction (895 triple) |
| 2. Ontology Verification | Empat pitfall OOPS! diperbaiki, ontologi tetap konsisten menurut reasoner HermiT |
| 3. SPARQL Queries | Query SELECT dan CONSTRUCT untuk 20 competency question serta query INSERT, DELETE, dan DESCRIBE |
| 4. KG Population | Data SIPSN dan TPS Probolinggo dipetakan ke ontologi, sehingga knowledge graph berisi 5571 triple |
| 5. LLM-Based KGQA | Aplikasi CLI dan GUI dengan tiga approach (tanpa konteks, SPARQL generation, vector index) dan LLM lokal melalui Ollama |

## Step 1 Ontology Engineering

Ontologi dibangun dengan tahapan Ontology Development 101:

1. Dari sumber regulasi dikumpulkan 121 terminologi, lalu dipilih 80 yang relevan dengan competency question.
2. Terminologi terpilih dipetakan menjadi Class, Property, atau Individual.
3. Aksioma ditambahkan, berupa subclass, disjointness, restriction, equivalent class, dan inverse property.

Namespace skema memakai prefix `sch:`, dan namespace individu memakai prefix `ind:`.

| Output | Isi |
|---|---|
| [AI5103-TB2-Kelompok7-Ontology.ttl](ontology/AI5103-TB2-Kelompok7-Ontology.ttl) | Ontologi dalam Turtle |
| [AI5103-TB2-Kelompok7-Ontology.rdf](ontology/AI5103-TB2-Kelompok7-Ontology.rdf) | Ontologi dalam RDF/XML |
| [AI5103-TB2-Kelompok7-Ontology.ttl.svg](ontology/AI5103-TB2-Kelompok7-Ontology.ttl.svg) | Visualisasi ontologi |
| [competency_questions.md](cq/competency_questions.md) | CQ-1 sampai CQ-15 beserta expected answer |
| [terminologi_reduced.json](ontology/terminologi_reduced.json) | Terminologi terpilih dari sumber regulasi |
| [owl_entities.json](ontology/owl_entities.json) | Pemetaan terminologi ke entitas OWL |

## Step 2 Ontology Verification

| Pitfall | Perbaikan |
|---|---|
| P11 Missing domain or range in properties | Domain dan range ditambahkan pada `dilakukanOleh` dan `dilaksanakanDi` |
| P13 Inverse relationships not explicitly declared | Tujuh inverse property ditambahkan, misalnya `menghasilkan` dan `menerimaSampahDari` |
| P20 Misusing ontology annotations | Label `SampahB3` diringkas dan nama lengkap dipindahkan ke `rdfs:comment` |
| P41 No license declared | Lisensi CC BY 4.0 dideklarasikan dengan `dcterms:license` |

OOPS! juga menyarankan agar `diangkutKe` dijadikan symmetric atau transitive. Saran ini tidak diikuti, karena pengangkutan sampah bersifat searah dan setiap pengangkutan merupakan satu perpindahan langsung.

| Output | Isi |
|---|---|
| [oops_hasil_akhir.pdf](oops/oops_hasil_akhir.pdf) | Laporan evaluasi akhir OOPS! |
| [oops_hasil_akhir.png](oops/oops_hasil_akhir.png) | Tangkapan layar evaluasi akhir |

## Step 3 SPARQL Queries

Pembagian competency question:

- CQ-1 sampai CQ-15 dijawab dari hierarki Class dan restriction.
- CQ-16 sampai CQ-20 dijawab dari data hasil populasi.

| Output | Isi |
|---|---|
| [competency_question.txt](cq/competency_question.txt) | Query SELECT dan CONSTRUCT beserta hasil eksekusi CQ-1 sampai CQ-20, serta INSERT, DELETE, dan DESCRIBE |
| [AI5103-TB2-Kelompok7-SPARQL Query.pdf](cq/AI5103-TB2-Kelompok7-SPARQL%20Query.pdf) | Query beserta tangkapan layar hasil |
| [competency_questions_data.md](cq/competency_questions_data.md) | CQ-16 sampai CQ-20 beserta expected answer |

## Step 4 KG Population

Kedua dataset dipetakan ke ontologi dengan aturan sebagai berikut:

- Setiap kabupaten/kota menjadi individu `sch:PemerintahKabupatenKota`.
- Kabupaten/kota yang memiliki TPA (442 dari 510) menyediakan satu `sch:TempatPemrosesanAkhir`, yang terhubung ke individu metode pemrosesan akhir.
- Setiap TPS Probolinggo menjadi individu `sch:TempatPenampunganSementara` yang disediakan oleh Kabupaten Probolinggo.

| Output | Isi |
|---|---|
| [sipsn_statistik_pengelolaan_sampah.csv](data/sipsn_statistik_pengelolaan_sampah.csv) | Data SIPSN (510 baris), dikonversi dari [berkas mentah](data/sipsn_statistik_pengelolaan_sampah_mentah.xls) dengan [sipsn_statistik_ke_csv.py](data/sipsn_statistik_ke_csv.py) |
| [probolinggo_tps_2022.csv](data/probolinggo_tps_2022.csv) | Data TPS Kabupaten Probolinggo (72 baris) |
| [data.json](data/data.json) | Metadata sumber data, waktu akses, dan arti kolom |
| [mapping.rml.ttl](data/mapping.rml.ttl) | Aturan mapping RML dari CSV ke ontologi (4 TriplesMap) |
| [sipsn_statistik_pengelolaan_sampah_clean.csv](data/sipsn_statistik_pengelolaan_sampah_clean.csv), [probolinggo_tps_2022_clean.csv](data/probolinggo_tps_2022_clean.csv) | CSV yang sudah dibersihkan sebagai sumber mapping RML |
| [AI5103-TB2-Kelompok7-Ontology-SIPSN.ttl](ontology/AI5103-TB2-Kelompok7-Ontology-SIPSN.ttl) | Hasil populasi data SIPSN (3808 triple) |
| [AI5103-TB2-Kelompok7-Ontology-Probolinggo.ttl](ontology/AI5103-TB2-Kelompok7-Ontology-Probolinggo.ttl) | Hasil populasi data TPS Probolinggo (360 triple) |
| [populated_rml.ttl](data/populated_rml.ttl) | Data hasil materialisasi RML (4678 triple) |
| [AI5103-TB2-Kelompok7-Ontology-RML.ttl](ontology/AI5103-TB2-Kelompok7-Ontology-RML.ttl) | Knowledge graph gabungan ontologi dan data (5571 triple), dipakai oleh step 5 |
| [AI5103-TB2-Kelompok7-Ontology-Revise.ttl](ontology/AI5103-TB2-Kelompok7-Ontology-Revise.ttl) | Knowledge graph gabungan hasil mapping Ontotext |

## Step 5 LLM-Based KGQA

Aplikasi menjawab pertanyaan bahasa Indonesia dengan LLM lokal melalui Ollama. KG dibaca dengan rdflib, dan aplikasi menyediakan tiga approach:

| Approach | Cara kerja |
|---|---|
| `none` | LLM menjawab tanpa konteks KG |
| `sparql` | LLM menyusun SPARQL dari konteks schema, query dieksekusi, lalu LLM menjawab dari hasil query |
| `vector` | KG diverbalisasi menjadi dokumen, dokumen yang paling relevan diambil dengan embedding, lalu LLM menjawab dari dokumen tersebut |

Hasil evaluasi pada 20 CQ (masing-masing dengan 3 varian pertanyaan) menunjukkan approach `vector` paling baik. Skornya 0.85 sampai 0.92 butir jawaban untuk qwen2.5 3B, qwen2.5 7B, dan qwen3.5 4B. Approach `sparql` hanya mencapai 0.08 sampai 0.35.

| Output | Isi |
|---|---|
| [kgqa/README.md](kgqa/README.md) | Instalasi, penggunaan CLI, hasil eksperimen, serta kemampuan dan keterbatasan aplikasi |
| [kgqa/app/](kgqa/app/) | Source code aplikasi CLI dan GUI |
| [kgqa/experiments/notebooks/](kgqa/experiments/notebooks/) | Notebook eksperimen 01 sampai 04 |
| [kgqa/experiments/output/result/](kgqa/experiments/output/result/) | Tabel hasil eksperimen |
| [kgqa/experiments/questions.json](kgqa/experiments/questions.json) | Test set |

### Demo

Demo membutuhkan Python 3.12 dan Ollama. Model yang dibutuhkan diunduh terlebih dahulu:

```bash
ollama pull qwen3.5:4b
ollama pull qwen3-embedding:0.6b
```

Aplikasi diinstal dan dijalankan dari folder `kgqa/`:

```bash
cd kgqa
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# Ollama di mesin yang sama
export OLLAMA_URL=http://localhost:11434

# Cache linking dan vector index
.venv/bin/python -m app.main index

# Satu pertanyaan dengan langkah retrieval
.venv/bin/python -m app.main ask "Termasuk jenis sampah apa botol minuman?" --approach vector --llm qwen3.5:4b --verbose

# Tanya jawab interaktif
.venv/bin/python -m app.main chat --approach vector --llm qwen3.5:4b
```

GUI dijalankan dengan perintah berikut, lalu halaman dibuka di `http://localhost:8501`. GUI menyediakan mode tanya jawab dan mode bandingkan ketiga approach, beserta langkah retrieval dan teks thinking.

```bash
.venv/bin/streamlit run app/gui/main.py
```

Approach lain dipilih dengan `--approach none` atau `--approach sparql`. Model Qwen2.5 dari berkas GGUF dan opsi CLI lainnya dijelaskan di [kgqa/README.md](kgqa/README.md).

## Struktur Repositori

| Folder | Isi |
|---|---|
| [ontology/](ontology/) | Ontologi dan knowledge graph hasil populasi |
| [oops/](oops/) | Hasil evaluasi OOPS! |
| [cq/](cq/) | Competency question, query SPARQL, dan hasilnya |
| [data/](data/) | Dataset, skrip konversi, dan hasil materialisasi |
| [kgqa/](kgqa/) | Aplikasi KGQA dan eksperimen |
