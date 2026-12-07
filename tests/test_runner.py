"""Tes untuk menjalankan kode."""

from __future__ import annotations

import unittest

from sintaka.runner import prepare_source, run_source


class RunnerTest(unittest.TestCase):
    def test_prepare_source(self):
        self.assertEqual(prepare_source('print("x")\n', "python"), 'print("x")\n')
        self.assertEqual(prepare_source('tampilkan("x")\n', "sintaka"), 'print("x")\n')

    def test_run_success(self):
        result = run_source('print("halo")\nprint(1 + 2)\n')
        self.assertTrue(result.ok)
        self.assertEqual(result.stdout, "halo\n3\n")
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.returncode, 0)

    def test_run_error(self):
        result = run_source('import sys\nsys.stderr.write("gagal\\n")\nraise SystemExit(2)\n')
        self.assertFalse(result.ok)
        self.assertEqual(result.returncode, 2)
        self.assertIn("gagal", result.stderr)

    def test_timeout(self):
        result = run_source("import time\ntime.sleep(5)\n", timeout=0.4)
        self.assertTrue(result.timed_out)
        self.assertFalse(result.ok)


if __name__ == "__main__":
    unittest.main(verbosity=2)
