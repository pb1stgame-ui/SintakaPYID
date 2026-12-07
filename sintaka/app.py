"""Antarmuka Tkinter untuk Sintaka."""

from __future__ import annotations

import queue
import re
import threading
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .errors import ConversionError
from .help import HELP_LOOKUP, SYNTAX_NOTES, format_note
from .keywords import PYTHON_KEYWORDS, SINTAKA_KEYWORDS
from .runner import DEFAULT_TIMEOUT, RunResult, prepare_source, run_source
from .to_python import to_python
from .to_sintaka import to_sintaka

EXAMPLE = '''# Contoh: coba tombol "Python -> Sintaka"
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)

angka = [i for i in range(10) if i % 2 == 0]
print(f"Fibonacci: {[fib(i) for i in angka]}")
'''

_TOKEN_RE = re.compile(
    r'(#[^\n]*)'                                  # komentar
    r'|("""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\''      # string triple
    r'|[fFrRbBuU]*"(?:\\.|[^"\\])*"'
    r"|[fFrRbBuU]*'(?:\\.|[^'\\])*')"            # string biasa
    r'|(\b\d+(?:\.\d+)?\b)'                       # angka
    r'|([A-Za-z_]\w*)'                            # identifier
)


class CodeEditor(ttk.Frame):
    """Text widget sederhana dengan nomor baris dan highlight."""

    def __init__(
        self,
        master: tk.Misc,
        keywords: set[str],
        *,
        language: str = "python",
        readonly: bool = False,
    ) -> None:
        super().__init__(master)
        self.keywords = keywords
        self.language = language
        self.indent_size = 2 if language == "sintaka" else 4
        self._tip_after: str | None = None
        self._tip_hide_after: str | None = None
        self._tip_window: tk.Toplevel | None = None
        font = tkfont.Font(family="DejaVu Sans Mono", size=11)
        fallback = tkfont.Font(family="Courier", size=11)
        self.font = font if "DejaVu Sans Mono" in font.actual("family") else fallback

        self.gutter = tk.Text(
            self, width=4, font=self.font, foreground="#6c7086",
            background="#181825", relief="flat", state="disabled",
            takefocus=0, highlightthickness=0, padx=4,
        )
        self.text = tk.Text(
            self, font=self.font, wrap="none", undo=True,
            foreground="#cdd6f4", background="#1e1e2e",
            insertbackground="#cdd6f4", selectbackground="#45475a",
            relief="flat", borderwidth=6,
        )
        self.scrollbar = ttk.Scrollbar(self, orient="vertical")
        self.text.configure(yscrollcommand=self._on_text_scroll)
        self.gutter.configure(yscrollcommand=self._on_text_scroll)
        self.scrollbar.configure(command=self._on_scrollbar)

        self.gutter.grid(row=0, column=0, sticky="nsew")
        self.text.grid(row=0, column=1, sticky="nsew")
        self.scrollbar.grid(row=0, column=2, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)

        for tag, color in (
            ("keyword", "#cba6f7"),
            ("string", "#a6e3a1"),
            ("comment", "#6c7086"),
            ("number", "#fab387"),
        ):
            self.text.tag_configure(tag, foreground=color)

        if readonly:
            self.text.configure(state="disabled")
        self.text.bind("<KeyRelease>", lambda _: self.refresh())
        self.text.bind("<ButtonRelease-1>", lambda _: self.refresh())
        self.text.bind("<Return>", self._on_return)
        self.text.bind("<Tab>", self._on_tab)
        self.text.bind("<Shift-Tab>", self._on_shift_tab)
        self.text.bind("<Control-z>", self._undo_key)
        self.text.bind("<Control-Shift-Z>", self._redo_key)
        self.text.bind("<Control-y>", self._redo_key)
        self.text.bind("<Motion>", self._on_motion)
        self.text.bind("<Leave>", lambda _: self._hide_tip())
        self.refresh()

    # ------------------------------------------------------------------ util
    def _on_scrollbar(self, *args) -> None:
        self.text.yview(*args)
        self.gutter.yview(*args)

    def _on_text_scroll(self, first: str, last: str) -> None:
        self.scrollbar.set(first, last)
        self.gutter.yview_moveto(first)

    # ------------------------------------------------------------ auto-indent
    def _line_info(self, index: str) -> tuple[str, str]:
        """(baris sampai kursor, indentasi) pada posisi ``index``."""
        row = int(self.text.index(index).split(".")[0])
        before = self.text.get(f"{row}.0", self.text.index(index))
        indent = before[: len(before) - len(before.lstrip())]
        return before, indent

    def _is_opener(self, stripped: str) -> bool:
        if self.language == "sintaka":
            return stripped.endswith(" mulai") or stripped in {"mulai", "kasus"}
        return stripped.endswith(":") and not stripped.endswith("::")

    def _is_closer(self, stripped: str) -> bool:
        return self.language == "sintaka" and stripped.split(" ", 1)[0] == "selesai"

    def _on_return(self, event: tk.Event) -> str:
        if self.text.tag_ranges("sel"):
            self.text.delete("sel.first", "sel.last")
        before, indent = self._line_info("insert")
        # Komentar sebaris tidak boleh menghalangi deteksi pembuka blok.
        stripped = before.split("#", 1)[0].strip()
        if self._is_closer(stripped):
            indent = indent[: max(0, len(indent) - self.indent_size)]
        if self._is_opener(stripped):
            indent += " " * self.indent_size
        self.text.insert("insert", "\n" + indent)
        self._hide_tip()
        self.refresh()
        return "break"

    def _change_indent(self, row: int, direction: int) -> None:
        start = f"{row}.0"
        line = self.text.get(start, f"{row}.end")
        if direction > 0:
            self.text.insert(start, " " * self.indent_size)
            return
        width = len(line) - len(line.lstrip())
        remove = min(width, self.indent_size)
        if remove:
            self.text.delete(start, f"{row}.{remove}")

    def _on_tab(self, event: tk.Event) -> str:
        if self.text.tag_ranges("sel"):
            first = int(self.text.index("sel.first").split(".")[0])
            last = int(self.text.index("sel.last").split(".")[0])
            for row in range(first, last + 1):
                self._change_indent(row, 1)
        else:
            self.text.insert("insert", " " * self.indent_size)
        self.refresh()
        return "break"

    def _on_shift_tab(self, event: tk.Event) -> str:
        if self.text.tag_ranges("sel"):
            first = int(self.text.index("sel.first").split(".")[0])
            last = int(self.text.index("sel.last").split(".")[0])
            for row in range(first, last + 1):
                self._change_indent(row, -1)
        else:
            row = int(self.text.index("insert").split(".")[0])
            self._change_indent(row, -1)
        self.refresh()
        return "break"

    # -------------------------------------------------------------- tooltip
    def _on_motion(self, event: tk.Event) -> None:
        if self._tip_after:
            self.after_cancel(self._tip_after)
        x, y = event.x, event.y
        self._tip_after = self.after(350, lambda: self._show_tip(x, y))

    def _index_at(self, x: int, y: int) -> str | None:
        """Posisi karakter pada koordinat widget (fallback bila '@' gagal)."""
        try:
            return self.text.index(f"@{x} {y}")
        except tk.TclError:
            pass
        font = tkfont.Font(font=self.text.cget("font"))
        last_row = int(self.text.index("end-1c").split(".")[0])
        for row in range(1, last_row + 1):
            box = self.text.bbox(f"{row}.0")
            if box is None:
                continue
            bx, by, _, height = box
            if not (by <= y < by + height):
                continue
            line = self.text.get(f"{row}.0", f"{row}.end")
            prefix = ""
            for column, char in enumerate(line):
                if bx + font.measure(prefix + char) > x:
                    return f"{row}.{column}"
                prefix += char
            return f"{row}.{len(line)}"
        return None

    def _show_tip(self, x: int, y: int) -> None:
        self._tip_after = None
        index = self._index_at(x, y)
        if index is None:
            self._hide_tip()
            return
        row, column = (int(part) for part in index.split("."))
        line = self.text.get(f"{row}.0", f"{row}.end")
        if column >= len(line):
            self._hide_tip()
            return
        start = column
        while start > 0 and (line[start - 1].isalnum() or line[start - 1] == "_"):
            start -= 1
        end = column
        while end < len(line) and (line[end].isalnum() or line[end] == "_"):
            end += 1
        note = HELP_LOOKUP.get(line[start:end])
        if note is None:
            self._hide_tip()
            return

        self._hide_tip()
        tip = tk.Toplevel(self)
        tip.withdraw()
        tip.overrideredirect(True)
        tk.Label(
            tip,
            text=format_note(note),
            justify="left",
            background="#252526",
            foreground="#e6e6e6",
            font=("DejaVu Sans", 10),
            padx=8,
            pady=6,
            borderwidth=1,
            relief="solid",
        ).pack()
        tip.update_idletasks()
        tip.geometry(f"+{self.text.winfo_rootx() + x + 18}+{self.text.winfo_rooty() + y + 18}")
        tip.deiconify()
        tip.lift()
        self._tip_window = tip
        self._tip_hide_after = self.after(6000, self._hide_tip)

    def _hide_tip(self) -> None:
        for attr in ("_tip_after", "_tip_hide_after"):
            timer = getattr(self, attr, None)
            if timer:
                self.after_cancel(timer)
                setattr(self, attr, None)
        if self._tip_window is not None:
            self._tip_window.destroy()
            self._tip_window = None

    def undo(self) -> bool:
        try:
            self.text.edit_undo()
        except tk.TclError:
            return False
        self.refresh()
        return True

    def redo(self) -> bool:
        try:
            self.text.edit_redo()
        except tk.TclError:
            return False
        self.refresh()
        return True

    def _undo_key(self, event: tk.Event) -> str:
        self.undo()
        return "break"

    def _redo_key(self, event: tk.Event) -> str:
        self.redo()
        return "break"

    def get_text(self) -> str:
        return self.text.get("1.0", "end-1c")

    def set_text(self, value: str) -> None:
        state = self.text.cget("state")
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value.rstrip("\n"))
        # Penggantian seluruh isi (konversi, buka file, contoh) bukan bagian
        # dari riwayat ketikan pengguna.
        self.text.edit_reset()
        self.text.configure(state=state)
        self.refresh()

    def refresh(self) -> None:
        content = self.get_text()
        count = content.count("\n") + 1
        numbers = "\n".join(str(i) for i in range(1, count + 1))
        self.gutter.configure(state="normal")
        self.gutter.delete("1.0", "end")
        self.gutter.insert("1.0", numbers)
        self.gutter.configure(state="disabled")

        self.text.tag_remove("keyword", "1.0", "end")
        self.text.tag_remove("string", "1.0", "end")
        self.text.tag_remove("comment", "1.0", "end")
        self.text.tag_remove("number", "1.0", "end")
        for match in _TOKEN_RE.finditer(content):
            comment, string, number, word = match.groups()
            if comment:
                tag = "comment"
            elif string:
                tag = "string"
            elif number:
                tag = "number"
            elif word and word in self.keywords:
                tag = "keyword"
            else:
                continue
            self.text.tag_add(
                tag,
                f"1.0+{match.start()}c",
                f"1.0+{match.end()}c",
            )


