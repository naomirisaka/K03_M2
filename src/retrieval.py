import hashlib
import json
import math
import re
from collections import Counter

import numpy as np

import config
import llm
from graf import GrafPengetahuan
from ontologi import POLA_PENGENAL, baca_id_aturan, muat_ontologi

AWALAN_EMBEDDING = {
    "nomic-embed-text": ("search_query: ", "search_document: "),
}

KATA_UMUM = set("""
a an and are as at be by for from has have in is it its of on or that the this to was were will with
ada adalah agar akan apa apakah atau bagaimana bahwa bisa dan dalam dapat dari di dengan ini itu jika
juga kalau karena ke kah masih mana mendapat oleh pada para saja saat sebagai sedang sudah tersebut
tidak untuk yang ya siapa berapa termasuk tergolong disebut punya memiliki boleh
""".split())

BOBOT_ISTILAH_MIN = 0.7
BOBOT_PERLUASAN = 0.5
K_RRF = 20
BOBOT_FUSI = {"semantik": 1.0, "leksikal": 1.0, "graf": 1.0, "ontologi": 1.0}
BM25_K1 = 1.5
BM25_B = 0.75
UKURAN_BATCH = 32


def token(teks):
    hasil = []
    for kata in re.findall(r"[A-Za-z0-9_]+", teks):
        bagian = {kata.lower()}
        bagian |= {b.lower() for b in kata.split("_") if b}
        bagian |= {b.lower() for b in re.sub(r"(?<=[a-z])(?=[A-Z])", " ", kata).split()}
        hasil.extend(b for b in bagian if b not in KATA_UMUM and (len(b) > 1 or b.isdigit()))
    return hasil


class IndeksEmbedding:
    # Simpan embedding chunk di cache
    def __init__(self, model=config.MODEL_EMBEDDING):
        self.model = model
        self.awalan_kueri, self.awalan_dokumen = AWALAN_EMBEDDING.get(model.split(":")[0], ("", ""))
        aman = re.sub(r"[^A-Za-z0-9.-]+", "_", model)
        self.path = config.PATH_INDEKS / f"embedding_{aman}.json"
        self.cache = {}
        if self.path.exists():
            with open(self.path, encoding="utf-8") as f:
                self.cache = json.load(f)

    @staticmethod
    def kunci(teks):
        return hashlib.sha1(teks.encode("utf-8")).hexdigest()

    def vektor_chunk(self, chunks):
        kurang = [c["teks"] for c in chunks if self.kunci(c["teks"]) not in self.cache]
        for i in range(0, len(kurang), UKURAN_BATCH):
            batch = kurang[i:i + UKURAN_BATCH]
            for teks, v in zip(batch, llm.embed([self.awalan_dokumen + t for t in batch])):
                self.cache[self.kunci(teks)] = v
        if kurang:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.cache, f)
        return np.array([self.cache[self.kunci(c["teks"])] for c in chunks], dtype=np.float32)

    def vektor_kueri(self, pertanyaan):
        return np.array(llm.embed([self.awalan_kueri + pertanyaan])[0], dtype=np.float32)


class BM25:
    def __init__(self, dokumen):
        self.dokumen = [Counter(token(d)) for d in dokumen]
        self.panjang = [sum(d.values()) for d in self.dokumen]
        self.rata = sum(self.panjang) / max(len(self.panjang), 1)
        df = Counter(t for d in self.dokumen for t in d)
        n = len(self.dokumen)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def skor(self, bobot_kueri):
        hasil = []
        for d, p in zip(self.dokumen, self.panjang):
            s = 0.0
            for t, w in bobot_kueri.items():
                f = d.get(t)
                if f:
                    s += w * self.idf[t] * f * (BM25_K1 + 1) / (f + BM25_K1 * (1 - BM25_B + BM25_B * p / self.rata))
            hasil.append(s)
        return np.array(hasil)


def bobot_kueri(pertanyaan, perluasan):
    bobot = Counter()
    for t in token(pertanyaan):
        bobot[t] = 1.0
    for istilah, b in perluasan["istilah"]:
        if b < BOBOT_ISTILAH_MIN:
            continue
        for t in token(istilah):
            bobot[t] = max(bobot[t], BOBOT_PERLUASAN * b)
    return bobot


def judul_chunk(chunk):
    return chunk["teks"].split("\n", 1)[0]


def aturan_utama(chunk):
    return baca_id_aturan(judul_chunk(chunk))


def skor_pokok(chunk, perluasan):
    # Ambil bobot tertinggi
    judul = judul_chunk(chunk)
    bobot = [perluasan["aturan"].get(r, 0.0) for r in baca_id_aturan(judul)]
    bobot += [perluasan["pengenal"].get(p, 0.0) for p in POLA_PENGENAL.findall(judul)]
    return max(bobot, default=0.0)


def peringkat(skor):
    # Urutkan indeks dari skor tertinggi
    urut = np.argsort(-np.asarray(skor), kind="stable")
    return [int(i) for i in urut if skor[i] > 0]


_indeks = {}


def indeks_embedding():
    if config.MODEL_EMBEDDING not in _indeks:
        _indeks[config.MODEL_EMBEDDING] = IndeksEmbedding(config.MODEL_EMBEDDING)
    return _indeks[config.MODEL_EMBEDDING]


def cari(pertanyaan, chunks, k=config.JUMLAH_CHUNK, rincian=False, bobot_fusi=None):
    # Gabung hasil semantik, BM25, graf, dan ontologi menggunakan RRF
    if not chunks:
        return ([], {}) if rincian else []
    bobot_fusi = bobot_fusi or BOBOT_FUSI
    ontologi = muat_ontologi()
    perluasan = ontologi.perluas(pertanyaan)

    indeks = indeks_embedding()
    matriks = indeks.vektor_chunk(chunks)
    kueri = indeks.vektor_kueri(pertanyaan)
    norma = np.linalg.norm(matriks, axis=1) * np.linalg.norm(kueri) + 1e-9
    kemiripan = matriks @ kueri / norma

    leksikal = BM25([c["teks"] for c in chunks]).skor(bobot_kueri(pertanyaan, perluasan))

    skor_graf = GrafPengetahuan(ontologi, chunks).skor_chunk(perluasan)
    graf = np.array([skor_graf.get(c["id"], 0.0) for c in chunks])

    utama = np.array([skor_pokok(c, perluasan) for c in chunks])

    daftar_peringkat = {
        "semantik": peringkat(kemiripan - kemiripan.min() + 1e-6),
        "leksikal": peringkat(leksikal),
        "graf": peringkat(graf),
        "ontologi": peringkat(utama),
    }
    fusi = np.zeros(len(chunks))
    posisi = {}
    for nama, urutan in daftar_peringkat.items():
        for r, i in enumerate(urutan):
            fusi[i] += bobot_fusi.get(nama, 0) / (K_RRF + r + 1)
            posisi.setdefault(i, {})[nama] = r + 1

    hasil = []
    for i in peringkat(fusi)[:k]:
        chunk = dict(chunks[i])
        chunk["skor"] = round(float(fusi[i]), 5)
        chunk["kemiripan"] = round(float(kemiripan[i]), 4)
        if rincian:
            chunk["peringkat"] = posisi.get(i, {})
        hasil.append(chunk)
    if rincian:
        return hasil, perluasan
    return hasil
