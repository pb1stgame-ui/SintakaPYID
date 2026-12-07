"""Python -> Sintaka.

Memakai modul ``ast`` untuk mem-parsing Python, lalu ``ast.unparse`` +
pemetaan token untuk menghasilkan syntax Sintaka. Pendekatan ini membuat
semua ekspresi (comprehension, f-string, slicing, ternary, dll.) otomatis
tercakup tanpa harus menulis renderer ekspresi sendiri.
"""

from __future__ import annotations

import ast
import io
import tokenize

from .errors import ConversionError
from .keywords import ALL_TO_SINTAKA
from .token_text import join_tokens


def map_source(src: str, mapping: dict[str, str]) -> str:
    """Ganti kata kunci dalam ``src`` memakai token, bukan regex.

    Tokenizer memastikan string dan komentar tidak ikut terganti.
    """
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except (tokenize.TokenError, IndentationError):
        return src
    result = []
    for token in tokens:
        if token.type == tokenize.NAME and token.string in mapping:
            token = token._replace(string=mapping[token.string])
        result.append(token)
    return join_tokens(result)


def map_name(name: str) -> str:
    return ALL_TO_SINTAKA.get(name, name)


def render(node: ast.AST) -> str:
    """Render node (ekspresi/pernyataan/pattern) ke Sintaka."""
    try:
        src = ast.unparse(node)
    except Exception as exc:  # pragma: no cover - node memang sudah valid
        raise ConversionError(f"Gagal merender {type(node).__name__}: {exc}") from exc
    return map_source(src, ALL_TO_SINTAKA)