class OutputPanel(ttk.Frame):
    """Area keluaran program yang dijalankan."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.text = tk.Text(
            self, wrap="word", height=8, font=("DejaVu Sans Mono", 10),
            foreground="#cdd6f4", background="#11111b",
            relief="flat", borderwidth=6, state="disabled",
        )
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.text.tag_configure("info", foreground="#89b4fa")
        self.text.tag_configure("error", foreground="#f38ba8")
        self.text.tag_configure("ok", foreground="#a6e3a1")

    def clear(self) -> None:
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")

    def write(self, content: str, tag: str | None = None) -> None:
        if not content:
            return
        self.text.configure(state="normal")
        self.text.insert("end", content, tag if tag else ())
        self.text.see("end")
        self.text.configure(state="disabled")


class HelpWindow(tk.Toplevel):
    """Jendela pencarian penjelasan untuk tiap syntax."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.title("Penjelasan Syntax Sintaka")
        self.geometry("820x560")
        self.minsize(560, 360)
        self.transient(master)

        top = ttk.Frame(self, padding=(8, 8))
        top.pack(side="top", fill="x")
        ttk.Label(top, text="Cari:").pack(side="left")
        self.search = tk.StringVar()
        entry = ttk.Entry(top, textvariable=self.search)
        entry.pack(side="left", fill="x", expand=True, padx=(6, 0))
        self.search.trace_add("write", lambda *_: self.populate())
        entry.focus_set()

        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.pack(side="top", fill="both", expand=True, padx=8, pady=(0, 8))

        left = ttk.Frame(paned)
        right = ttk.Frame(paned)
        self.tree = ttk.Treeview(left, columns=("sintaka", "python"), show="headings")
        self.tree.heading("sintaka", text="Sintaka")
        self.tree.heading("python", text="Python")
        self.tree.column("sintaka", width=210, anchor="w")
        self.tree.column("python", width=150, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")

        self.detail = tk.Text(
            right, wrap="word", font=("DejaVu Sans", 11),
            background="#1e1e2e", foreground="#cdd6f4",
            relief="flat", borderwidth=8,
        )
        self.detail.pack(side="top", fill="both", expand=True)
        self.detail.configure(state="disabled")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        paned.add(left, weight=1)
        paned.add(right, weight=2)
        self.populate()
        if self.tree.get_children():
            self.tree.selection_set(self.tree.get_children()[0])
            self.on_select()

    def populate(self) -> None:
        query = self.search.get().strip().lower()
        self.tree.delete(*self.tree.get_children())
        for index, note in enumerate(SYNTAX_NOTES):
            haystack = f"{note.sintaka} {note.python} {note.desc}".lower()
            if query and query not in haystack:
                continue
            self.tree.insert("", "end", iid=str(index), values=(note.sintaka, note.python))

    def on_select(self, event=None) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        note = SYNTAX_NOTES[int(selected[0])]
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("1.0", format_note(note))
        self.detail.configure(state="disabled")


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Sintaka — Python ⇄ Sintaka")
        self.geometry("1100x720")
        self.minsize(760, 460)

        self.status = tk.StringVar(
            value="Siap. Enter menyesuaikan indentasi; arahkan mouse ke kata kunci untuk penjelasan."
        )
        self._help_window: HelpWindow | None = None
        self._active_editor: CodeEditor | None = None
        self._build_menu()
        self._build_widgets()
        self.py_editor.set_text(EXAMPLE)
        self.py_editor.text.focus_set()

    # ------------------------------------------------------------------ build
    def _build_menu(self) -> None:
        menu = tk.Menu(self)
        file_menu = tk.Menu(menu, tearoff=0)
        file_menu.add_command(label="Buka file…", command=self.open_file)
        file_menu.add_command(label="Simpan Python (.py)", command=self.save_python)
        file_menu.add_command(label="Simpan Sintaka (.snt)", command=self.save_sintaka)
        file_menu.add_separator()
        file_menu.add_command(label="Keluar", command=self.destroy)
        menu.add_cascade(label="Berkas", menu=file_menu)
        edit_menu = tk.Menu(menu, tearoff=0)
        edit_menu.add_command(label="Undo", command=self.undo, accelerator="Ctrl+Z")
        edit_menu.add_command(label="Redo", command=self.redo, accelerator="Ctrl+Y")
        menu.add_cascade(label="Edit", menu=edit_menu)
        run_menu = tk.Menu(menu, tearoff=0)
        run_menu.add_command(label="Jalankan Python", command=self.run_python)
        run_menu.add_command(label="Jalankan Sintaka", command=self.run_sintaka)
        menu.add_cascade(label="Jalankan", menu=run_menu)
        help_menu = tk.Menu(menu, tearoff=0)
        help_menu.add_command(label="Penjelasan syntax", command=self.show_help)
        help_menu.add_command(label="Tentang Sintaka", command=self.about)
        menu.add_cascade(label="Bantuan", menu=help_menu)
        self.config(menu=menu)

    def _build_widgets(self) -> None:
        toolbar = ttk.Frame(self, padding=(8, 6))
        toolbar.pack(side="top", fill="x")

        buttons = (
            ("Python → Sintaka", self.python_to_sintaka),
            ("Sintaka → Python", self.sintaka_to_python),
            ("▶ Jalankan Python", self.run_python),
            ("▶ Jalankan Sintaka", self.run_sintaka),
            ("↶ Undo", self.undo),
            ("↷ Redo", self.redo),
            ("Tukar ⇄", self.swap),
            ("Contoh", self.load_example),
            ("Penjelasan", self.show_help),
            ("Bersihkan", self.clear),
        )
        self.run_buttons: list[ttk.Button] = []
        for label, command in buttons:
            button = ttk.Button(toolbar, text=label, command=command)
            button.pack(side="left", padx=(0, 6))
            if label.startswith("▶"):
                self.run_buttons.append(button)

        ttk.Button(toolbar, text="Buka…", command=self.open_file).pack(side="right", padx=(6, 0))
        ttk.Button(toolbar, text="Simpan .snt", command=self.save_sintaka).pack(side="right")
        ttk.Button(toolbar, text="Simpan .py", command=self.save_python).pack(side="right")

        main = ttk.PanedWindow(self, orient="vertical")
        main.pack(side="top", fill="both", expand=True, padx=8, pady=(0, 6))
        paned = ttk.PanedWindow(main, orient="horizontal")

        left = ttk.Frame(paned)
        right = ttk.Frame(paned)
        ttk.Label(left, text="PYTHON  (.py)", font=("DejaVu Sans", 10, "bold")).pack(
            side="top", anchor="w", pady=(0, 4)
        )
        ttk.Label(right, text="SINTAKA  (.snt)", font=("DejaVu Sans", 10, "bold")).pack(
            side="top", anchor="w", pady=(0, 4)
        )
        self.py_editor = CodeEditor(left, PYTHON_KEYWORDS, language="python")
        self.py_editor.pack(side="top", fill="both", expand=True)
        self.snt_editor = CodeEditor(right, SINTAKA_KEYWORDS, language="sintaka")
        self.snt_editor.pack(side="top", fill="both", expand=True)
        self._active_editor = self.py_editor
        for editor in (self.py_editor, self.snt_editor):
            editor.text.bind("<FocusIn>", lambda _, e=editor: self._set_active(e))
        paned.add(left, weight=1)
        paned.add(right, weight=1)
        main.add(paned, weight=3)

        output_frame = ttk.Frame(main)
        ttk.Label(output_frame, text="KELUARAN  (OUTPUT)", font=("DejaVu Sans", 10, "bold")).pack(
            side="top", anchor="w", pady=(0, 4)
        )
        self.output = OutputPanel(output_frame)
        self.output.pack(side="top", fill="both", expand=True)
        main.add(output_frame, weight=1)

        bar = ttk.Frame(self, padding=(8, 4))
        bar.pack(side="bottom", fill="x")
        ttk.Label(bar, textvariable=self.status, anchor="w").pack(fill="x")

    # ----------------------------------------------------------------- aksi
    def _convert(
        self,
        converter,
        source: CodeEditor,
        target: CodeEditor,
        label: str,
    ) -> None:
        try:
            result, warnings = converter(source.get_text())
        except ConversionError as exc:
            self.status.set(f"Gagal {label}: {exc}")
            return
        target.set_text(result)
        if warnings:
            self.status.set(f"{label} berhasil dengan {len(warnings)} peringatan: {warnings[0]}")
        else:
            self.status.set(f"{label} berhasil.")

    def python_to_sintaka(self) -> None:
        self._convert(to_sintaka, self.py_editor, self.snt_editor, "Python → Sintaka")

    def sintaka_to_python(self) -> None:
        self._convert(to_python, self.snt_editor, self.py_editor, "Sintaka → Python")

    # ------------------------------------------------------------------ run
    def run_python(self) -> None:
        self._run(self.py_editor.get_text(), "python")

    def run_sintaka(self) -> None:
        self._run(self.snt_editor.get_text(), "sintaka")

    def _run(self, source: str, language: str) -> None:
        if not source.strip():
            self.status.set("Tidak ada kode untuk dijalankan.")
            return
        name = "Python" if language == "python" else "Sintaka → Python"
        try:
            python_source = prepare_source(source, language)
        except ConversionError as exc:
            self.output.clear()
            self.output.write(f"Gagal menyiapkan kode: {exc}\n", "error")
            self.status.set(f"Gagal menjalankan {name}: {exc}")
            return

        self.output.clear()
        self.output.write(f"=== Jalankan {name} ===\n", "info")
        self.status.set(f"Menjalankan {name}… (batas {int(DEFAULT_TIMEOUT)} detik)")
        for button in self.run_buttons:
            button.configure(state="disabled")
        results: queue.Queue[RunResult] = queue.Queue()
        threading.Thread(
            target=lambda: results.put(run_source(python_source)),
            daemon=True,
        ).start()
        self.after(100, lambda: self._poll_run(results, name))

    def _poll_run(self, results: queue.Queue[RunResult], name: str) -> None:
        try:
            result = results.get_nowait()
        except queue.Empty:
            self.after(100, lambda: self._poll_run(results, name))
            return
        for button in self.run_buttons:
            button.configure(state="normal")
        self.output.write(result.stdout)
        if result.stderr:
            self.output.write(result.stderr, "error")
        if result.timed_out:
            self.output.write(
                f"\nProses dihentikan setelah {int(DEFAULT_TIMEOUT)} detik.\n", "error"
            )
            self.status.set(f"{name}: timeout")
        elif result.ok:
            self.output.write("\n[Selesai, kode keluar 0]\n", "ok")
            self.status.set(f"{name} selesai.")
        else:
            self.output.write(f"\n[Kode keluar {result.returncode}]\n", "error")
            self.status.set(f"{name} selesai dengan kode {result.returncode}.")

    def _set_active(self, editor: CodeEditor) -> None:
        self._active_editor = editor

    def undo(self) -> None:
        editor = self._active_editor or self.py_editor
        self.status.set("Undo berhasil." if editor.undo() else "Tidak ada yang di-undo.")

    def redo(self) -> None:
        editor = self._active_editor or self.py_editor
        self.status.set("Redo berhasil." if editor.redo() else "Tidak ada yang di-redo.")

    def swap(self) -> None:
        a, b = self.py_editor.get_text(), self.snt_editor.get_text()
        self.py_editor.set_text(b)
        self.snt_editor.set_text(a)
        self.status.set("Panel ditukar.")

    def clear(self) -> None:
        self.py_editor.set_text("")
        self.snt_editor.set_text("")
        self.status.set("Panel dikosongkan.")

    def load_example(self) -> None:
        self.py_editor.set_text(EXAMPLE)
        self.status.set("Contoh dimuat. Klik 'Python → Sintaka'.")

    def open_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Buka berkas",
            filetypes=(
                ("Python", "*.py"),
                ("Sintaka", "*.snt"),
                ("Semua berkas", "*.*"),
            ),
        )
        if not path:
            return
        try:
            content = Path(path).read_text(encoding="utf-8")
        except OSError as exc:
            self.status.set(f"Gagal membuka: {exc}")
            return
        target = self.snt_editor if path.endswith(".snt") else self.py_editor
        target.set_text(content)
        self.status.set(f"Dibuka: {path}")

    def _save(self, editor: CodeEditor, suffix: str, label: str) -> None:
        path = filedialog.asksaveasfilename(
            title=f"Simpan {label}",
            defaultextension=suffix,
            filetypes=((label, f"*{suffix}"), ("Semua berkas", "*.*")),
        )
        if not path:
            return
        try:
            Path(path).write_text(editor.get_text().rstrip("\n") + "\n", encoding="utf-8")
        except OSError as exc:
            self.status.set(f"Gagal menyimpan: {exc}")
            return
        self.status.set(f"Tersimpan: {path}")

    def save_python(self) -> None:
        self._save(self.py_editor, ".py", "Python")

    def save_sintaka(self) -> None:
        self._save(self.snt_editor, ".snt", "Sintaka")

    def show_help(self) -> None:
        if self._help_window is None or not self._help_window.winfo_exists():
            self._help_window = HelpWindow(self)
            self._help_window.protocol("WM_DELETE_WINDOW", self.close_help)
        else:
            self._help_window.lift()
            self._help_window.focus_set()

    def close_help(self) -> None:
        if self._help_window is not None:
            self._help_window.destroy()
            self._help_window = None

    def about(self) -> None:
        messagebox.showinfo(
            "Tentang Sintaka",
            "Sintaka v1.0 — penerjemah Python ⇄ syntax buatan.\n\n"
            "Blok ditulis dengan 'mulai' … 'selesai'.\n"
            "Kata kunci: fungsi, jika, lain, untuk, selama, kelas, "
            "kembalikan, tampilkan, dan sebagainya.\n\n"
            "Daftar lengkap kata kunci ada di sintaka/keywords.py.",
        )


def main() -> None:
    App().mainloop()
