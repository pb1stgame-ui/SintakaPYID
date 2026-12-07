"""Tabel pemetaan kata kunci Python <-> Sintaka.

Satu sumber kebenaran untuk kedua arah konversi. ``build_reverse``
membalik pemetaan dan menangani kata kunci majemuk (``lain jika``).
"""

from __future__ import annotations

# Kata kunci bahasa. ``elif`` ditulis sebagai dua kata agar lebih alami.
PY_TO_SINTAKA: dict[str, str] = {
    "def": "fungsi",
    "return": "kembalikan",
    "if": "jika",
    "elif": "lain jika",
    "else": "lain",
    "for": "untuk",
    "in": "dalam",
    "while": "selama",
    "break": "berhenti",
    "continue": "lanjut",
    "class": "kelas",
    "self": "ini",
    "try": "coba",
    "except": "tangkap",
    "finally": "akhirnya",
    "raise": "naikkan",
    "with": "dengan",
    "as": "sebagai",
    "import": "impor",
    "from": "dari",
    "yield": "hasilkan",
    "assert": "tentukan",
    "del": "hapus",
    "pass": "lewat",
    "nonlocal": "nonlokal",
    "True": "benar",
    "False": "salah",
    "None": "kosong",
    "and": "dan",
    "or": "atau",
    "not": "bukan",
    "is": "adalah",
    "match": "pilih",
    "case": "kasus",
    "async": "asinkron",
    "await": "tunggu",
}

# Fungsi bawaan yang sering dipakai. Sengaja dibatasi agar nama variabel
# buatan tidak gampang tertukar dengan bawaan Python.
BUILTIN_TO_SINTAKA: dict[str, str] = {
    "print": "tampilkan",
    "len": "panjang",
    "range": "rentang",
    "input": "masukan",
    "str": "teks",
    "int": "bilangan",
    "float": "desimal",
}

ALL_TO_SINTAKA: dict[str, str] = {**PY_TO_SINTAKA, **BUILTIN_TO_SINTAKA}

# Kata yang tidak boleh diterjemahkan saat membaca balik (penanda blok).
BLOCK_OPEN = "mulai"
BLOCK_CLOSE = "selesai"
MULTI_WORD = {"lain": {"jika": "elif"}}


def build_reverse(mapping: dict[str, str] | None = None) -> dict[str, str]:
    """Balik ``mapping``; benturan nilai dicegah oleh tabel di atas."""
    src = mapping if mapping is not None else ALL_TO_SINTAKA
    rev = {v: k for k, v in src.items()}
    for first, following in MULTI_WORD.items():
        for second, py in following.items():
            # Kata penyusunnya tetap dipetakan sendiri (``jika`` -> ``if``);
            # bentuk majemuk baru dipakai setelah token digabung di lexer.
            rev[f"{first} {second}"] = py
    return rev


SINTAKA_TO_PY = build_reverse()

# Kumpulan kata kunci untuk syntax highlighting di UI.
PYTHON_KEYWORDS = set(PY_TO_SINTAKA) | {
    "global",
    "lambda",
    "yield",
    "return",
    "import",
    "from",
    "as",
    "with",
    "pass",
    "raise",
    "try",
    "except",
    "finally",
    "for",
    "in",
    "while",
    "if",
    "elif",
    "else",
    "def",
    "class",
    "break",
    "continue",
    "assert",
    "del",
    "async",
    "await",
    "match",
    "case",
    "nonlocal",
}
SINTAKA_KEYWORDS = set(ALL_TO_SINTAKA.values()) | {BLOCK_OPEN, BLOCK_CLOSE, "global"}