class SintakaEmitter(ast.NodeVisitor):
    COMPOUND = (
        ast.FunctionDef,
        ast.AsyncFunctionDef,
        ast.ClassDef,
        ast.If,
        ast.For,
        ast.AsyncFor,
        ast.While,
        ast.Try,
        ast.TryStar,
        ast.With,
        ast.AsyncWith,
        ast.Match,
    )

    def __init__(
        self,
        standalone: dict[int, str] | None = None,
        inline: dict[int, str] | None = None,
    ) -> None:
        self.lines: list[str] = []
        self.indent = 0
        self.warnings: list[str] = []
        self.standalone = standalone or {}
        self.inline = inline or {}
        self._emitted: set[int] = set()
        self.current_line: int | None = None

    def flush_comments_before(self, line: int | None) -> None:
        if line is None:
            return
        for comment_line in sorted(self.standalone):
            if comment_line < line and comment_line not in self._emitted:
                self.emit(self.standalone[comment_line])
                self._emitted.add(comment_line)

    @staticmethod
    def first_line(body: list[ast.stmt], fallback: ast.AST | None = None) -> int | None:
        if body:
            return getattr(body[0], "lineno", None)
        return getattr(fallback, "lineno", None)

    def inline_line(self, line: int | None) -> int | None:
        """Cari baris komentar sebaris untuk pembuka blok."""
        if line is None:
            return None
        for candidate in (line, line - 1):
            if candidate in self.inline and candidate not in self._emitted:
                return candidate
        return None

    def visit(self, node: ast.AST) -> None:
        line = getattr(node, "lineno", None)
        if isinstance(node, ast.stmt) and line is not None:
            self.current_line = line
            self.flush_comments_before(line)
            result = super().visit(node)
            if (
                line in self.inline
                and line not in self._emitted
                and not isinstance(node, self.COMPOUND)
            ):
                self.emit(self.inline[line])
                self._emitted.add(line)
            return result
        return super().visit(node)

    def finish_comments(self) -> None:
        for line in sorted(self.standalone):
            if line not in self._emitted:
                self.emit(self.standalone[line])
                self._emitted.add(line)

    # ------------------------------------------------------------------ util
    def emit(self, text: str) -> None:
        prefix = "  " * self.indent
        self.lines.append(prefix + text.replace("\n", "\n" + prefix))

    def warn(self, message: str, node: ast.AST | None = None) -> None:
        line = getattr(node, "lineno", None)
        if line is not None:
            message = f"Baris {line}: {message}"
        self.warnings.append(message)

    def block(self, header: str, body: list[ast.stmt], line: int | None = None) -> None:
        if line is not None:
            self.flush_comments_before(line)
            self.current_line = line
        self.emit(f"{header} mulai")
        self.indent += 1
        line = self.current_line
        # Komentar sebaris pada baris pembuka (`else:`, `finally:`, ...)
        # menempel pada baris pertama badan di AST.
        inline_line = self.inline_line(line)
        if inline_line is not None:
            self.emit(self.inline[inline_line])
            self._emitted.add(inline_line)
        for statement in body:
            self.visit(statement)
        self.indent -= 1
        self.emit("selesai")

    def args(self, node: ast.arguments) -> str:
        parts: list[str] = []
        positional = node.posonlyargs + node.args
        defaults = list(node.defaults)
        first_default = len(positional) - len(defaults)

        for index, arg in enumerate(positional):
            text = map_name(arg.arg)
            if arg.annotation is not None:
                text += ": " + render(arg.annotation)
            if index >= first_default:
                text += " = " + render(defaults[index - first_default])
            parts.append(text)
            if node.posonlyargs and index == len(node.posonlyargs) - 1:
                parts.append("/")

        if node.vararg is not None:
            text = "*" + map_name(node.vararg.arg)
            if node.vararg.annotation is not None:
                text += ": " + render(node.vararg.annotation)
            parts.append(text)
        elif node.kwonlyargs:
            parts.append("*")

        for arg, default in zip(node.kwonlyargs, node.kw_defaults):
            text = map_name(arg.arg)
            if arg.annotation is not None:
                text += ": " + render(arg.annotation)
            if default is not None:
                text += " = " + render(default)
            parts.append(text)

        if node.kwarg is not None:
            text = "**" + map_name(node.kwarg.arg)
            if node.kwarg.annotation is not None:
                text += ": " + render(node.kwarg.annotation)
            parts.append(text)

        return ", ".join(parts)

    def type_params(self, node: ast.AST) -> str:
        params = getattr(node, "type_params", None)
        if not params:
            return ""
        names = []
        for param in params:
            name = map_name(getattr(param, "name", "?"))
            if isinstance(param, ast.TypeVarTuple):
                name = "*" + name
            elif isinstance(param, ast.ParamSpec):
                name = "**" + name
            if getattr(param, "bound", None) is not None:
                name += ": " + render(param.bound)
            if getattr(param, "default_value", None) is not None:
                name += " = " + render(param.default_value)
            names.append(name)
        return "[" + ", ".join(names) + "]"

    # -------------------------------------------------------------- compound
    def visit_Module(self, node: ast.Module) -> None:
        for statement in node.body:
            self.visit(statement)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.function(node, "fungsi")

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.function(node, "asinkron fungsi")

    def function(self, node: ast.AST, keyword: str) -> None:
        for decorator in node.decorator_list:
            self.emit("@" + render(decorator))
        header = f"{keyword} {map_name(node.name)}{self.type_params(node)}({self.args(node.args)})"
        if node.returns is not None:
            header += " -> " + render(node.returns)
        self.block(header, node.body, node.lineno)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for decorator in node.decorator_list:
            self.emit("@" + render(decorator))
        bases = [render(base) for base in node.bases]
        bases += [f"{map_name(k.arg)} = {render(k.value)}" if k.arg else f"**{render(k.value)}"
                  for k in node.keywords]
        header = f"kelas {map_name(node.name)}{self.type_params(node)}"
        if bases:
            header += "(" + ", ".join(bases) + ")"
        self.block(header, node.body, node.lineno)

    def visit_If(self, node: ast.If, keyword: str = "jika") -> None:
        # Dipanggil langsung untuk 'lain jika', jadi flush di sini juga perlu.
        self.current_line = node.lineno
        self.flush_comments_before(node.lineno)
        self.block(f"{keyword} {render(node.test)}", node.body, node.lineno)
        if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
            self.visit_If(node.orelse[0], "lain jika")
        elif node.orelse:
            self.block("lain", node.orelse, self.first_line(node.orelse))

    def visit_For(self, node: ast.For, keyword: str = "untuk") -> None:
        self._loop(keyword, node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        self._loop("asinkron untuk", node)

    def _loop(self, keyword: str, node: ast.AST) -> None:
        self.block(f"{keyword} {render(node.target)} dalam {render(node.iter)}",
                   node.body, node.lineno)
        if node.orelse:
            self.block("lain", node.orelse, self.first_line(node.orelse))

    def visit_While(self, node: ast.While) -> None:
        self.block(f"selama {render(node.test)}", node.body, node.lineno)
        if node.orelse:
            self.block("lain", node.orelse, self.first_line(node.orelse))

    def visit_Try(self, node: ast.Try) -> None:
        self.try_statement(node, "coba")

    def visit_TryStar(self, node: ast.TryStar) -> None:
        # Python memakai `try:` + `except*` (bukan `try*`).
        self.try_statement(node, "coba")

    def try_statement(self, node: ast.AST, keyword: str) -> None:
        self.block(keyword, node.body, node.lineno)
        for handler in node.handlers:
            header = "tangkap*" if isinstance(node, ast.TryStar) else "tangkap"
            if handler.type is not None:
                header += " " + render(handler.type)
            if handler.name:
                header += " sebagai " + map_name(handler.name)
            self.block(header.strip(), handler.body, handler.lineno)
        if node.orelse:
            self.block("lain", node.orelse, self.first_line(node.orelse))
        if node.finalbody:
            self.block("akhirnya", node.finalbody, self.first_line(node.finalbody))

    def visit_With(self, node: ast.With, keyword: str = "dengan") -> None:
        self.with_statement(node, keyword)

    def visit_AsyncWith(self, node: ast.AsyncWith) -> None:
        self.with_statement(node, "asinkron dengan")

    def with_statement(self, node: ast.AST, keyword: str) -> None:
        items = []
        for item in node.items:
            text = render(item.context_expr)
            if item.optional_vars is not None:
                text += " sebagai " + render(item.optional_vars)
            items.append(text)
        self.block(f"{keyword} {', '.join(items)}", node.body, node.lineno)

    def visit_Match(self, node: ast.Match) -> None:
        self.flush_comments_before(node.lineno)
        self.current_line = node.lineno
        self.emit(f"pilih {render(node.subject)} mulai")
        self.indent += 1
        line = self.current_line
        if line in self.inline and line not in self._emitted:
            self.emit(self.inline[line])
            self._emitted.add(line)
        for case in node.cases:
            case_line = getattr(case.pattern, "lineno", None) or self.first_line(case.body)
            self.flush_comments_before(case_line)
            self.current_line = case_line
            header = "kasus " + render(case.pattern)
            if case.guard is not None:
                header += " jika " + render(case.guard)
            self.emit(header + " mulai")
            self.indent += 1
            inline_line = self.inline_line(case_line)
            if inline_line is not None:
                self.emit(self.inline[inline_line])
                self._emitted.add(inline_line)
            for statement in case.body:
                self.visit(statement)
            self.indent -= 1
            self.emit("selesai")
        self.indent -= 1
        self.emit("selesai")

    # ----------------------------------------------------------------- fallback
    def generic_visit(self, node: ast.AST) -> None:
        if isinstance(node, ast.stmt):
            try:
                self.emit(render(node))
            except ConversionError as exc:
                self.warn(str(exc), node)
                self.emit(f"# belum didukung: {type(node).__name__}")
        else:
            super().generic_visit(node)


def collect_comments(source: str) -> tuple[dict[int, str], dict[int, str]]:
    """Ambil komentar yang dibuang oleh ``ast.parse``."""
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, IndentationError):
        return {}, {}
    code_lines = {
        token.start[0]
        for token in tokens
        if token.type
        not in (
            tokenize.COMMENT,
            tokenize.NL,
            tokenize.NEWLINE,
            tokenize.INDENT,
            tokenize.DEDENT,
            tokenize.ENCODING,
            tokenize.ENDMARKER,
        )
    }
    standalone: dict[int, str] = {}
    inline: dict[int, str] = {}
    for token in tokens:
        if token.type == tokenize.COMMENT:
            if token.start[0] in code_lines:
                inline[token.start[0]] = token.string
            else:
                standalone[token.start[0]] = token.string
    return standalone, inline


def to_sintaka(source: str) -> tuple[str, list[str]]:
    """Terjemahkan source Python ke Sintaka.

    Returns:
        (hasil, daftar_peringatan)
    """
    if not source.strip():
        return "", []
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise ConversionError(exc.msg or "SyntaxError", exc.lineno) from exc
    standalone, inline = collect_comments(source)
    emitter = SintakaEmitter(standalone, inline)
    emitter.visit(tree)
    emitter.finish_comments()
    text = "\n".join(emitter.lines)
    if text:
        text += "\n"
    return text, emitter.warnings
