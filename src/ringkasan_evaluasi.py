"""Rekap keluaran dan keputusan manual kelompok."""
import argparse
from collections import Counter
import json
from pathlib import Path

import config
from evaluasi import KOLOM_WAJIB, simpan

SISTEM = ("prolog", "tanpa_retrieval", "rag")
JENIS = ("cq", "parafrase", "twist", "tak_terjawab", "multi_sumber")
KATEGORI = ("retrieval gagal", "konteks diabaikan", "penalaran salah", "halusinasi", "gagal abstain")
BIDANG_REVIEW = {
    "benar_prolog": "prolog",
    "benar_tanpa_retrieval": "tanpa_retrieval",
    "benar_rag": "rag",
    "kategori_kesalahan": "rag",
    "catatan": "rag",
}


def gabung(hasil, berkas_review):
    indeks = {q["id"]: q for q in hasil}
    for path in berkas_review:
        for review in json.loads(path.read_text(encoding="utf-8")):
            tujuan = indeks[review["id"]]
            if any(tujuan[k] != review.get(k) for k in KOLOM_WAJIB):
                raise ValueError(f"Bank pertanyaan berbeda untuk {tujuan['id']} di {path}")
            for bidang, bukti in BIDANG_REVIEW.items():
                putusan = review.get(bidang)
                if putusan is not None:
                    if tujuan[bukti] is None or tujuan[bukti] != review.get(bukti):
                        raise ValueError(f"Keluaran {bukti} berbeda untuk {tujuan['id']} di {path}")
                    salin_putusan(tujuan, bidang, putusan, review["id"])
            ablasi = review.get("faithfulness") or {}
            for bidang in ("putusan", "catatan"):
                if ablasi.get(bidang) is None:
                    continue
                bukti_ablasi = tujuan.get("faithfulness")
                if (not bukti_ablasi or tujuan["rag"] != review.get("rag")
                        or any(bukti_ablasi[k] != ablasi.get(k) for k in ("rag", "kecualikan"))):
                    raise ValueError(f"Keluaran ablasi berbeda untuk {tujuan['id']} di {path}")
                salin_putusan(bukti_ablasi, bidang, ablasi[bidang], review["id"])
    simpan(indeks)


def salin_putusan(tujuan, bidang, putusan, identitas):
    if bidang.startswith("benar_") and type(putusan) is not bool:
        raise ValueError(f"Penilaian harus berupa boolean untuk {identitas}, kolom {bidang}")
    if bidang == "kategori_kesalahan" and putusan not in KATEGORI:
        raise ValueError(f"Kategori kesalahan belum valid untuk {identitas}")
    if bidang == "putusan" and putusan not in {"berubah", "abstain", "tetap_benar"}:
        raise ValueError(f"Putusan ablasi belum valid untuk {identitas}")
    if tujuan.get(bidang) not in (None, putusan):
        raise ValueError(f"Penilaian berbeda untuk {identitas}, kolom {bidang}")
    tujuan[bidang] = putusan


def main():
    parser = argparse.ArgumentParser(description="Rekap dan penggabungan penilaian manual")
    parser.add_argument("--gabung", nargs="+", type=Path, metavar="BERKAS_REVIEW")
    args = parser.parse_args()
    hasil = json.loads(config.PATH_HASIL.read_text(encoding="utf-8"))
    if args.gabung:
        try:
            gabung(hasil, args.gabung)
        except (OSError, ValueError, KeyError) as e:
            parser.error(str(e))
    print("| Jenis | Jumlah | Prolog | Qwen tanpa retrieval | RAG |")
    print("| --- | --- | --- | --- | --- |")
    for jenis in JENIS:
        kelompok = [q for q in hasil if q["jenis"] == jenis]
        sel = []
        for sistem in SISTEM:
            if sistem == "prolog" and jenis not in {"cq", "parafrase"}:
                sel.append("Tidak diuji")
                continue
            nilai = Counter(q.get(f"benar_{sistem}") for q in kelompok if q.get(sistem) is not None)
            benar, dinilai = nilai[True], nilai[True] + nilai[False]
            sel.append(f"{benar}/{dinilai} ({sum(nilai.values())}/{len(kelompok)} keluaran)" if dinilai
                       else f"Belum dinilai ({sum(nilai.values())}/{len(kelompok)} keluaran)")
        print("| " + " | ".join([jenis, str(len(kelompok)), *sel]) + " |")

    salah = [q for q in hasil if q.get("benar_rag") is False]
    dinilai_rag = sum(type(q.get("benar_rag")) is bool for q in hasil if q.get("rag") is not None)
    print(f"\nPenilaian RAG: {dinilai_rag}/{sum(q.get('rag') is not None for q in hasil)} keluaran; "
          f"{len(salah)} jawaban salah tercatat")
    for kategori in KATEGORI:
        kasus = [q for q in salah if q.get("kategori_kesalahan") == kategori]
        contoh = f" ({kasus[0]['id']}: {kasus[0].get('catatan') or 'catatan kosong'})" if kasus else ""
        print(f"- {kategori}: {len(kasus)}{contoh}")
    print(f"- kategori belum valid/diisi: {sum(q.get('kategori_kesalahan') not in KATEGORI for q in salah)}")

    semua_ablasi = [q for q in hasil if q.get("faithfulness")]
    ablasi = [q["faithfulness"] for q in semua_ablasi if q.get("benar_rag") is True]
    putusan = Counter(a.get("putusan") for a in ablasi)
    mendukung = putusan["berubah"] + putusan["abstain"]
    dinilai = mendukung + putusan["tetap_benar"]
    print(f"\nFaithfulness: {len(semua_ablasi)} ablasi tersimpan, "
          f"{len(ablasi)} jawaban awal dikonfirmasi benar, {dinilai} putusan manual")
    if dinilai:
        print(f"Ablasi mengubah jawaban atau memicu abstain: {mendukung}/{dinilai} ({mendukung/dinilai:.1%})")


if __name__ == "__main__":
    main()
