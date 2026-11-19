import re
from functools import lru_cache

import rdflib
from rdflib.namespace import OWL, RDF, RDFS

import config

# istilah sehari-hari dipetakan ke properti
SINONIM = {
    "entitas hidup": ["LivingEntity"],
    "makhluk hidup": ["LivingEntity"],
    "penduduk desa": ["Villager"],
    "warga desa": ["Villager"],
    "profesi": ["Profession", "hasProfession"],
    "pekerjaan": ["Profession", "hasProfession"],
    "pustakawan": ["LibrarianProfession", "LibrarianWorker"],
    "librarian": ["LibrarianProfession"],
    "petani": ["FarmerProfession", "FarmerWorker"],
    "farmer": ["FarmerProfession"],
    "blok kerja": ["JobSiteBlock"],
    "tempat kerja": ["JobSiteBlock"],
    "job site": ["JobSiteBlock"],
    "workstation": ["JobSiteBlock"],
    "level": ["TradingLevel", "tradingLevel"],
    "tingkat": ["TradingLevel", "tradingLevel"],
    "novice": ["TradingLevel"],
    "apprentice": ["TradingLevel"],
    "journeyman": ["TradingLevel"],
    "expert": ["TradingLevel"],
    "master": ["TradingLevel"],
    "berpengalaman": ["ExperiencedTrader"],
    "senior": ["ExperiencedTrader"],
    "penawaran": ["TradeOffer", "offersTrade"],
    "tawaran": ["TradeOffer", "offersTrade"],
    "menawarkan": ["offersTrade"],
    "ditawarkan": ["offeredBy"],
    "trade offer": ["TradeOffer"],
    "dua penawaran": ["MultiOfferTrader"],
    "banyak penawaran": ["MultiOfferTrader"],
    "beberapa penawaran": ["MultiOfferTrader"],
    "pedagang": ["Trader"],
    "pekerja pustakawan": ["LibrarianWorker"],
    "pekerja librarian": ["LibrarianWorker"],
    "pekerja petani": ["FarmerWorker"],
    "pekerja farmer": ["FarmerWorker"],
    "pedagang berpengalaman": ["ExperiencedTrader"],
    "trader berpengalaman": ["ExperiencedTrader"],
    "pedagang buku": ["BookTrader"],
    "trader buku": ["BookTrader"],
    "penjual buku": ["BookTrader"],
    "penawaran buku": ["BookTradeOffer"],
    "pedagang buku elit": ["EliteBookTrader"],
    "trader buku elit": ["EliteBookTrader"],
    "pedagang berizin": ["LicensedTrader"],
    "pedagang berlisensi": ["LicensedTrader"],
    "trader berizin": ["LicensedTrader"],
    "trader berlisensi": ["LicensedTrader"],
    "buku": ["Book", "BookTradeOffer", "BookTrader"],
    "book": ["Book"],
    "elit": ["EliteBookTrader"],
    "elite": ["EliteBookTrader"],
    "izin": ["Permit", "ValidPermit", "hasPermit"],
    "lisensi": ["LicensedTrader", "Permit"],
    "berizin": ["LicensedTrader"],
    "permit": ["Permit"],
    "izin valid": ["ValidPermit"],
    "ditangguhkan": ["SuspendedTrader"],
    "penangguhan": ["SuspendedTrader"],
    "suspended": ["SuspendedTrader"],
    "skors": ["SuspendedTrader"],
    "daftar izin": ["PermitRegistry", "CompletePermitRegistry", "registeredIn"],
    "registri": ["PermitRegistry", "registeredIn"],
    "tercatat": ["registeredIn"],
    "terdaftar": ["registeredIn"],
    "tercantum": ["registeredIn"],
    "transaksi": ["Transaction", "CommunityTransaction"],
    "bertransaksi": ["Transaction", "CommunityTransaction"],
    "ditolak": ["CommunityTransaction"],
    "transaksi valid": ["ValidTransaction", "transactionIsValid"],
    "saldo": ["Inventory", "Emerald"],
    "inventaris": ["Inventory", "InventoryItem"],
    "emerald": ["Emerald"],
    "zamrud": ["Emerald"],
    "mata uang": ["Currency"],
    "harga": ["unitCost"],
    "biaya": ["unitCost", "transactionCost"],
    "membeli": ["Transaction", "transactionQuantity"],
    "beli": ["Transaction", "transactionQuantity"],
    "bonus": ["WeeklyBonus", "BonusEligiblePlayer"],
    "mingguan": ["WeeklyPeriod", "WeeklyBonus"],
    "seminggu": ["WeeklyPeriod"],
    "minggu": ["WeeklyPeriod"],
    "pemain": ["Player"],
    "pasar": ["Market", "CommunityMarket"],
    "komunitas": ["CommunityMarket"],
    "snapshot": ["Snapshot"],
}

