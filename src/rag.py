import json
import re

import config
import llm
import retrieval

POLA_ATURAN = re.compile(r"\bR\d+\b")

SYSTEM_PROMPT = """Anda adalah asisten penalaran berbasis pengetahuan yang ketat.
Jawab pertanyaan HANYA berdasarkan fakta dan aturan yang tertulis eksplisit di dalam KONTEKS CHUNK.

ATURAN WAJIB:
1. Dilarang memakai pengetahuan luar, asumsi, atau menebak fakta yang tidak tertulis di KONTEKS CHUNK.
2. Perhatikan syarat lengkap, pengecualian, negasi, status daftar lengkap, dan hitungan aritmetika dengan cermat.
3. Jika bukti di KONTEKS CHUNK tidak cukup atau tidak relevan untuk menjawab secara pasti, setel "abstain": true, "sitasi": [], "langkah_penalaran": [], dan tulis alasan penolakan singkat di "jawaban".
4. Setiap elemen dalam "sitasi" HARUS persis berasal dari DAFTAR ID CHUNK TERSEDIA.
5. Setiap langkah di "langkah_penalaran" wajib berisi:
   - "klaim": satu langkah fakta atau deduksi singkat.
   - "sitasi": daftar ID chunk pendukung langkah tersebut (wajib subset dari "sitasi" utama).
   - "aturan": satu ID aturan berformat "R<angka>" (contoh: "R5", "R16") jika menerapkan aturan, atau null jika hanya fakta.
6. Kembalikan HANYA objek JSON valid dengan urutan kunci: "langkah_penalaran", "abstain", "sitasi", "jawaban".

UNTUK PERTANYAAN KLASIFIKASI:
- Tentukan individu yang ditanyakan. Sebut namanya di setiap langkah tentang individu tersebut. Pakai fakta tentang individu lain hanya jika ada relasi eksplisit yang mendukung kesimpulan tentang individu yang ditanyakan.
- Untuk aturan dengan beberapa prasyarat yang dihubungkan dengan "dan", periksa satu per satu. Terapkan aturan hanya jika setiap prasyarat terbukti untuk individu yang sama. Fakta yang tidak tercatat tetap belum terbukti.
- Jika pertanyaan menanyakan apakah satu fakta saja cukup, jawab "Tidak" dengan "abstain": false jika aturan menunjukkan bahwa fakta itu tidak cukup. Sebutkan syarat yang sudah terbukti dan yang belum terbukti. Gunakan abstain jika aturan yang menentukan syaratnya tidak tersedia atau jika klasifikasi akhirnya ditanya tetapi tidak bisa ditentukan.

CONTOH 1 (Bukti cukup):
Pertanyaan: Apakah resep A dengan skor 95 dan 40 yang diperbaiki Mama bisa mendapat Emas?
Konteks: [S1_c04] Skor 90 ke atas mendapat Emas. [S3_c01] R9: Resep dengan langkah yang diperbaiki Mama paling tinggi mendapat Perunggu.
Keluaran:
{
  "langkah_penalaran": [
    {"klaim": "Resep A memiliki langkah yang diperbaiki Mama.", "sitasi": ["S1_c04"], "aturan": null},
    {"klaim": "Berdasarkan R9, resep dengan langkah yang diperbaiki Mama paling tinggi mendapat Perunggu.", "sitasi": ["S3_c01"], "aturan": "R9"}
  ],
  "abstain": false,
  "sitasi": ["S1_c04", "S3_c01"],
  "jawaban": "Tidak, resep A paling tinggi mendapat Perunggu karena ada langkah yang diperbaiki Mama."
}

CONTOH 2 (Bukti tidak cukup):
Pertanyaan: Berapa harga bahan untuk membuat resep A?
Konteks: [S1_c04] Skor 90 ke atas mendapat Emas.
Keluaran:
{
  "langkah_penalaran": [],
  "abstain": true,
  "sitasi": [],
  "jawaban": "Korpus yang terambil tidak memuat informasi mengenai harga bahan."
}

CONTOH 3 (Syarat berbeda untuk tiap individu):
Pertanyaan: Apakah resep B mendapat lencana hanya karena skornya 95?
Konteks: [S1_c01] Resep B mendapat skor 95. Status hiasan resep B tidak tercatat.
[S1_c02] Resep A memiliki hiasan lengkap.
[S2_c01] R8: Lencana diberikan untuk resep yang skornya minimal 90 dan hiasannya lengkap.
Keluaran:
{
  "langkah_penalaran": [
    {"klaim": "Resep B memiliki skor 95, tetapi status hiasan resep B tidak tercatat.", "sitasi": ["S1_c01"], "aturan": null},
    {"klaim": "Resep B memenuhi batas skor R8, tetapi prasyarat hiasan lengkap belum terbukti untuk resep B.", "sitasi": ["S1_c01", "S2_c01"], "aturan": "R8"}
  ],
  "abstain": false,
  "sitasi": ["S1_c01", "S2_c01"],
  "jawaban": "Tidak, skor 95 saja belum cukup. Resep B juga harus memiliki hiasan lengkap."
}"""


def ambil_chunk(pertanyaan, chunks, k=config.JUMLAH_CHUNK):
    """
    Pilih chunk yang paling relevan dengan pertanyaan.

    Masukan
        pertanyaan  teks pertanyaan pengguna
        chunks      list chunk yang boleh diambil. Chunk yang dikecualikan
                    dengan opsi --kecualikan sudah dibuang sebelum fungsi ini dipanggil
        k           jumlah chunk yang diambil

    Keluaran berupa list chunk terurut dari yang paling relevan.
    Metode retrieval ditentukan oleh kelompok.
    """
    # tiap chunk dapat kolom skor dan kemiripan, bisa dipakai buat abstain
    return retrieval.cari(pertanyaan, chunks, k)

