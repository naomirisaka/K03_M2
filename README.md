<div align="center">
  <h1>Minecraft Villager Trading League RAG</h1>
  <p><em>Proyek ini dibuat untuk memenuhi Tugas Besar IF4070 Representasi Pengetahuan dan Penalaran Milestone 2</em></p>
</div>

Sistem retrieval-augmented generation (RAG) untuk menjawab pertanyaan seputar pasar villager Minecraft, mulai dari klasifikasi villager, izin dagang, sampai house rules pasar komunitas. Setiap jawaban dilengkapi explanation terstruktur berupa citation ke chunk korpus dan reasoning chain yang merujuk ID aturan (R1 sampai R17).

## Tim

| Nama                 | NIM      |
| -------------------- | -------- |
| Sabilul Huda         | 13523072 |
| Farrel Athalla Putra | 13523118 |
| Naomi Risaka Sitorus | 13523122 |

Video penjelasan: [Google Drive](https://drive.google.com/file/d/1LGyP1V4K23xTwtkf36aGiHeTTEGUyYPJ/view?usp=sharing)

## Model dan Konfigurasi

| Komponen        | Pilihan                                     |
| --------------- | ------------------------------------------- |
| LLM             | `qwen3:4b` (Qwen3, 4B parameter) via Ollama |
| Embedding model | `bge-m3` (1024 dimensi) via Ollama          |
| Temperature     | 0                                           |
| Top-k chunk     | 8                                           |

Semua konfigurasi ada di `src/config.py`. Jika ingin mengganti LLM, ubah `MODEL_LLM` ke model Qwen lain dengan ukuran maksimal 8B, misalnya `qwen3:8b`.

## Cara Kerja

```
pertanyaan
   │
   ▼
query expansion (ontologi OWL)
   │
   ▼
hybrid retrieval: semantic (bge-m3) + BM25 + knowledge graph + ontology score
   │  digabung dengan Reciprocal Rank Fusion, ambil top-8
   ▼
Qwen3 4B (prompt + few-shot, output JSON)
   │
   ▼
validasi output: citation dan ID aturan dicek ulang terhadap chunk yang terambil
   │
   ▼
JSON jawaban + explanation
```

- **Korpus.** Dokumen di `data/sumber/` (S1 sampai S6) dipecah per bagian dokumen. Satu aturan jadi satu chunk dan satu individu jadi satu chunk. Hasilnya disimpan di `data/chunks.jsonl` dengan ID stabil berformat `S<kode>_c<nomor>`, misalnya `S5_c12`.
- **Retrieval.** Pertanyaan diperluas dengan sinonim, superclass, dan subclass dari ontologi Milestone 1 (`data/K03_M1P1_ontologi.owl`). Empat ranking digabung dengan RRF.
- **Generation.** Qwen diminta menjawab hanya dari konteks dan mengeluarkan JSON berisi jawaban, citation, dan reasoning steps.
- **Validasi.** Citation yang tidak ada di chunk terambil dibuang. ID aturan hanya diterima kalau muncul di teks chunk terambil. Jika tidak ada citation yang valid, jawaban otomatis diubah jadi abstain.

## Sumber Korpus

| Kode | Dokumen                                  |
| ---- | ---------------------------------------- |
| S1   | Mojang, _Valiant Villagers_ (2019)       |
| S2   | Minecraft Wiki, _Villager_ (snapshot)    |
| S3   | Minecraft Wiki, _Trading_ (snapshot)     |
| S4   | House rules pasar villager komunitas     |
| S5   | Daftar aturan R1 sampai R17              |
| S6   | Data individu (villager, player, permit) |

## Instalasi

### Prasyarat

- Python 3.10 atau lebih baru
- [Ollama](https://ollama.com/download)
- [SWI-Prolog](https://www.swi-prolog.org/download/stable) 9.x, hanya untuk evaluasi dan verifikasi Prolog

### 1. Clone repository

```bash
git clone https://github.com/naomirisaka/K03_M2.git
cd K03_M2
```

### 2. Pull model

Pastikan Ollama sudah jalan (aplikasi Ollama terbuka, atau jalankan `ollama serve` di terminal terpisah), lalu

```bash
ollama pull qwen3:4b
ollama pull bge-m3
```

### 3. Install dependency

Linux atau macOS

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows PowerShell

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 4. Cek koneksi

```bash
python src/llm.py
```

Jika berhasil, akan muncul `[OK]` untuk kedua model, satu jawaban JSON dari Qwen, dan `Embedding: 1024 dimensi`.

## Penggunaan

Jalankan semua perintah dari root repository.

### Build korpus

`data/chunks.jsonl` sudah tersedia. Untuk membangun ulang dari `data/sumber/`

```bash
python src/korpus.py
```

### Bertanya lewat CLI

```bash
# RAG lengkap
python src/ask.py "Apakah villager_andi termasuk EliteBookTrader?"

# Qwen tanpa retrieval
python src/ask.py "Apakah villager_andi termasuk EliteBookTrader?" --tanpa-retrieval

# RAG dengan chunk tertentu dibuang sebelum retrieval
python src/ask.py "Apakah villager_andi termasuk EliteBookTrader?" --kecualikan S6_c02 S5_c12
```

Run pertama akan lebih lama karena embedding seluruh chunk dihitung dulu lalu di-cache di folder `indeks/`.

Contoh output

```json
{
  "pertanyaan": "Apakah villager_andi tergolong LibrarianWorker atau pekerja pustakawan?",
  "jawaban": "Ya, villager_andi tergolong LibrarianWorker karena memiliki profesi LibrarianProfession.",
  "abstain": false,
  "sitasi": ["S6_c02", "S5_c05"],
  "langkah_penalaran": [
    {
      "klaim": "villager_andi memiliki profesi LibrarianProfession.",
      "sitasi": ["S6_c02"],
      "aturan": null
    },
    {
      "klaim": "Berdasarkan R5, villager yang memiliki profesi LibrarianProfession diklasifikasikan sebagai LibrarianWorker.",
      "sitasi": ["S5_c05"],
      "aturan": "R5"
    }
  ],
  "chunk_terambil": [
    "S6_c02",
    "S5_c05",
    "S5_c10",
    "S4_c02",
    "S5_c06",
    "S5_c12",
    "S5_c02",
    "S5_c01"
  ]
}
```

| Field               | Isi                                                                                      |
| ------------------- | ---------------------------------------------------------------------------------------- |
| `jawaban`           | Jawaban akhir, atau alasan penolakan kalau abstain                                       |
| `abstain`           | `true` kalau bukti di korpus tidak cukup                                                 |
| `sitasi`            | ID chunk yang mendukung jawaban                                                          |
| `langkah_penalaran` | Reasoning chain. Tiap langkah punya klaim, citation sendiri, dan ID aturan kalau relevan |
| `chunk_terambil`    | Semua chunk hasil retrieval                                                              |

Mode `--tanpa-retrieval` hanya mengeluarkan `pertanyaan` dan `jawaban`. Kalau format output tidak valid, peringatan akan muncul di stderr.

### Chat UI

```bash
python src/ui.py
```

Browser akan terbuka di `http://127.0.0.1:8501`. UI menampilkan jawaban, reasoning chain, dan citation yang bisa diklik untuk membuka isi chunk. Mode tanpa retrieval dan exclude chunk juga tersedia.

### Verifikasi dengan Prolog

Jawaban klasifikasi dari RAG bisa dicek ulang terhadap knowledge base Prolog Milestone 1 (`data/prolog/`). Hasilnya `konsisten`, `bertentangan`, `abstain`, atau `tidak_dapat_dinilai`.

```bash
python src/ask.py "Apakah villager_andi termasuk EliteBookTrader?" | python src/verifikasi.py
```

Pertanyaan yang bisa diverifikasi adalah yang terdaftar di `eval/kueri_prolog.json`.

### Uji retrieval

```bash
python src/uji_retrieval.py --k 8
python src/uji_retrieval.py --tanpa graf ontologi --rinci
```

`--tanpa` mematikan komponen retrieval tertentu (`semantik`, `leksikal`, `graf`, `ontologi`) untuk ablation.

## Evaluasi

Bank pertanyaan ada di `eval/pertanyaan.json`, berisi 24 pertanyaan dalam lima kategori.

| Jenis          | Jumlah | Keterangan                                    |
| -------------- | ------ | --------------------------------------------- |
| `cq`           | 11     | Seluruh competency question                   |
| `parafrase`    | 4      | CQ dengan susunan kata berbeda                |
| `twist`        | 3      | Bergantung pada house rules                   |
| `tak_terjawab` | 3      | Jawabannya tidak ada di korpus, harus abstain |
| `multi_sumber` | 3      | Butuh informasi dari beberapa chunk           |

### Menjalankan eksperimen

Set `PYTHONHASHSEED=0` dulu supaya urutan proses konsisten.

```bash
export PYTHONHASHSEED=0          # PowerShell: $env:PYTHONHASHSEED = "0"

python src/evaluasi.py --sistem prolog
python src/evaluasi.py --sistem tanpa_retrieval
python src/evaluasi.py --sistem rag
python src/evaluasi.py --faithfulness Q01 Q02 Q04 Q05
python src/ringkasan_evaluasi.py
```

- `--sistem prolog` hanya menjalankan pertanyaan `cq` dan `parafrase` melalui query `classify/2`.
- `--faithfulness` menjalankan ulang pertanyaan dengan semua chunk yang dicite dibuang. Hanya berlaku untuk jawaban RAG yang sudah dinilai benar. Tambahkan `--pilot` untuk menjalankannya sebelum penilaian manual.
- `--id Q01 Q07` membatasi run ke ID tertentu, dan `--ulang` memaksa run ulang. Tanpa `--ulang`, run berikutnya melanjutkan dari checkpoint.
- `ringkasan_evaluasi.py` mencetak tabel akurasi per jenis untuk ketiga sistem, jumlah error per kategori, dan hasil faithfulness.

### Hasil

Semua output tersimpan di `eval/hasil_evaluasi.json`, termasuk penilaian manual.

| Field                                                | Isi                                                                                           |
| ---------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| `benar_prolog`, `benar_rag`, `benar_tanpa_retrieval` | Penilaian manual benar atau salah                                                             |
| `kategori_kesalahan`                                 | `retrieval gagal`, `konteks diabaikan`, `penalaran salah`, `halusinasi`, atau `gagal abstain` |
| `verifikasi`                                         | Hasil pengecekan jawaban RAG terhadap Prolog                                                  |
| `faithfulness.putusan`                               | `berubah`, `abstain`, atau `tetap_benar` setelah chunk yang dicite dibuang                    |

## Struktur Repository

```
src/
  config.py               konfigurasi model, path, dan top-k
  llm.py                  koneksi Ollama, chat() dan embed()
  korpus.py               parsing dokumen dan chunking
  ontologi.py             parsing ontologi OWL dan query expansion
  graf.py                 knowledge graph dari ontologi dan chunk
  retrieval.py            hybrid retrieval dan RRF
  rag.py                  ambil_chunk, prompt, buat_jawaban, validasi output
  format_keluaran.py      validasi format output
  ask.py                  CLI
  ui.py                   chat UI berbasis browser
  verifikasi.py           verifikasi jawaban dengan Prolog
  evaluasi.py             runner eksperimen
  ringkasan_evaluasi.py   ringkasan hasil evaluasi
  uji_retrieval.py        evaluasi dan ablation retrieval
data/
  sumber/                 dokumen sumber S1 sampai S6
  chunks.jsonl            korpus hasil chunking
  K03_M1P1_ontologi.owl   ontologi Milestone 1
  prolog/                 knowledge base Prolog Milestone 1
eval/
  pertanyaan.json         bank pertanyaan evaluasi
  hasil_evaluasi.json     output semua sistem dan penilaian manual
  kueri_prolog.json       mapping pertanyaan ke query Prolog
doc/                      laporan
assets/                   gambar untuk UI
```
