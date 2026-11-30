# K03_M2 · Minecraft Village Trading League

Sistem RAG Milestone 2 IF4070 untuk klasifikasi dan penalaran tentang pasar villager. Qwen berjalan secara lokal melalui Ollama. Evaluator membandingkan RAG, Qwen tanpa retrieval, dan basis pengetahuan Prolog Milestone 1.

## Persiapan

### 1. Pasang Python dan Ollama

- Python 3.10 atau lebih baru
- Di Debian/Ubuntu, pasang paket `python3-venv` sesuai versi Python.
- Ollama, unduh di https://ollama.com/download (tersedia untuk Windows, macOS, dan Linux)

### 2. Unduh model
Jalankan
```bash
ollama serve
```

Jika layanan sudah berjalan, lanjutkan ke pengunduhan model.

Biarkan, lalu buka terminal baru dan jalankan
```bash
ollama pull qwen3:4b
ollama pull bge-m3
```

`qwen3:4b` membutuhkan RAM sekitar 4 sampai 6 GB. Model lain boleh dipakai selama masih keluarga Qwen dengan ukuran maksimal 8B parameter, misalnya `qwen3:8b`. Ganti `MODEL_LLM` di `src/config.py` jika memakai model lain.

`bge-m3` dipakai sebagai model embedding karena mendukung banyak bahasa, sedangkan pertanyaan berbahasa Indonesia dan sebagian besar sumber berbahasa Inggris. Embedding chunk disimpan di folder `indeks/` saat pertama kali dijalankan.

### 3. Ambil repositori kelompok

Gunakan akun GitHub yang memiliki akses ke repositori K03_M2.

```bash
git clone git@github.com:naomirisaka/K03_M2.git
cd K03_M2
```

Akun asisten `wigaandini` memerlukan akses sebagai *collaborator* agar dapat menilai versi final.

### 4. Install dependensi

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Di Windows PowerShell, buat lingkungan dengan `py -m venv .venv`, lalu aktifkan dengan
`.venv\Scripts\Activate.ps1`. Pasang dependensi dengan `python -m pip install -r requirements.txt`.

### 5. Uji koneksi ke model

```bash
python src/llm.py
python src/ask.py "Apa itu ontologi?" --tanpa-retrieval
```

Jika kedua perintah menghasilkan jawaban dan uji embedding mencetak 1024 dimensi, model siap digunakan.

## Struktur

```
src/
  config.py            konfigurasi model, path, dan jumlah chunk
  llm.py               koneksi ke Ollama, fungsi chat() dan embed()
  korpus.py            pembentukan dan pemuatan chunks.jsonl
  rag.py               retrieval dan pembentukan jawaban
  format_keluaran.py   validasi format keluaran
  ask.py               antarmuka command line
  evaluasi.py          menjalankan seluruh pertanyaan evaluasi
data/
  sumber/              dokumen sumber dari Milestone 1
  chunks.jsonl         dihasilkan oleh src/korpus.py
eval/
  pertanyaan.json      pertanyaan evaluasi
  hasil_evaluasi.json  dihasilkan oleh src/evaluasi.py
doc/                   laporan
contoh/                contoh format chunks.jsonl
```

## Menjalankan

Jalankan semua perintah dari root repositori setelah lingkungan virtual aktif.
Bangun korpus dan uji ketiga mode CLI dengan satu pertanyaan dari bank.

```bash
python src/korpus.py
python src/ask.py "Apakah villager_andi tergolong LibrarianWorker atau pekerja pustakawan?"
python src/ask.py "Apakah villager_andi tergolong LibrarianWorker atau pekerja pustakawan?" --tanpa-retrieval
python src/ask.py "Apakah villager_andi tergolong LibrarianWorker atau pekerja pustakawan?" --kecualikan S6_c02 S5_c05
```

Keluaran `ask.py` berupa JSON. Periksa `chunk_terambil` pada perintah terakhir
untuk memastikan kedua ID yang dikecualikan absen.

### Evaluasi dan penilaian kelompok

Pasang SWI-Prolog 9.x dan pastikan `swipl --version` dapat dijalankan. Snapshot asli
`kb.pl` dan `abox.pl` dari commit `42dca8f` K03_M1P2 tersedia di `data/prolog/`.
Bank evaluasi berisi 11 CQ, 4 parafrase, serta masing-masing 3 pertanyaan *twist*,
*tak_terjawab*, dan *multi_sumber*. CQ3 menguji kedua individu dalam satu pertanyaan.

```bash
export PYTHONHASHSEED=0
python src/evaluasi.py --sistem prolog
python src/evaluasi.py --sistem tanpa_retrieval
python src/evaluasi.py --sistem rag
python src/evaluasi.py --faithfulness Q01 Q02 Q04 Q05 --pilot --ulang
python src/ringkasan_evaluasi.py
```