BAGIAN_UMUM = {"villager", "player", "offer", "permit", "book", "food", "profession", "librarian",
               "farmer", "registry", "item", "tx", "week", "bonus", "weekly", "inventory", "market",
               "community", "emerald", "unregistered", "complete"}

POLA_ATURAN = re.compile(r"\bR(\d+)\b", re.IGNORECASE)
POLA_RENTANG = re.compile(r"R(\d+)\s*-\s*R(\d+)")
POLA_PENGENAL = re.compile(r"\b[a-z]+(?:_[a-z0-9]+)+\b")

BOBOT_LANGSUNG = 1.0
BOBOT_KOMPONEN = 0.7
BOBOT_HIERARKI = 0.4
BOBOT_INSTANCE = 0.6


def pecah_camel(nama):
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", nama).lower()


def baca_id_aturan(teks, rentang=False):
    # Ambil ID aturan dari teks
    ids = {f"R{n}" for n in POLA_ATURAN.findall(teks)}
    if rentang:
        for a, b in POLA_RENTANG.findall(teks):
            ids.update(f"R{i}" for i in range(int(a), int(b) + 1))
    return ids


def normalisasi(teks):
    teks = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", teks)
    return " " + re.sub(r"[^a-z0-9_]+", " ", teks.lower()) + " "


