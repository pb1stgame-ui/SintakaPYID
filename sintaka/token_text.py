"""Menyusun kembali teks dari token tanpa memakai posisi baris asli."""

from __future__ import annotations

from tokenize import TokenInfo


def join_tokens(tokens: list[TokenInfo]) -> str:
    """Gabungkan token dengan menjaga spasi antar token.

    ``tokenize.untokenize`` menambah spasi di sekitar token yang memuat
    newline (mis. FSTRING_MIDDLE), jadi di sini jarak dihitung manual.
    """
    parts: list[str] = []
    previous: TokenInfo | None = None
    for token in tokens:
        if previous is None:
            gap = 0
        elif "\n" in previous.string or previous.end[0] != token.start[0]:
            gap = 0
        else:
            gap = max(0, token.start[1] - previous.end[1])
        parts.append(" " * gap + token.string)
        previous = token
    return "".join(parts).strip()