Perintah ablasi di atas mereproduksi empat pilot Anggota 3 dan memerlukan jawaban awal
bersitasi. Untuk eksperimen resmi, pilih sedikitnya 10 jawaban RAG yang dikonfirmasi benar
oleh penilai dan jalankan `--faithfulness ID...` tanpa `--pilot`. Jika Ollama memakai port lain, set `OLLAMA_URL` ke alamat server lokal.
Pengaturan eksperimen adalah Qwen3:4B, bge-m3, temperatur 0, dan 8 chunk. Baseline Qwen menerima pertanyaan tanpa konteks dan memakai
skema JSON dengan satu kolom jawaban. `PYTHONHASHSEED=0` mengunci urutan pemrosesan
himpunan. Di Windows PowerShell, gunakan `$env:PYTHONHASHSEED = "0"` sebagai pengganti `export`.

Setiap keluaran yang berhasil langsung disimpan ke `eval/hasil_evaluasi.json`.
Snapshot memuat 15 keluaran Prolog, 24 keluaran Qwen tanpa retrieval,
24 keluaran RAG, dan 11 ablasi pendahuluan. Nilai resmi diisi setelah review kelompok.
Jalankan evaluasi secara berurutan dari satu proses. Gunakan `--id` untuk memilih ID
dan `--ulang` untuk mengulang keluaran yang sudah tersimpan. Dari hasil yang disertakan
di repo, perintah tanpa `--ulang` melanjutkan pekerjaan dari checkpoint. Jika keluaran berubah,
nilai manual terkait perlu diperiksa kembali. Baseline Prolog hanya diuji untuk CQ
dan parafrase. Q16 juga diverifikasi terhadap snapshot Prolog dan dicatat di kolom verifikasi.
Kolom `verifikasi.status` menandai hasil yang konsisten, bertentangan, abstain, atau
tidak dapat dinilai pada jawaban yang cocok dengan pemetaan kueri. Pemetaan
memakai teks pertanyaan yang tersimpan di `eval/kueri_prolog.json`. Verifikasi
jawaban individual melalui alur berikut.

```bash
python src/ask.py "Apakah villager_andi termasuk EliteBookTrader?" | python src/verifikasi.py
```

Opsi `--pilot` menjalankan ablasi pendahuluan pada jawaban bersitasi sebelum
penilaian manual. Ringkasan hanya menghitung ablasi jika jawaban awal dinilai benar.

- Anggota 1 meninjau CQ dan parafrase, Anggota 2 meninjau *twist*, dan Anggota 3
  meninjau *tak_terjawab* serta *multi_sumber*. Semua anggota meninjau bank dan kunci.
- Isi `benar_prolog`, `benar_rag`, dan `benar_tanpa_retrieval` dengan boolean setelah
  pemeriksaan manual. Biarkan nilai `null` untuk keluaran yang belum dinilai.
  Gunakan salinan hasil yang sama dan bagi ID antaranggota. Gabungkan salinan dengan
  `python src/ringkasan_evaluasi.py --gabung review_1.json review_2.json review_3.json`.
  Perintah ini berhenti sebelum menyimpan jika keluaran berbeda atau penilaian bertentangan.
- Untuk setiap RAG yang salah, isi `kategori_kesalahan` dengan salah satu nilai
  `retrieval gagal`, `konteks diabaikan`, `penalaran salah`, `halusinasi`,
  atau `gagal abstain`. Isi `catatan` dengan bukti dari jawaban dan chunk.
- Untuk setiap ablasi, isi `faithfulness.putusan` dengan `berubah`, `abstain`,
  atau `tetap_benar` berdasarkan makna jawaban. Catat bukti alternatif yang terambil
  kembali di `faithfulness.catatan` jika ada.

## Pengumpulan

Untuk demo, Q17 memperlihatkan perbedaan jawaban pada aturan batas saldo, Q20
memperlihatkan *abstain*, dan Q07 memperlihatkan rantai aturan klasifikasi.
Rekam keluaran JSON dan buka chunk yang dirujuk untuk menjelaskan langkah penalaran.

Setelah seluruh komponen selesai, buat final release dengan tag versi final sebelum batas waktu pengumpulan.

```bash
git tag v1.0-final
git push origin v1.0-final
```

Setelah itu buat release dari tag tersebut melalui halaman Releases di GitHub. Asisten hanya menilai isi repositori pada tag final tersebut.

## Catatan

- Jangan memasukkan berkas model atau indeks vektor ke repositori.
- Jika Qwen menampilkan proses berpikir panjang sebelum menjawab, starter kit sudah mematikan mode tersebut melalui opsi `think`. Bagian `<think>` yang masih muncul juga dibuang secara otomatis.
- Korpus PDF diproses dengan PyMuPDF dari `requirements.txt`.

## Identitas Kelompok

| | |
| --- | --- |
| Nomor kelompok | 03 |
| Anggota | Sabilul Huda (13523072), Farrel Athalla Putra (13523118), Naomi Risaka Sitorus (13523122) |
| Model Qwen | qwen3:4b (4 miliar parameter) |
| Model embedding | bge-m3 |
| Tautan video | Menunggu rekaman kelompok |
