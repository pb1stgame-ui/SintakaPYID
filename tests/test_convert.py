"""Tes round-trip Python -> Sintaka -> Python."""

from __future__ import annotations

import ast
import unittest

from sintaka import ConversionError, to_python, to_sintaka

CASES = {
    "sederhana": """
x = 1
y = x + 2
print(y)
""",
    "kontrol": """
def cek(n):
    if n > 10:
        return "besar"
    elif n > 5:
        return "sedang"
    else:
        return "kecil"

for i in range(3):
    while True:
        break
    else:
        continue
""",
    "struktur_data": """
data = {"a": [1, 2], "b": (3, 4)}
nilai = {k: v[0] for k, v in data.items() if v}
gen = (x*x for x in range(5))
y = data["a"][-1] + (1 if nilai else 0)
""",
    "fungsi_lanjutan": """
@decorator
def fun(a: int, b=2, *args, c=3, **kwargs) -> str:
    return f"{a} {b} {args} {c} {kwargs}"

lam = lambda x, y=1: x + y
""",
    "kelas_exception": """
class Orang:
    def __init__(self, nama):
        self.nama = nama

    def sapa(self):
        return "Halo " + self.nama

try:
    raise ValueError("x")
except ValueError as e:
    print(e)
finally:
    pass
""",
    "with_match_async": """
async def utama():
    with open("a") as f:
        async for baris in f:
            match baris:
                case "":
                    continue
                case [x, *ekor]:
                    print(x, ekor)
                case _:
                    await proses(baris)
""",
    "try_star": """
try:
    nilai = 1
except* ValueError:
    print(" ValueError")
except* TypeError:
    pass
""",
    "posonly": """
def f(a, b, /, c, *, d):
    return a + b + c + d
""",
    "type_params": """
def f[T: int, *Ts, **P](x: T) -> T:
    return x
""",
    "komentar_blok": """
if a:  # kepala if
    x = 1  # isi
# sebelum elif
elif b:  # kepala elif
    x = 2
# sebelum else
else:  # kepala else
    x = 3
try:  # kepala try
    pass
# sebelum except
except ValueError:  # kepala except
    pass
# sebelum finally
finally:  # kepala finally
    pass
""",
    "komentar": """
# komentar atas
x = 1  # komentar samping

def f():
    # di dalam fungsi
    return x
""",
    "operator": """
a = not (True and False) or None
b = 1 is not None
c = "x" not in "xyz"
d = (n := 10)
del a
assert b, "pesan"
""",
}


class RoundTripTest(unittest.TestCase):
    def test_roundtrip(self):
        for name, source in CASES.items():
            with self.subTest(case=name):
                sintaka, warnings = to_sintaka(source)
                self.assertEqual(warnings, [], warnings)
                python, warnings = to_python(sintaka)
                self.assertEqual(warnings, [], warnings)
                self.assertEqual(
                    ast.dump(ast.parse(source)),
                    ast.dump(ast.parse(python)),
                    f"\n--- Sintaka ---\n{sintaka}\n--- Python ---\n{python}",
                )

    def test_blok_seimbang(self):
        for name, source in CASES.items():
            with self.subTest(case=name):
                sintaka, _ = to_sintaka(source)
                self.assertEqual(sintaka.count(" mulai"), sintaka.count("selesai\n"))

    def test_kata_kunci_diterjemahkan(self):
        sintaka, _ = to_sintaka("def f(x):\n    if x:\n        return True\n    return None\n")
        for word in ("fungsi", "jika", "kembalikan", "benar", "kosong", "mulai", "selesai"):
            self.assertIn(word, sintaka)

    def test_komentar_tetap_ada(self):
        sintaka, _ = to_sintaka("# halo\nx = 1\n")
        self.assertIn("# halo", sintaka)
        python, _ = to_python(sintaka)
        self.assertIn("# halo", python)

    def test_komentar_setelah_penanda_blok(self):
        source = (
            "fungsi f() mulai  # kepala\n"
            "  lewat\n"
            "selesai  # penutup\n"
            "# setelah fungsi\n"
            "x = 1\n"
        )
        result, warnings = to_python(source)
        self.assertEqual(warnings, [])
        self.assertIn("# kepala", result)
        self.assertIn("# penutup", result)
        self.assertIn("# setelah fungsi", result)
        self.assertEqual(
            ast.dump(ast.parse("def f():\n    pass\nx = 1\n")),
            ast.dump(ast.parse(result)),
        )

    def test_fstring_newline(self):
        source = 'x = f"""baris\n nilai {a}"""\n'
        result, _ = to_python(source)
        self.assertEqual(source, result)

    def test_error_python_invalid(self):
        with self.assertRaises(ConversionError) as ctx:
            to_sintaka("def f(:\n")
        self.assertEqual(ctx.exception.line, 1)

    def test_error_sintaka_invalid(self):
        with self.assertRaises(ConversionError):
            to_python("jika x mulai\n  tampilkan(1\nselesai\n")

    def test_blok_tidak_seimbang(self):
        with self.assertRaises(ConversionError):
            to_python("jika x mulai\n  lewat\n")
        with self.assertRaises(ConversionError):
            to_python("selesai\n")

    def test_kosong(self):
        self.assertEqual(to_sintaka("")[0], "")
        self.assertEqual(to_python("   \n")[0], "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
