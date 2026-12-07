# SintakaPYID

Penerjemah dua arah antara **Python** dan **Sintaka**, syntax buatan berbahasa Indonesia.
Konversi Python memakai modul `ast`, sehingga seluruh konstruksi Python yang didukung
versi Python Anda ikut tercakup. Antarmuka memakai Tkinter (bawaan Python).

## Menjalankan

cd Sintaka
python3 main.py atau python main.py

Butuh Python 3.10+ (disarankan 3.11+ untuk `match`/`try*`). Tidak ada dependensi pihak ketiga.

Tombol utama:

- **Python → Sintaka** — menerjemahkan panel kiri ke panel kanan.
- **Sintaka → Python** — sebaliknya (hasil divalidasi dengan `ast.parse`).
- **Tukar**, **Contoh**, **Bersihkan**, **Buka…**, **Simpan .py**, **Simpan .snt**.
- **▶ Jalankan Python** — mengeksekusi isi panel kiri.
- **▶ Jalankan Sintaka** — menerjemahkan panel kanan ke Python lalu mengeksekusinya.
- **Penjelasan** — membuka daftar lengkap penjelasan syntax (bisa dicari).

Kedua panel juga punya:

- **Auto-indent**: menekan `Enter` setelah baris pembuka (`mulai` / `:`)
  menambah indentasi; setelah `selesai` indentasi dikurangi. `Tab` dan
  `Shift+Tab` menambah/mengurangi indentasi (juga untuk blok teks pilihan).
- **Tooltip**: arahkan mouse ke kata kunci selama ~0,5 detik untuk melihat
  padanan Python, penjelasan, dan contohnya.
- **Undo/Redo**: tombol `↶ Undo` / `↷ Redo`, menu **Edit**, atau `Ctrl+Z` /
  `Ctrl+Y` (`Ctrl+Shift+Z`). Berlaku pada panel yang sedang aktif. Riwayat
  direset saat isi panel diganti oleh konversi, buka file, atau tombol Contoh.

### Menjalankan kode (Run)

Kode dijalankan di proses Python terpisah, hasilnya (stdout/stderr) muncul di
panel **KELUARAN** di bawah editor. Proses dibatasi 10 detik lalu dihentikan
otomatis. Tombol Run dinonaktifkan saat proses masih berjalan agar UI tidak
menggantung. Kode Sintaka otomatis diterjemahkan ke Python sebelum dijalankan.

Tombol Run juga tersedia di menu **Jalankan**.

Bisa juga dipakai sebagai library:

```python
from sintaka import to_sintaka, to_python

kode_sintaka, peringatan = to_sintaka('print("halo")')
kode_python, peringatan = to_python(kode_sintaka)
```

## Grammar Sintaka

Blok dibuka dengan `mulai` dan ditutup dengan `selesai` (indentasi opsional,
emitter menulis 2 spasi). Komentar memakai `#`.

| Python | Sintaka | Python | Sintaka |
|---|---|---|---|
| `def` | `fungsi` | `self` | `ini` |
| `return` | `kembalikan` | `class` | `kelas` |
| `if` | `jika` | `try` | `coba` |
| `elif` | `lain jika` | `except` | `tangkap` |
| `else` | `lain` | `finally` | `akhirnya` |
| `for` | `untuk` | `raise` | `naikkan` |
| `in` | `dalam` | `with` | `dengan` |
| `while` | `selama` | `as` | `sebagai` |
| `break` | `berhenti` | `import` | `impor` |
| `continue` | `lanjut` | `from` | `dari` |
| `yield` | `hasilkan` | `pass` | `lewat` |
| `assert` | `tentukan` | `del` | `hapus` |
| `True` | `benar` | `and` | `dan` |
| `False` | `salah` | `or` | `atau` |
| `None` | `kosong` | `not` | `bukan` |
| `is` | `adalah` | `match` / `case` | `pilih` / `kasus` |
| `async` / `await` | `asinkron` / `tunggu` | `nonlocal` | `nonlokal` |

Fungsi bawaan yang ikut diterjemahkan: `print`→`tampilkan`, `len`→`panjang`,
`range`→`rentang`, `input`→`masukan`, `str`→`teks`, `int`→`bilangan`,
`float`→`desimal`.

### Penjelasan tiap syntax

