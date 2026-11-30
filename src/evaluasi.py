import argparse
import json
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

import config
from verifikasi import klasifikasi, muat_kueri, verifikasi

JENIS_VALID = {"cq", "parafrase", "twist", "tak_terjawab", "multi_sumber"}
KOLOM_WAJIB = ("id", "jenis", "pertanyaan", "jawaban_benar", "aturan_terkait", "sumber_terkait")


def muat_pertanyaan(path=config.PATH_PERTANYAAN):
    daftar = json.loads(path.read_text(encoding="utf-8"))
    ids = set()
    for q in daftar:
        if any(kolom not in q for kolom in KOLOM_WAJIB):
            raise ValueError(f"Kolom pertanyaan tidak lengkap: {q}")
        if q["jenis"] not in JENIS_VALID or q["id"] in ids:
            raise ValueError(f"Jenis tidak valid atau ID duplikat: {q}")
        ids.add(q["id"])
    return daftar


def simpan(hasil):
    path = config.PATH_HASIL
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        json.dump(list(hasil.values()), file, ensure_ascii=False, indent=2)
        file.write("\n")
    Path(file.name).replace(path)


def periksa_klasifikasi(baris, pemetaan):
    if baris["rag"] is None or not pemetaan or pemetaan["pertanyaan"] != baris["pertanyaan"]:
        return False
    prolog = baris["prolog"] or klasifikasi(pemetaan)
    pemeriksaan = verifikasi(baris["rag"], prolog)
    if baris["prolog"] is None:
        pemeriksaan["prolog"] = prolog
    if baris["verifikasi"] == pemeriksaan:
        return False
    baris["verifikasi"] = pemeriksaan
    return True


def main():
    parser = argparse.ArgumentParser(description="Eksperimen tiga sistem dan ablasi sitasi")
    parser.add_argument("--sistem", nargs="+", choices=["prolog", "rag", "tanpa_retrieval"],
                        default=["prolog", "rag", "tanpa_retrieval"])
    parser.add_argument("--id", nargs="+", help="Batasi ke ID pertanyaan tertentu")
    parser.add_argument("--ulang", action="store_true", help="Ulangi keluaran sistem yang dipilih")
    parser.add_argument("--faithfulness", nargs="+", metavar="ID",
                        help="Ablasi semua sitasi pada jawaban RAG yang sudah dinilai benar")
    parser.add_argument("--pilot", action="store_true",
                        help="Izinkan ablasi pendahuluan sebelum penilaian manual")
    args = parser.parse_args()
    if args.pilot and not args.faithfulness:
        parser.error("--pilot memerlukan --faithfulness")
    daftar = muat_pertanyaan()
    kueri = muat_kueri()
    ids = {q["id"] for q in daftar}
    pilihan = set(args.faithfulness or args.id or ids)
    if pilihan - ids:
        parser.error(f"ID tidak dikenal: {sorted(pilihan - ids)}")
    lama = {}
    if config.PATH_HASIL.exists():
        lama = {h["id"]: h for h in json.loads(config.PATH_HASIL.read_text(encoding="utf-8"))}
    hasil = {}
    for q in daftar:
        baris = lama.get(q["id"], {})
        hasil[q["id"]] = {
            **(baris if all(baris.get(k) == v for k, v in q.items()) else {}),
            **q,
        }
        for sistem in ("prolog", "rag", "tanpa_retrieval"):
            hasil[q["id"]].setdefault(sistem, None)
            hasil[q["id"]].setdefault(f"benar_{sistem}", None)
        for kolom in ("peringatan_rag", "kategori_kesalahan", "catatan", "verifikasi", "faithfulness"):
            hasil[q["id"]].setdefault(kolom, None)
    if args.faithfulness or {"rag", "tanpa_retrieval"} & set(args.sistem):
        from ask import jalankan
    chunks = None
    if args.faithfulness or "rag" in args.sistem:
        import korpus
        chunks = korpus.muat_chunk()

    for q in daftar:
        identitas = q["id"]
        if identitas not in pilihan:
            continue
        baris = hasil[identitas]
        print(f"Menjalankan {identitas}", file=sys.stderr)
        if args.faithfulness:
            if baris["faithfulness"] is not None and not args.ulang:
                continue
            rag = baris["rag"]
            if (not rag or rag["abstain"] or not rag["sitasi"] or baris["benar_rag"] is False
                    or (baris["benar_rag"] is not True and not args.pilot)):
                parser.error(f"{identitas} memerlukan jawaban RAG benar bersitasi")
            sitasi = list(dict.fromkeys(rag["sitasi"]))
            keluaran, peringatan = jalankan(q["pertanyaan"], kecualikan=sitasi, chunks=chunks)
            ablasi = {"kecualikan": sitasi, "rag": keluaran, "peringatan_rag": peringatan}
            sebelumnya = baris["faithfulness"] or {}
            if any(sebelumnya.get(k) != v for k, v in ablasi.items()):
                baris["faithfulness"] = {**ablasi, "putusan": None, "catatan": None}
            simpan(hasil)
            continue

        for sistem in args.sistem:
            if sistem == "prolog" and q["jenis"] not in {"cq", "parafrase"}:
                continue
            if baris[sistem] is not None and not args.ulang:
                continue
            if sistem == "prolog":
                pemetaan = kueri.get(identitas)
                if not pemetaan or pemetaan["pertanyaan"] != q["pertanyaan"]:
                    raise ValueError(f"Pemetaan Prolog perlu ditinjau untuk {identitas}")
                keluaran = klasifikasi(pemetaan)
            elif sistem == "rag":
                keluaran, baris["peringatan_rag"] = jalankan(q["pertanyaan"], chunks=chunks)
            else:
                keluaran, _ = jalankan(q["pertanyaan"], tanpa_retrieval=True)
                keluaran = keluaran["jawaban"]
            if baris[sistem] != keluaran:
                baris[sistem] = keluaran
                baris[f"benar_{sistem}"] = None
                if sistem == "rag":
                    for kolom in ("kategori_kesalahan", "catatan", "faithfulness"):
                        baris[kolom] = None
            if sistem in {"rag", "prolog"}:
                periksa_klasifikasi(baris, kueri.get(identitas))
            simpan(hasil)
        if baris["verifikasi"] is None and periksa_klasifikasi(baris, kueri.get(identitas)):
            simpan(hasil)


if __name__ == "__main__":
    main()
