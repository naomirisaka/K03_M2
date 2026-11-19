import json
import re
import sys
import unicodedata

import pymupdf
from bs4 import BeautifulSoup

import config

pymupdf.no_recommend_layout()

POLA_ID_CHUNK = re.compile(r"^S\d+_c\d+$")
POLA_KODE_SUMBER = re.compile(r"^(S\d+)_")

PANJANG_TARGET = 900
PANJANG_MAKS = 1300

BAGIAN_WIKI_DIABAIKAN = {
    "Contents", "Sounds", "Data values", "Achievements", "Advancements", "Videos",
    "History", "Issues", "Trivia", "Gallery", "See also", "Notes", "References",
    "External links", "Navigation",
}
KELAS_WIKI_DIABAIKAN = {
    "infobox", "notaninfobox", "navbox", "toc", "hatnote", "msgbox", "mw-references-wrap",
    "gallery", "mw-gallery-traditional", "issue-list", "video-note", "reflist",
}
ID_ATURAN = re.compile(r"^R\d+$")
# kalau satu kode punya beberapa berkas, ambil yang paling atas
PRIORITAS = [".html", ".htm", ".txt", ".pdf"]


def rapikan(teks):
    teks = re.sub(r"[​‌‍﻿]", "", teks).replace("\xa0", " ")
    teks = re.sub(r"\s+", " ", teks)
    teks = re.sub(r"\s+([,.;:!?)\]])", r"\1", teks)
    teks = re.sub(r"([(\[])\s+", r"\1", teks)
    return teks.strip()


def pecah_kalimat(teks):
    return [k for k in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"“(])", teks) if k]


# gabung paragraf satu bagian sampai sekitar PANJANG_TARGET
def kemas(blok, judul):
    unit = []
    for b in blok:
        if len(b) <= PANJANG_MAKS:
            unit.append(b)
            continue
        potong = ""
        for k in pecah_kalimat(b):
            if potong and len(potong) + len(k) + 1 > PANJANG_TARGET:
                unit.append(potong)
                potong = k
            else:
                potong = f"{potong} {k}".strip()
        if potong:
            unit.append(potong)

    hasil, isi = [], []
    for u in unit:
        panjang = sum(len(x) + 1 for x in isi)
        if isi and panjang + len(u) > PANJANG_TARGET:
            hasil.append(isi)
            isi = []
        isi.append(u)
    if isi:
        hasil.append(isi)

    awalan = f"[{judul}]\n" if judul else ""
    return [awalan + "\n".join(isi) for isi in hasil]


# tabel html jadi baris teks, rowspan dan colspan diratain dulu
def baca_tabel(tabel):
    grid, tertunda = [], {}
    for tr in tabel.find_all("tr"):
        baris, kolom = [], 0
        sel = tr.find_all(["th", "td"], recursive=False)
        while sel or kolom in tertunda:
            if kolom in tertunda:
                isi, sisa = tertunda[kolom]
                baris.append(isi)
                if sisa > 1:
                    tertunda[kolom] = (isi, sisa - 1)
                else:
                    del tertunda[kolom]
                kolom += 1
                continue
            c = sel.pop(0)
            isi = rapikan(c.get_text(" "))
            rentang = int(c.get("colspan", 1) or 1)
            turun = int(c.get("rowspan", 1) or 1)
            for _ in range(rentang):
                baris.append(isi)
                if turun > 1:
                    tertunda[kolom] = (isi, turun - 1)
                kolom += 1
        semua_th = all(c.name == "th" for c in tr.find_all(["th", "td"], recursive=False))
        grid.append((semua_th, baris))

    baris_kepala, isi = [], []
    for semua_th, baris in grid:
        if semua_th and not isi:
            baris_kepala.append(baris)
        elif any(baris):
            isi.append(baris)

    lebar = max((len(b) for b in baris_kepala + isi), default=0)
    terisi = [j for j in range(lebar) if any(j < len(b) and b[j] for b in isi)]

    kepala = []
    for j in terisi:
        bagian = []
        for b in baris_kepala:
            if j < len(b) and b[j] and b[j] not in bagian:
                bagian.append(b[j])
        kepala.append(" ".join(bagian))
    baris_isi = [" | ".join(b[j] if j < len(b) else "" for j in terisi) for b in isi]
    return " | ".join(kepala) if any(kepala) else "", baris_isi


# tabel panjang dipecah per baris, header diulang tiap chunk
def blok_tabel(kepala, baris, judul, pengantar=""):
    kolom = f"Kolom: {kepala}\n" if kepala else ""
    kelompok, isi = [], []
    for b in baris:
        batas = len(judul) + len(kolom) + (len(pengantar) if not kelompok else 0)
        if isi and batas + sum(len(x) + 1 for x in isi) + len(b) > PANJANG_MAKS:
            kelompok.append(isi)
            isi = []
        isi.append(b)
    if isi:
        kelompok.append(isi)

    hasil = []
    for i, isi in enumerate(kelompok):
        awal = f"{pengantar}\n" if i == 0 and pengantar else ""
        hasil.append(f"[{judul}]\n{awal}{kolom}" + "\n".join(isi))
    return hasil