class Ontologi:
    def __init__(self, path=config.PATH_ONTOLOGI):
        g = rdflib.Graph()
        g.parse(path)
        self.ns = str(next(g.subjects(RDF.type, OWL.Ontology))).split("#")[0] + "#"

        self.kelas = {self._nama(k) for k in g.subjects(RDF.type, OWL.Class) if self._milik(k)}
        self.properti = {self._nama(p) for t in (OWL.ObjectProperty, OWL.DatatypeProperty)
                         for p in g.subjects(RDF.type, t) if self._milik(p)}
        self.induk = {k: set() for k in self.kelas}
        self.anak = {k: set() for k in self.kelas}
        self.terkait = {n: set() for n in self.kelas | self.properti}
        self.dipakai = {n: set() for n in self.kelas | self.properti}
        self.domain_range = {n: set() for n in self.kelas | self.properti}
        self.aturan = {n: set() for n in self.kelas | self.properti}
        self.individu = {}

        for k, i in g.subject_objects(RDFS.subClassOf):
            if self._milik(k) and self._milik(i):
                self.induk[self._nama(k)].add(self._nama(i))
                self.anak[self._nama(i)].add(self._nama(k))

        for k, ekspresi in g.subject_objects(OWL.equivalentClass):
            if self._milik(k):
                for n in self._isi_ekspresi(g, ekspresi):
                    if n in self.terkait and n != self._nama(k):
                        self.terkait[self._nama(k)].add(n)
                        self.dipakai[n].add(self._nama(k))

        for pred in (OWL.disjointWith, OWL.inverseOf):
            for a, b in g.subject_objects(pred):
                if self._milik(a) and self._milik(b):
                    self._hubungkan(self.terkait, self._nama(a), self._nama(b))

        for pred in (RDFS.domain, RDFS.range):
            for a, b in g.subject_objects(pred):
                if self._milik(a) and self._milik(b):
                    self._hubungkan(self.domain_range, self._nama(a), self._nama(b))

        for s, komentar in g.subject_objects(RDFS.comment):
            if self._milik(s) and self._nama(s) in self.aturan:
                self.aturan[self._nama(s)] |= baca_id_aturan(str(komentar), rentang=True)

        for ind in g.subjects(RDF.type, OWL.NamedIndividual):
            tipe = {self._nama(t) for t in g.objects(ind, RDF.type) if self._milik(t)}
            self.individu[self._nama(ind)] = tipe

        self.leksikon = self._bangun_leksikon()

    def _milik(self, node):
        return isinstance(node, rdflib.URIRef) and str(node).startswith(self.ns)

    def _nama(self, node):
        return str(node)[len(self.ns):]

    @staticmethod
    def _hubungkan(relasi, a, b):
        if a in relasi and b in relasi and a != b:
            relasi[a].add(b)
            relasi[b].add(a)

    def _isi_ekspresi(self, g, node, dilihat=None):
        dilihat = dilihat or set()
        if self._milik(node):
            return {self._nama(node)}
        if not isinstance(node, rdflib.BNode) or node in dilihat:
            return set()
        dilihat.add(node)
        hasil = set()
        for _, o in g.predicate_objects(node):
            hasil |= self._isi_ekspresi(g, o, dilihat)
        return hasil

    def _bangun_leksikon(self):
        # Mapping nama yang sudah dinormalisasi ke entitas ontologi
        leksikon = {}

        def tambah(bentuk, nama):
            kunci = normalisasi(bentuk).strip()
            if len(kunci) > 2:
                leksikon.setdefault(kunci, set()).add(nama)

        for nama in self.kelas | self.properti:
            tambah(nama, nama)
            tambah(nama.lower(), nama)
        for istilah, daftar in SINONIM.items():
            for nama in daftar:
                if nama in self.kelas or nama in self.properti:
                    tambah(istilah, nama)
        for ind in self.individu:
            tambah(ind, ind)
            for bagian in ind.split("_"):
                if bagian not in BAGIAN_UMUM and not bagian.isdigit():
                    tambah(bagian, ind)
        return dict(sorted(leksikon.items(), key=lambda x: -len(x[0])))

    def kenali(self, teks):
        # Cari entitas ontologi dalam teks dari nama terpanjang
        sisa = normalisasi(teks)
        ditemukan = set()
        for bentuk, nama in self.leksikon.items():
            pola = f" {bentuk} "
            if pola in sisa:
                ditemukan |= nama
                sisa = sisa.replace(pola, "  ")
        return ditemukan

    def perluas(self, pertanyaan):
        # Perluas kueri berdasarkan relevansinya
        konsep = {}

        def beri(nama, bobot):
            if bobot > konsep.get(nama, 0):
                konsep[nama] = bobot

        disebut = self.kenali(pertanyaan)
        for nama in disebut:
            beri(nama, BOBOT_LANGSUNG)
            for t in self.individu.get(nama, ()):
                beri(t, BOBOT_HIERARKI)

        for nama, bobot in list(konsep.items()):
            for n in self.terkait.get(nama, ()):
                beri(n, bobot * BOBOT_KOMPONEN)
            dekat = set().union(*(r.get(nama, set()) for r in (self.induk, self.anak, self.dipakai, self.domain_range)))
            for n in dekat:
                beri(n, bobot * BOBOT_HIERARKI)

        aturan = {}
        for nama, bobot in konsep.items():
            for r in self.aturan.get(nama, ()):
                aturan[r] = max(aturan.get(r, 0), bobot)
        for r in baca_id_aturan(pertanyaan):
            aturan[r] = BOBOT_LANGSUNG

        pengenal = {p: BOBOT_LANGSUNG for p in POLA_PENGENAL.findall(pertanyaan.lower())}
        pengenal.update({n: BOBOT_LANGSUNG for n in disebut if n in self.individu})
        # pertanyaan seperti "siapa saja villager yang ..." butuh semua anggota kelas yang disebut
        for nama in disebut:
            for ind, tipe in self.individu.items():
                if nama in tipe and ind not in pengenal:
                    pengenal[ind] = BOBOT_INSTANCE

        istilah = []
        for nama, bobot in konsep.items():
            if nama not in self.individu:
                istilah.append((pecah_camel(nama), bobot))
        for r, bobot in aturan.items():
            istilah.append((r.lower(), bobot))

        return {"konsep": konsep, "aturan": aturan, "pengenal": pengenal, "istilah": istilah}


@lru_cache(maxsize=1)
def muat_ontologi(path=config.PATH_ONTOLOGI):
    return Ontologi(path)
