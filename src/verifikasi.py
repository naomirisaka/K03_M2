"""Verifikasi klasifikasi terhadap snapshot Milestone 1."""
import argparse
import json
import re
import subprocess
import sys

import config

ATOM = re.compile(r"[a-z][a-z0-9_]*")
POLARITAS = re.compile(r"^(ya|tidak|benar|salah)\b(?!\s+(?:hanya|cuma|selalu)\b)", re.I)
VILLAGER = re.compile(r"\bvillager_[a-z0-9_]+\b", re.I)


def muat_kueri():
    return json.loads((config.ROOT / "eval" / "kueri_prolog.json").read_text(encoding="utf-8"))


def klasifikasi(kueri):
    individu, kelas = kueri["individu"], kueri["kelas"]
    for atom in (kelas,) if individu is None else (individu, kelas):
        if not isinstance(atom, str) or not ATOM.fullmatch(atom):
            raise ValueError(f"Atom Prolog tidak valid: {atom!r}")
    if individu is None:
        kueri_prolog = f"classify(I,{kelas})"
        tujuan = f"findall(I,{kueri_prolog},L),sort(L,S),maplist(writeln,S)"
    else:
        kueri_prolog = f"classify({individu},{kelas})"
        tujuan = f"({kueri_prolog}->writeln(true);writeln(false))"
    folder = config.ROOT / "data" / "prolog"
    proses = subprocess.run(
        ["swipl", "-q", "-g", f"consult(['kb.pl','abox.pl']),({tujuan})", "-t", "halt"],
        cwd=folder, capture_output=True, text=True, timeout=15, check=True,
    )
    if "ERROR:" in proses.stderr:
        raise RuntimeError(proses.stderr.strip())
    baris = proses.stdout.splitlines()
    if individu is not None:
        if baris not in (["true"], ["false"]):
            raise ValueError(f"Keluaran Prolog tidak valid: {baris}")
        hasil = baris == ["true"]
    else:
        hasil = baris
    return {"kueri": kueri_prolog, "jawaban": hasil}


def verifikasi(rag, prolog):
    if rag["abstain"]:
        return {"status": "abstain", "klaim_rag": None}
    teks = rag["jawaban"].strip()
    hasil_prolog = prolog["jawaban"]
    klaim = None
    if isinstance(hasil_prolog, bool):
        awal = POLARITAS.match(teks)
        if awal:
            klaim = awal[1].lower() in {"ya", "benar"}
    else:
        # Batasi ke daftar ID di jawaban pendek tanpa klausa negasi.
        daftar = re.fullmatch(
            r"(?i)villager_[a-z0-9_]+(?:\s*\(level\s+\d+\))?"
            r"(?:\s*(?:,|dan)\s+villager_[a-z0-9_]+(?:\s*\(level\s+\d+\))?)*[.!]?", teks,
        )
        if daftar:
            klaim = sorted(set(VILLAGER.findall(teks.lower())))
    status = "tidak_dapat_dinilai"
    if klaim is not None:
        status = "konsisten" if klaim == hasil_prolog else "bertentangan"
    return {"status": status, "klaim_rag": klaim}


def main():
    parser = argparse.ArgumentParser(description="Periksa keluaran JSON ask.py dari stdin")
    parser.parse_args()
    rag = json.load(sys.stdin)
    kueri = next((q for q in muat_kueri().values() if q["pertanyaan"] == rag.get("pertanyaan")), None)
    if kueri is None or "abstain" not in rag:
        hasil = {"status": "tidak_dapat_dinilai", "klaim_rag": None, "prolog": None}
    else:
        prolog = klasifikasi(kueri)
        hasil = {**verifikasi(rag, prolog), "prolog": prolog}
    print(json.dumps(hasil, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
