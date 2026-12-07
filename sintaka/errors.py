"""Error yang dilempar saat konversi gagal."""


class ConversionError(Exception):
    """Kesalahan saat menerjemahkan Python <-> Sintaka."""

    def __init__(self, message: str, line: int | None = None):
        self.line = line
        if line is not None:
            message = f"Baris {line}: {message}"
        super().__init__(message)