| Sintaka | Python | Penjelasan |
|---|---|---|
| `mulai … selesai` | `:` + indentasi | Awal dan akhir blok; setiap `mulai` ditutup `selesai`. |
| `fungsi` | `def` | Definisi fungsi: `fungsi nama(param) mulai … selesai`. |
| `asinkron fungsi` | `async def` | Fungsi async; pemanggilannya memakai `tunggu`. |
| `tunggu` | `await` | Menunggu hasil fungsi async. |
| `kembalikan` | `return` | Mengakhiri fungsi dan mengirim nilai balik. |
| `hasilkan` | `yield` | Menghasilkan nilai berikutnya dari generator. |
| `jika` | `if` | Blok yang jalan jika kondisi benar. |
| `lain jika` | `elif` | Cabang alternatif setelah `jika`. |
| `lain` | `else` | Cabang saat semua kondisi salah; juga untuk `untuk`/`selama`/`coba`. |
| `untuk … dalam` | `for … in` | Perulangan atas unsur iterable. |
| `selama` | `while` | Perulangan selama kondisi benar. |
| `berhenti` | `break` | Menghentikan perulangan. |
| `lanjut` | `continue` | Lanjut ke iterasi berikutnya. |
| `kelas` | `class` | Definisi kelas; induk ditulis dalam tanda kurung. |
| `ini` | `self` | Objek saat ini di dalam metode. |
| `coba` | `try` | Blok yang mungkin memunculkan exception. |
| `tangkap` | `except` | Menangkap exception; opsional `sebagai nama`. |
| `tangkap*` | `except*` | Menangkap `ExceptionGroup` (3.11+). |
| `akhirnya` | `finally` | Selalu dijalankan setelah `coba`. |
| `naikkan` | `raise` | Melempar exception; opsional `dari …`. |
| `dengan` | `with` | Context manager; sumber ditutup otomatis. |
| `sebagai` | `as` | Menamai hasil `dengan`/`tangkap`/`impor`. |
| `impor` | `import` | Mengimpor modul. |
| `dari … impor` | `from … import` | Mengimpor nama tertentu dari modul. |
| `global` | `global` | Variabel merujuk ke scope modul. |
| `nonlokal` | `nonlocal` | Variabel berasal dari scope luar terdekat. |
| `pilih` | `match` | Percabangan berdasarkan pola (3.10+). |
| `kasus` | `case` | Satu pola dalam `pilih`; pola umum ditulis `_`. |
| `tentukan` | `assert` | Memeriksa kondisi, error jika salah. |
| `hapus` | `del` | Menghapus variabel/item/kunci. |
| `lewat` | `pass` | Pernyataan kosong placeholder. |
| `benar / salah / kosong` | `True / False / None` | Konstanta boolean dan nilai kosong. |
| `dan / atau / bukan` | `and / or / not` | Operator logika. |
| `adalah` | `is` | Perbandingan identitas objek; negasi `adalah bukan`. |
| `@dekorator` | `@decorator` | Menghias fungsi/kelas. |
| `# komentar` | `# comment` | Catatan sampai akhir baris, diabaikan Python. |
| `tampilkan` | `print` | Menulis nilai ke layar. |
| `panjang` | `len` | Jumlah unsur. |
| `rentang` | `range` | Deretan angka. |
| `masukan` | `input` | Membaca baris dari keyboard. |
| `teks / bilangan / desimal` | `str / int / float` | Konversi tipe. |

Contoh:

```python
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)
```

menjadi:

```
fungsi fib(n) mulai
  jika n < 2 mulai
    kembalikan n
  selesai
  kembalikan fib(n - 1) + fib(n - 2)
selesai
```

### Batasan

- Kata kunci Sintaka bersifat reserved: variabel Python bernama misalnya `lain`
  atau `kosong` akan ikut diterjemahkan saat kembali ke Python.
- `except*` ditulis `tangkap*`; *type parameter* Python 3.12+ (`[T: int]`,
  `[*Ts]`, `[**P]`) juga didukung.
- Konstruksi Python yang belum dikenal ditulis sebagai komentar `# belum didukung`
  dan memunculkan peringatan, bukan dibuang diam-diam.
- Komentar dipertahankan, tapi komentar sebaris diubah menjadi baris tersendiri.
- Saat dijalankan, `input()` tidak didukung (stdin diarahkan ke `/dev/null`).
- **Jalankan hanya kode yang tepercaya** — tombol Run mengeksekusi kode dengan
  hak akses user yang sama seperti `python3 berkas.py`.

## Tes

```bash
python3 -m unittest discover -s tests -v
```

## Struktur

```
main.py                  entry point UI
sintaka/
  keywords.py            tabel pemetaan dua arah
  to_sintaka.py          AST -> Sintaka
  to_python.py           Sintaka -> Python
  help.py                penjelasan syntax + tooltip
  runner.py              eksekusi kode (proses terpisah + timeout)
  app.py                 UI Tkinter
  errors.py              ConversionError
tests/test_convert.py    tes round-trip
tests/test_runner.py     tes eksekusi kode
examples/contoh.py       contoh input
```
