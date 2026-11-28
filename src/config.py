from pathlib import Path
from os import environ

ROOT = Path(__file__).resolve().parent.parent

OLLAMA_URL = environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")
MODEL_LLM = "qwen3:4b"
MODEL_EMBEDDING = "bge-m3"
TEMPERATURE = 0
TIMEOUT_DETIK = 300

JUMLAH_CHUNK = 8

PATH_SUMBER = ROOT / "data" / "sumber"
PATH_CHUNKS = ROOT / "data" / "chunks.jsonl"
PATH_PERTANYAAN = ROOT / "eval" / "pertanyaan.json"
PATH_HASIL = ROOT / "eval" / "hasil_evaluasi.json"
PATH_ONTOLOGI = ROOT / "data" / "K03_M1P1_ontologi.owl"
PATH_INDEKS = ROOT / "indeks"