def baca_wiki(soup, judul_dok):
    akar = soup.select_one(".mw-parser-output")
    for el in akar.select("sup.reference, .mw-editsection, style, script, figure, .thumb"):
        el.decompose()

    chunks, blok, jalur = [], [], [judul_dok]
    lewati = [False]

    def judul():
        return " > ".join(jalur)

    def setor():
        if blok and not lewati[0]:
            chunks.extend(kemas(blok, judul()))
        blok.clear()

    def jalan(node):
        for el in node.children:
            if not getattr(el, "name", None):
                continue
            kelas = set(el.get("class") or [])
            if kelas & KELAS_WIKI_DIABAIKAN:
                continue
            if "mw-heading" in kelas or re.fullmatch(r"h[2-5]", el.name):
                h = el if el.name.startswith("h") else el.find(re.compile(r"h[2-5]"))
                tingkat = int(h.name[1])
                setor()
                nama = rapikan(h.get_text(" "))
                del jalur[tingkat - 1:]
                jalur.append(nama)
                if tingkat == 2:
                    lewati[0] = nama in BAGIAN_WIKI_DIABAIKAN
                continue
            if lewati[0]:
                continue
            if el.name == "p":
                teks = rapikan(el.get_text(" "))
                if teks:
                    blok.append(teks)
            elif el.name in ("ul", "ol", "dl"):
                for li in el.find_all(["li", "dd", "dt"]):
                    for anak in li.find_all(["ul", "ol", "dl"]):
                        anak.extract()
                    teks = rapikan(li.get_text(" "))
                    if teks:
                        blok.append(f"- {teks}")
            elif el.name == "table":
                kepala, baris = baca_tabel(el)
                if not baris:
                    continue
                pengantar = ""
                if blok and sum(len(b) for b in blok) <= 400:
                    pengantar = "\n".join(blok)
                    blok.clear()
                setor()
                chunks.extend(blok_tabel(kepala, baris, judul(), pengantar))
            elif el.name == "div":
                jalan(el)

    jalan(akar)
    setor()
    return chunks


def baca_artikel(soup, judul_dok):
    judul = rapikan(soup.find("h1").get_text(" ")) if soup.find("h1") else judul_dok
    blok = []
    for bagian in soup.select("div.article-text"):
        for el in bagian.find_all(["p", "li", "h2", "h3", "blockquote"]):
            teks = rapikan(el.get_text(" "))
            if teks and teks not in blok:
                blok.append(teks)
    return kemas(blok, f"{judul_dok} > {judul}")


def baca_html(path, judul_dok):
    with open(path, encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "lxml")
    if soup.select_one(".mw-parser-output"):
        return baca_wiki(soup, judul_dok)
    if soup.select_one("div.article-text"):
        return baca_artikel(soup, judul_dok)
    blok = [rapikan(p.get_text(" ")) for p in soup.find_all("p")]
    return kemas([b for b in blok if b], judul_dok)


def rapikan_pdf(teks):
    return rapikan(unicodedata.normalize("NFKC", teks))


def gabung_paragraf(baris):
    paragraf, isi = [], ""
    for b in baris:
        isi = f"{isi} {b}".strip()
        if b.endswith((".", ":", "!", "?")):
            paragraf.append(isi)
            isi = ""
    if isi:
        paragraf.append(isi)
    return paragraf


# baris tabel aturan dari semua halaman, baris lanjutan digabung ke aturan sebelumnya
def baris_tabel_aturan(dok):
    hasil = []
    for halaman in dok:
        for tabel in halaman.find_tables().tables:
            for r in tabel.rows:
                sel = [rapikan_pdf(halaman.get_text("text", clip=c)) if c else "" for c in r.cells]
                if ID_ATURAN.match(sel[0]):
                    hasil.append(sel)
                elif not sel[0] and hasil:
                    hasil[-1] = [f"{a} {b}".strip() for a, b in zip(hasil[-1], sel)]
    return hasil


# satu aturan satu chunk biar ID-nya bisa langsung disitasi
def baca_tabel_aturan(baris, judul_dok):
    chunks = []
    for id_aturan, isi, kode, catatan, *_ in baris:
        teks = f"[{judul_dok} > {id_aturan}]\n{id_aturan}: {isi}\nSumber aturan: {kode}."
        if catatan:
            teks += f"\nCatatan: {catatan}."
        chunks.append(teks)
    return chunks


def tebal(baris):
    return all(s["flags"] & 16 or "Bold" in s["font"] for s in baris["spans"] if s["text"].strip())


