"""Menjalankan kode Sintaka/Python di proses terpisah."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass

from .to_python import to_python

DEFAULT_TIMEOUT = 10.0


@dataclass
class RunResult:
    stdout: str
    stderr: str
    returncode: int | None
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return not self.timed_out and self.returncode == 0


def prepare_source(source: str, language: str) -> str:
    """Kembalikan kode Python yang siap dijalankan."""
    if language == "sintaka":
        python_source, _ = to_python(source)
        return python_source
    return source


def run_source(source: str, timeout: float = DEFAULT_TIMEOUT) -> RunResult:
    """Jalankan kode Python dengan batas waktu.

    ``input()`` tidak didukung: stdin di-set ke /dev/null agar proses
    tidak menggantung UI.
    """
    descriptor, path = tempfile.mkstemp(prefix="sintaka_", suffix=".py")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(source)
        process = subprocess.Popen(
            [sys.executable, "-u", "-B", path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        try:
            stdout, stderr = process.communicate(timeout=timeout)
            return RunResult(stdout, stderr, process.returncode)
        except subprocess.TimeoutExpired:
            process.kill()
            stdout, stderr = process.communicate()
            return RunResult(stdout, stderr, process.returncode, timed_out=True)
    finally:
        if os.path.exists(path):
            os.unlink(path)
