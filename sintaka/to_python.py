"""Sintaka -> Python.

Lexer memakai ``tokenize`` dari Python (syntax Sintaka sengaja dibuat
tokenizable), lalu kata kunci diterjemahkan dan ``mulai``/``selesai``
dipakai untuk membangun kembali indentasi blok.
"""

from __future__ import annotations

import ast
import io
import tokenize
from tokenize import TokenInfo

from .errors import ConversionError
from .keywords import BLOCK_CLOSE, BLOCK_OPEN, SINTAKA_TO_PY
from .token_text import join_tokens

_SKIP = {
    tokenize.ENCODING,
    tokenize.INDENT,
    tokenize.DEDENT,
    tokenize.ENDMARKER,
}


def _statements(source: str) -> list[list[TokenInfo]]:
    """Kelompokkan token menjadi satu baris logika per entri."""
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, IndentationError) as exc:
        line = getattr(exc, "args", [None, (0, 0)])[1][0]
        raise ConversionError(str(exc), line or None) from exc

    statements: list[list[TokenInfo]] = []
    current: list[TokenInfo] = []
    for token in tokens:
        kind = token.type
        if kind in _SKIP:
            continue
        if kind == tokenize.COMMENT:
            if any(t.type != tokenize.COMMENT for t in current):
                current.append(token)
            else:
                if current:
                    statements.append(current)
                    current = []
                statements.append([token])
            continue
        if kind in (tokenize.NEWLINE, tokenize.NL):
            if current:
                statements.append(current)
                current = []
            continue
        current.append(token)
    if current:
        statements.append(current)
    return statements


def _untokenize_line(tokens: list[TokenInfo]) -> str:
    """Satukan token satu baris sambil menjaga spasi aslinya.

    Kolom dihitung ulang karena panjang kata kunci bisa berubah
    (``impor`` -> ``import``), sehingga memakai kolom asli akan bertabrakan.
    """
    return join_tokens(tokens)


def _merge_multi_word(tokens: list[TokenInfo]) -> list[TokenInfo]:
    """``lain jika`` -> satu token ``elif`` sebelum diterjemahkan."""
    result: list[TokenInfo] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        nxt = tokens[index + 1] if index + 1 < len(tokens) else None
        if (
            token.type == tokenize.NAME
            and token.string == "lain"
            and nxt is not None
            and nxt.type == tokenize.NAME
            and nxt.string == "jika"
        ):
            result.append(token._replace(string="lain jika", end=nxt.end))
            index += 2
        else:
            result.append(token)
            index += 1
    return result


def to_python(source: str) -> tuple[str, list[str]]:
    """Terjemahkan source Sintaka ke Python.

    Returns:
        (hasil, daftar_peringatan)
    """
    if not source.strip():
        return "", []

    depth = 0
    output: list[str] = []
    warnings: list[str] = []

    for statement in _statements(source):
        comment_tokens = [t for t in statement if t.type == tokenize.COMMENT]
        code = [t for t in statement if t.type != tokenize.COMMENT]
        if not code:
            for token in comment_tokens:
                output.append("    " * depth + token.string)
            continue

        closing = 0
        close_line = None
        while code and code[0].type == tokenize.NAME and code[0].string == BLOCK_CLOSE:
            if close_line is None:
                close_line = code[0].start[0]
            closing += 1
            code.pop(0)
        if closing > depth:
            raise ConversionError("'selesai' tidak seimbang dengan 'mulai'", close_line)
        depth -= closing

        opening = 0
        while code and code[-1].type == tokenize.NAME and code[-1].string == BLOCK_OPEN:
            opening += 1
            code.pop()

        translated: list[TokenInfo] = []
        for token in _merge_multi_word(code):
            if token.type != tokenize.NAME:
                translated.append(token)
                continue
            word = token.string
            if word in SINTAKA_TO_PY:
                token = token._replace(string=SINTAKA_TO_PY[word])
            elif word in (BLOCK_OPEN, BLOCK_CLOSE):
                warnings.append(f"Baris {token.start[0]}: penanda blok '{word}' di luar posisi")
                continue
            translated.append(token)

        text = _untokenize_line(translated) if translated else ""
        if text and opening:
            text += ":"
        if text:
            output.append("    " * depth + text)
        # Komentar ditulis terpisah: ': ' tidak boleh ditempatkan setelah '#',
        # dan komentar pada baris 'selesai' tidak boleh hilang.
        for token in comment_tokens:
            output.append("    " * depth + token.string)
        depth += opening

    if depth:
        raise ConversionError(f"{depth} blok belum ditutup dengan 'selesai'")

    python_source = "\n".join(output)
    if python_source:
        python_source += "\n"

    try:
        ast.parse(python_source)
    except SyntaxError as exc:
        raise ConversionError(exc.msg or "SyntaxError", exc.lineno) from exc
    return python_source, warnings