def baca_pdf(path, judul_dok):
    dok = pymupdf.open(path)
    aturan = baris_tabel_aturan(dok)
    if aturan:
        return baca_tabel_aturan(aturan, judul_dok)

    # baris tebal yang pendek dianggap judul bagian
    bagian, nama, isi = [], judul_dok, []
    for halaman in dok:
        for blok in halaman.get_text("dict", sort=True)["blocks"]:
            for b in blok.get("lines", []):
                teks = rapikan_pdf("".join(s["text"] for s in b["spans"]))
                if not teks:
                    continue
                if tebal(b) and len(teks) < 80 and not teks.endswith("."):
                    if isi:
                        bagian.append((nama, isi))
                    nama, isi = f"{judul_dok} > {teks}", []
                else:
                    isi.append(teks)
    if isi:
        bagian.append((nama, isi))

    chunks = []
    for nama, isi in bagian:
        chunks.extend(kemas(gabung_paragraf(isi), nama))
    return chunks


def baca_txt(path, judul_dok):
    with open(path, encoding="utf-8") as f:
        baris = f.read().splitlines()

    bagian, nama, isi = [], judul_dok, []
    for b in baris:
        if b.startswith("# "):
            if isi:
                bagian.append((nama, isi))
            nama, isi = f"{judul_dok} > {b[2:].strip()}", []
        elif b.strip():
            isi.append(rapikan(b))
    if isi:
        bagian.append((nama, isi))

    chunks = []
    for nama, isi in bagian:
        chunks.extend(kemas(isi, nama))
    return chunks


PEMBACA = {".html": baca_html, ".htm": baca_html, ".pdf": baca_pdf, ".txt": baca_txt}


def judul_dari_nama(path):
    return path.stem.split("_", 1)[1].replace("_", " ") if "_" in path.stem else path.stem


def bangun_chunk(path_sumber):
    """
    Baca seluruh dokumen di folder data/sumber, lalu pecah menjadi chunk.

    Keluaran berupa list of dict dengan kolom berikut.
        id      ID chunk berformat kode sumber dan nomor chunk, misalnya "S1_c03"
        sumber  kode sumber, misalnya "S1", diambil dari awal nama berkas
        teks    isi chunk

    Strategi pembacaan berkas dan pemecahan chunk ditentukan oleh kelompok.
    """
    berkas = {}
    for path in path_sumber.iterdir():
        cocok = POLA_KODE_SUMBER.match(path.name)
        if cocok and path.suffix.lower() in PEMBACA:
            berkas.setdefault(cocok.group(1), []).append(path)

    per_sumber = {}
    for kode, daftar in berkas.items():
        path = min(daftar, key=lambda p: PRIORITAS.index(p.suffix.lower()))
        judul = f"{kode} {judul_dari_nama(path)}"
        per_sumber[kode] = [t for t in PEMBACA[path.suffix.lower()](path, judul) if t.strip()]

    chunks = []
    for kode in sorted(per_sumber, key=lambda k: int(k[1:])):
        daftar = per_sumber[kode]
        lebar = max(2, len(str(len(daftar))))
        for i, teks in enumerate(daftar, 1):
            chunks.append({"id": f"{kode}_c{i:0{lebar}d}", "sumber": kode, "teks": teks})
    return chunks


def simpan_chunk(chunks, path=config.PATH_CHUNKS):
    validasi_chunk(chunks)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")


def muat_chunk(path=config.PATH_CHUNKS):
    if not path.exists():
        raise FileNotFoundError(f"{path} belum ada. Jalankan 'python src/korpus.py' terlebih dahulu.")
    with open(path, encoding="utf-8") as f:
        chunks = [json.loads(baris) for baris in f if baris.strip()]
    validasi_chunk(chunks)
    return chunks


def validasi_chunk(chunks):
    ids = set()
    for i, chunk in enumerate(chunks):
        for kolom in ("id", "sumber", "teks"):
            if kolom not in chunk:
                raise ValueError(f"Chunk ke-{i} tidak memiliki kolom '{kolom}'")
        if not POLA_ID_CHUNK.match(chunk["id"]):
            raise ValueError(f"ID chunk '{chunk['id']}' tidak sesuai format, contoh yang benar S1_c03")
        if not chunk["id"].startswith(chunk["sumber"] + "_"):
            raise ValueError(f"ID chunk '{chunk['id']}' tidak sesuai dengan sumber '{chunk['sumber']}'")
        if chunk["id"] in ids:
            raise ValueError(f"ID chunk '{chunk['id']}' muncul lebih dari sekali")
        ids.add(chunk["id"])


if __name__ == "__main__":
    chunks = bangun_chunk(config.PATH_SUMBER)
    simpan_chunk(chunks)
    print(f"{len(chunks)} chunk disimpan ke {config.PATH_CHUNKS}", file=sys.stderr)
