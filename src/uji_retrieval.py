import argparse
import json

import config
import korpus
import retrieval
from evaluasi import muat_pertanyaan

KOMPONEN = ("semantik", "leksikal", "graf", "ontologi")


# cek aturan dan sumber yang harusnya ikut terambil
def nilai(q, terambil):
    aturan_ada = set().union(*(retrieval.aturan_utama(c) for c in terambil)) if terambil else set()
    sumber_ada = {c["sumber"] for c in terambil}
    aturan = q["aturan_terkait"]
    sumber = q["sumber_terkait"]
    return {
        "aturan_hilang": [r for r in aturan if r not in aturan_ada],
        "sumber_hilang": [s for s in sumber if s not in sumber_ada],
        "recall_aturan": sum(r in aturan_ada for r in aturan) / len(aturan) if aturan else None,
        "recall_sumber": sum(s in sumber_ada for s in sumber) / len(sumber) if sumber else None,
    }


def rata(daftar):
    daftar = [x for x in daftar if x is not None]
    return sum(daftar) / len(daftar) if daftar else float("nan")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=config.JUMLAH_CHUNK)
    parser.add_argument("--id", nargs="*", default=[])
    parser.add_argument("--tanpa", nargs="*", default=[], choices=KOMPONEN)
    parser.add_argument("--rinci", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    chunks = korpus.muat_chunk()
    daftar = [q for q in muat_pertanyaan() if not args.id or q["id"] in args.id]
    bobot = {n: (0.0 if n in args.tanpa else retrieval.BOBOT_FUSI[n]) for n in KOMPONEN}

    hasil = []
    for q in daftar:
        terambil, perluasan = retrieval.cari(q["pertanyaan"], chunks, args.k, rincian=True, bobot_fusi=bobot)
        hasil.append({"id": q["id"], "jenis": q["jenis"], "chunk_terambil": [c["id"] for c in terambil],
                      **nilai(q, terambil), "_terambil": terambil, "_perluasan": perluasan})

    if args.json:
        print(json.dumps([{k: v for k, v in h.items() if not k.startswith("_")} for h in hasil],
                         ensure_ascii=False, indent=2))
        return

    for h in hasil:
        hilang = h["aturan_hilang"] + h["sumber_hilang"]
        print(f"{h['id']} {'kurang' if hilang else 'ok'} {' '.join(h['chunk_terambil'])}")
        if hilang:
            print(f"  hilang {' '.join(hilang)}")
        if args.rinci:
            konsep = sorted(h["_perluasan"]["konsep"].items(), key=lambda x: -x[1])[:8]
            print(f"  konsep {' '.join(f'{n}:{b:.2f}' for n, b in konsep)}")
            for c in h["_terambil"]:
                print(f"  {c['id']:<8} {c['skor']:.4f} {c['kemiripan']:.3f} {c['peringkat']} {retrieval.judul_chunk(c)}")

    dinilai = [h for h in hasil if h["jenis"] != "tak_terjawab"]
    lengkap = sum(1 for h in dinilai if not h["aturan_hilang"] and not h["sumber_hilang"])
    aktif = ",".join(n for n in KOMPONEN if bobot[n] > 0)
    print(f"\nk={args.k} komponen={aktif}")
    print(f"recall aturan {rata([h['recall_aturan'] for h in dinilai]):.3f}")
    print(f"recall sumber {rata([h['recall_sumber'] for h in dinilai]):.3f}")
    print(f"lengkap {lengkap}/{len(dinilai)}")


if __name__ == "__main__":
    main()
