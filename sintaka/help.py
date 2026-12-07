"""Penjelasan setiap syntax Sintaka (juga dipakai untuk tooltip UI)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SyntaxNote:
    sintaka: str
    python: str
    desc: str
    example: str


SYNTAX_NOTES: tuple[SyntaxNote, ...] = (
    SyntaxNote(
        "mulai ... selesai", ": + indentasi",
        "Menandai awal dan akhir sebuah blok. Setiap 'mulai' wajib "
        "ditutup dengan satu 'selesai'. Blok boleh ditulis tanpa indentasi.",
        "jika x > 0 mulai\n  kembalikan x\nselesai",
    ),
    SyntaxNote(
        "fungsi", "def",
        "Mendefinisikan fungsi. Diikuti nama, daftar parameter dalam "
        "tanda kurung, annotation opsional '-> tipe', lalu blok.",
        "fungsi tambah(a: bilangan, b=1) -> bilangan mulai\n  kembalikan a + b\nselesai",
    ),
    SyntaxNote(
        "asinkron fungsi", "async def",
        "Mendefinisikan fungsi asynchronous. Di dalamnya gunakan "
        "'tunggu' untuk memanggil fungsi async lain.",
        "asinkron fungsi ambil() mulai\n  kembalikan tunggu baca()\nselesai",
    ),
    SyntaxNote(
        "kembalikan", "return",
        "Mengakhiri fungsi dan mengirim nilai balik ke pemanggil. "
        "Tanpa nilai berarti mengembalikan 'kosong'.",
        "kembalikan hasil",
    ),
    SyntaxNote(
        "hasilkan", "yield",
        "Menghasilkan satu nilai dari fungsi generator; fungsi "
        "dilanjutkan saat nilai berikutnya diminta.",
        "hasilkan i * i",
    ),
    SyntaxNote(
        "jika", "if",
        "Menjalankan blok hanya jika kondisi bernilai benar.",
        "jika umur >= 18 mulai\n  tampilkan(\"dewasa\")\nselesai",
    ),
    SyntaxNote(
        "lain jika", "elif",
        "Cabang alternatif yang diuji jika 'jika' sebelumnya salah. "
        "Boleh berurutan.",
        "lain jika umur >= 13 mulai\n  tampilkan(\"remaja\")\nselesai",
    ),
    SyntaxNote(
        "lain", "else",
        "Cabang saat semua kondisi sebelumnya salah. Juga dipakai "
        "setelah 'untuk', 'selama', dan 'coba'.",
        "lain mulai\n  tampilkan(\"lain\")\nselesai",
    ),
    SyntaxNote(
        "untuk ... dalam", "for ... in",
        "Perulangan yang mengambil tiap unsur dari sebuah iterable "
        "(list, dict, string, rentang, dll.).",
        "untuk i dalam rentang(10) mulai\n  tampilkan(i)\nselesai",
    ),
    SyntaxNote(
        "selama", "while",
        "Perulangan selama kondisi bernilai benar.",
        "selama x < 10 mulai\n  x = x + 1\nselesai",
    ),
    SyntaxNote(
        "berhenti", "break",
        "Menghentikan perulangan terdekat lebih awal.",
        "jika i == 5 mulai\n  berhenti\nselesai",
    ),
    SyntaxNote(
        "lanjut", "continue",
        "Melewati sisa badan perulangan dan lanjut ke iterasi berikutnya.",
        "jika i == 5 mulai\n  lanjut\nselesai",
    ),
    SyntaxNote(
        "kelas", "class",
        "Mendefinisikan kelas. Induk ditulis dalam tanda kurung; "
        "opsi seperti metaclass ditulis 'kunci = nilai'.",
        "kelas Orang(Objek) mulai\n  ...\nselesai",
    ),
    SyntaxNote(
        "ini", "self",
        "Referensi ke objek saat ini di dalam metode kelas.",
        "ini.nama = nama",
    ),
    SyntaxNote(
        "coba", "try",
        "Blok yang kemungkinan menimbulkan exception. Harus diikuti "
        "'tangkap' dan/atau 'akhirnya'.",
        "coba mulai\n  x = 1 / 0\nselesai",
    ),
    SyntaxNote(
        "tangkap", "except",
        "Menangkap exception. Bisa diikuti tipe dan 'sebagai nama' "
        "untuk menyimpan objek error.",
        "tangkap ValueError sebagai e mulai\n  tampilkan(e)\nselesai",
    ),
    SyntaxNote(
        "tangkap*", "except*",
        "Menangkap ExceptionGroup (Python 3.11+). Penulisan sama "
        "seperti 'tangkap' dengan tanda bintang.",
        "tangkap* ValueError mulai\n  lewat\nselesai",
    ),
    SyntaxNote(
        "akhirnya", "finally",
        "Blok yang selalu dijalankan setelah 'coba', apapun hasilnya.",
        "akhirnya mulai\n  tutup(file)\nselesai",
    ),
    SyntaxNote(
        "naikkan", "raise",
        "Melempar exception. Bisa ditambah 'dari' untuk exception asal.",
        "naikkan ValueError(\"buruk\") dari e",
    ),
    SyntaxNote(
        "dengan", "with",
        "Menggunakan context manager; sumber ditutup otomatis "
        "walau terjadi exception.",
        "dengan buka(\"data.txt\") sebagai f mulai\n  ...\nselesai",
    ),
    SyntaxNote(
        "sebagai", "as",
        "Memberi nama pada hasil 'dengan', pada exception yang "
        "ditangkap, atau pada modul yang diimpor.",
        "dari math impor sqrt sebagai akar",
    ),
    SyntaxNote(
        "impor", "import",
        "Mengimpor modul ke dalam program.",
        "impor os",
    ),
    SyntaxNote(
        "dari ... impor", "from ... import",
        "Mengimpor nama tertentu dari sebuah modul.",
        "dari math impor pi, sqrt sebagai akar",
    ),
    SyntaxNote(
        "pilih", "match",
        "Percabangan berdasarkan pola nilai (Python 3.10+). "
        "Tiap alternatif ditulis dengan 'kasus'.",
        "pilih nilai mulai\n  kasus 0 mulai\n    ...\n  selesai\nselesai",
    ),
    SyntaxNote(
        "kasus", "case",
        "Satu pola dalam blok 'pilih'. Bisa ditambah penjaga 'jika' "
        "dan pola umum '_'.",
        "kasus [x, *ekor] jika x > 0 mulai\n  ...\nselesai",
    ),
    SyntaxNote(
        "tentukan", "assert",
        "Memeriksa kondisi; jika salah, menimbulkan AssertionError.",
        "tentukan umur >= 0, \"umur negatif\"",
    ),
    SyntaxNote(
        "hapus", "del",
        "Menghapus variabel, item list, atau kunci dictionary.",
        "hapus data[\"lama\"]",
    ),
    SyntaxNote(
        "lewat", "pass",
        "Pernyataan kosong sebagai placeholder blok.",
        "lewat",
    ),
    SyntaxNote(
        "global", "global",
        "Menyatakan bahwa variabel merujuk ke variabel di scope modul.",
        "global penghitung",
    ),
    SyntaxNote(
        "nonlokal", "nonlocal",
        "Menyatakan variabel berasal dari scope fungsi luar terdekat.",
        "nonlokal penghitung",
    ),
    SyntaxNote(
        "benar / salah / kosong", "True / False / None",
        "Nilai konstanta untuk boolean dan nilai kosong.",
        "aktif = benar\nhasil = kosong",
    ),
    SyntaxNote(
        "dan / atau / bukan", "and / or / not",
        "Operator logika: kedua benar, salah satu benar, dan negasi.",
        "jika aktif dan bukan kosong mulai\n  ...\nselesai",
    ),
    SyntaxNote(
        "adalah", "is",
        "Membandingkan identitas objek (bukan hanya nilainya). "
        "Bentuk negatif: 'adalah bukan'.",
        "jika x adalah kosong mulai\n  ...\nselesai",
    ),
    SyntaxNote(
        "tampilkan", "print",
        "Menulis nilai ke layar (stdout).",
        "tampilkan(f\"Nilai: {x}\")",
    ),
    SyntaxNote(
        "panjang", "len",
        "Mengembalikan jumlah unsur dari list, string, dict, dll.",
        "tampilkan(panjang(data))",
    ),
    SyntaxNote(
        "rentang", "range",
        "Membuat deretan angka, biasa dipakai bersama 'untuk'.",
        "untuk i dalam rentang(1, 10, 2) mulai\n  ...\nselesai",
    ),
    SyntaxNote(
        "masukan", "input",
        "Membaca satu baris teks dari keyboard.",
        "nama = masukan(\"Nama: \")",
    ),
    SyntaxNote(
        "teks / bilangan / desimal", "str / int / float",
        "Konversi nilai menjadi teks, bilangan bulat, atau bilangan desimal.",
        "umur = bilangan(masukan(\"Umur: \"))",
    ),
    SyntaxNote(
        "@dekorator", "@decorator",
        "Menghias fungsi atau kelas. Ditulis di baris sebelum definisi.",
        "@app.route(\"/\")\nfungsi index() mulai\n  ...\nselesai",
    ),
    SyntaxNote(
        "# komentar", "# comment",
        "Teks yang diabaikan Python; dipakai untuk catatan. "
        "Berlaku sampai akhir baris.",
        "# ini penjelasan",
    ),
)


def build_lookup() -> dict[str, SyntaxNote]:
    lookup: dict[str, SyntaxNote] = {}
    for note in SYNTAX_NOTES:
        for key in {note.sintaka, note.python}:
            for part in key.replace("...", " ").replace("/", " ").split():
                lookup.setdefault(part.strip("*: "), note)
        for word in note.sintaka.replace("/", " ").replace("...", " ").split():
            lookup.setdefault(word.strip("*: "), note)
    for word in ("mulai", "selesai"):
        lookup[word] = SYNTAX_NOTES[0]
    return lookup


HELP_LOOKUP = build_lookup()

# Kata kunci yang tidak boleh dianggap sebagai 'perpustakaan' di tooltip.
SINTAKA_TERMS = set(HELP_LOOKUP)


def format_note(note: SyntaxNote) -> str:
    return (
        f"{note.sintaka}   =   {note.python}\n\n"
        f"{note.desc}\n\n"
        f"Contoh:\n{note.example}"
    )