# helper funcs for buat_jawaban()
def _format_konteks(chunk_terambil):
    bagian = []
    for c in chunk_terambil:
        bagian.append(f"=== CHUNK {c['id']} ===\n{c['teks']}")
    return "\n\n".join(bagian)


def _ekstrak_json(teks):
    teks = teks.strip()
    try:
        return json.loads(teks)
    except json.JSONDecodeError:
        awal = teks.find("{")
        akhir = teks.rfind("}")
        if awal != -1 and akhir != -1 and akhir > awal:
            try:
                return json.loads(teks[awal : akhir + 1])
            except json.JSONDecodeError:
                pass
    return None


def _ekstrak_id_aturan(nilai, aturan_valid):
    if not isinstance(nilai, str):
        return None
    cocok = POLA_ATURAN.search(nilai.upper())
    if not cocok:
        return None
    kode = cocok.group(0)
    if aturan_valid and kode not in aturan_valid:
        return None
    return kode


def _normalisasi_keluaran(data, chunk_terambil):
    if not isinstance(data, dict):
        return {
            "jawaban": "Sistem gagal memproses format jawaban dari model.",
            "abstain": True,
            "sitasi": [],
            "langkah_penalaran": [],
        }

    id_valid = {c["id"] for c in chunk_terambil}
    aturan_valid = set()
    for c in chunk_terambil:
        aturan_valid.update(POLA_ATURAN.findall(c["teks"].upper()))

    abstain = bool(data.get("abstain", False))
    jawaban = str(data.get("jawaban") or "").strip()

    if abstain:
        return {
            "jawaban": jawaban or "Bukti pada korpus tidak mencukupi untuk menjawab pertanyaan ini.",
            "abstain": True,
            "sitasi": [],
            "langkah_penalaran": [],
        }

    sitasi = []
    for s in data.get("sitasi") or []:
        if isinstance(s, str):
            sid = s.strip()
            if sid in id_valid and sid not in sitasi:
                sitasi.append(sid)

    langkah_bersih = []
    for item in data.get("langkah_penalaran") or []:
        if not isinstance(item, dict):
            continue
        klaim = str(item.get("klaim") or "").strip()
        if not klaim:
            continue

        sitasi_langkah = []
        for s in item.get("sitasi") or []:
            if isinstance(s, str):
                sid = s.strip()
                if sid in id_valid:
                    if sid not in sitasi_langkah:
                        sitasi_langkah.append(sid)
                    if sid not in sitasi:
                        sitasi.append(sid)

        aturan = _ekstrak_id_aturan(item.get("aturan"), aturan_valid)
        langkah_bersih.append({
            "klaim": klaim,
            "sitasi": sitasi_langkah,
            "aturan": aturan,
        })

    if not sitasi or not jawaban:
        return {
            "jawaban": "Bukti valid yang terambil tidak mencukupi untuk menjawab pertanyaan ini secara pasti.",
            "abstain": True,
            "sitasi": [],
            "langkah_penalaran": [],
        }

    return {
        "jawaban": jawaban,
        "abstain": False,
        "sitasi": sitasi,
        "langkah_penalaran": langkah_bersih,
    }


def buat_jawaban(pertanyaan, chunk_terambil):
    """
    Hasilkan jawaban dan explanation dari chunk yang terambil.

    Keluaran berupa dict dengan kolom berikut.
        jawaban             teks jawaban, atau alasan penolakan jika abstain
        abstain             True jika bukti di chunk tidak cukup
        sitasi              list ID chunk yang mendukung jawaban
        langkah_penalaran   list dict berisi "klaim", "sitasi", dan "aturan"

    Prompt dan cara memastikan sitasi serta ID aturan valid ditentukan oleh kelompok.
    """
    if not chunk_terambil:
            return {
                "jawaban": "Tidak ada chunk relevan yang tersedia di korpus untuk menjawab pertanyaan ini.",
                "abstain": True,
                "sitasi": [],
                "langkah_penalaran": [],
            }

    daftar_id = ", ".join(c["id"] for c in chunk_terambil)
    konteks = _format_konteks(chunk_terambil)
    user_prompt = (
        f"DAFTAR ID CHUNK TERSEDIA: [{daftar_id}]\n\n"
        f"KONTEKS CHUNK:\n{konteks}\n\n"
        f"PERTANYAAN:\n{pertanyaan}\n\n"
        "Untuk klasifikasi, periksa apakah chunk yang disitasi benar-benar mencatat "
        "setiap prasyarat untuk individu yang ditanyakan. Pertahankan fakta yang "
        "dinyatakan tidak tercatat sebagai belum terbukti. Jawab dalam format JSON sesuai instruksi."
    )

    respons_mentah = llm.chat(SYSTEM_PROMPT, user_prompt, format_json=True)
    data = _ekstrak_json(respons_mentah)
    return _normalisasi_keluaran(data, chunk_terambil)


def jawab_tanpa_retrieval(pertanyaan):
    skema = {
        "type": "object",
        "properties": {"jawaban": {"type": "string"}},
        "required": ["jawaban"],
        "additionalProperties": False,
    }
    respons = llm.chat(
        "Jawab pertanyaan dengan singkat dan jelas dalam bahasa Indonesia. "
        "Keluarkan objek JSON dengan satu kolom jawaban.",
        pertanyaan,
        format_json=skema,
    )
    data = _ekstrak_json(respons)
    if not isinstance(data, dict) or not isinstance(data.get("jawaban"), str) or not data["jawaban"].strip():
        raise llm.OllamaError("Qwen tanpa retrieval tidak menghasilkan jawaban yang valid.")
    return data["jawaban"].strip()
