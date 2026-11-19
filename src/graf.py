import math
from collections import defaultdict

from ontologi import POLA_PENGENAL, baca_id_aturan

PELUANG_KEMBALI = 0.3
JUMLAH_ITERASI = 30
BOBOT_ONTOLOGI = 1.0
BOBOT_ATURAN_UTAMA = 3.0


def simpul_entitas(ontologi, nama):
    if nama in ontologi.kelas:
        return f"K:{nama}"
    if nama in ontologi.properti:
        return f"P:{nama}"
    return f"I:{nama}"


class GrafPengetahuan:
    # Graf pengetahuan dari ontologi dan korpus dengan IDF
    def __init__(self, ontologi, chunks):
        self.ontologi = ontologi
        self.tetangga = defaultdict(lambda: defaultdict(float))
        self._sisi_ontologi()
        self._sisi_korpus(chunks)

    def hubung(self, a, b, bobot):
        if a != b and bobot > 0:
            self.tetangga[a][b] += bobot
            self.tetangga[b][a] += bobot

    def _sisi_ontologi(self):
        o = self.ontologi
        for k, induk in o.induk.items():
            for i in induk:
                self.hubung(f"K:{k}", f"K:{i}", BOBOT_ONTOLOGI)
        for relasi, bobot in ((o.terkait, BOBOT_ONTOLOGI / 2), (o.domain_range, BOBOT_ONTOLOGI / 4)):
            for n, tetangga in relasi.items():
                for t in tetangga:
                    self.hubung(simpul_entitas(o, n), simpul_entitas(o, t), bobot)
        for n, aturan in o.aturan.items():
            for r in aturan:
                self.hubung(simpul_entitas(o, n), f"R:{r}", BOBOT_ONTOLOGI)
        for ind, tipe in o.individu.items():
            for t in tipe:
                self.hubung(f"I:{ind}", f"K:{t}", BOBOT_ONTOLOGI)

    def _sisi_korpus(self, chunks):
        sebutan = {}
        frekuensi = defaultdict(int)
        for c in chunks:
            simpul = {simpul_entitas(self.ontologi, n) for n in self.ontologi.kenali(c["teks"])}
            simpul |= {f"I:{p}" for p in POLA_PENGENAL.findall(c["teks"])}
            simpul |= {f"R:{r}" for r in baca_id_aturan(c["teks"])}
            sebutan[c["id"]] = simpul
            for s in simpul:
                frekuensi[s] += 1

        n = len(chunks)
        for c in chunks:
            judul = c["teks"].split("\n", 1)[0]
            utama = baca_id_aturan(judul)
            for s in sebutan[c["id"]]:
                bobot = math.log(1 + n / frekuensi[s])
                if s[2:] in utama:
                    bobot *= BOBOT_ATURAN_UTAMA
                self.hubung(f"C:{c['id']}", s, bobot)

    def benih(self, perluasan):
        # Ubah bobot kueri menjadi personalized pagerank
        bobot = defaultdict(float)
        for nama, b in perluasan["konsep"].items():
            bobot[simpul_entitas(self.ontologi, nama)] += b
        for r, b in perluasan["aturan"].items():
            bobot[f"R:{r}"] += b
        for p, b in perluasan["pengenal"].items():
            bobot[f"I:{p}"] += b
        return {s: b for s, b in bobot.items() if s in self.tetangga}

    def skor_chunk(self, perluasan):
        # Hitung skor tiap chunk
        benih = self.benih(perluasan)
        if not benih:
            return {}
        total = sum(benih.values())
        awal = {s: b / total for s, b in benih.items()}
        derajat = {s: sum(t.values()) for s, t in self.tetangga.items()}

        nilai = dict(awal)
        for _ in range(JUMLAH_ITERASI):
            baru = defaultdict(float)
            for s, massa in nilai.items():
                for t, b in self.tetangga[s].items():
                    baru[t] += (1 - PELUANG_KEMBALI) * massa * b / derajat[s]
            for s, b in awal.items():
                baru[s] += PELUANG_KEMBALI * b
            nilai = baru

        return {s[2:]: v for s, v in nilai.items() if s.startswith("C:")}
