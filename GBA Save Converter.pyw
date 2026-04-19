#!/usr/bin/env python3
"""
GBA Save Converter — gpSP (.sav) ↔ VBAnext (.eps)
Interface gráfica com drag & drop
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# ── Lógica de conversão ────────────────────────────────────────────────────────

SRM_SIZE = 0x20000 + 0x2000  # 139264 bytes

SAVE_TYPES = {
    512:     "EEPROM 4Kbit  (512 B)",
    0x2000:  "EEPROM 64Kbit (8 KB)",
    0x8000:  "SRAM          (32 KB)",
    0x10000: "Flash 512Kbit (64 KB)",
    0x20000: "Flash 1Mbit   (128 KB)",
}


def detect_type(data: bytes) -> str:
    return SAVE_TYPES.get(len(data), f"Desconhecido ({len(data)} bytes)")


def sav_to_eps(data: bytes) -> bytes:
    size = len(data)
    buf = bytearray(b"\xff" * SRM_SIZE)
    if size == 512:
        buf[0x20000:0x20000 + 512] = data
    elif size == 0x2000:
        buf[0x20000:0x20000 + 0x2000] = data
    elif size == 0x8000:
        buf[0:0x8000] = data
    elif size == 0x10000:
        buf[0:0x10000] = data
    elif size == 0x20000:
        buf[0:0x20000] = data
    else:
        raise ValueError(f"Tamanho não suportado: {size} bytes")
    return bytes(buf)


def eps_to_sav(data: bytes) -> bytes:
    if len(data) != SRM_SIZE:
        raise ValueError(f"Arquivo .eps inválido: esperado {SRM_SIZE} bytes, encontrado {len(data)}")

    def has_data(start, end):
        return any(b != 0xFF for b in data[start:end])

    if has_data(0, 0x8000) and not has_data(0x8000, 0x20000):
        return data[0:0x8000]
    if has_data(0, 0x10000) and not has_data(0x10000, 0x20000):
        return data[0:0x10000]
    if has_data(0, 0x20000):
        return data[0:0x20000]
    if has_data(0x20000, 0x20000 + 512) and not has_data(0x20000 + 512, SRM_SIZE):
        return data[0x20000:0x20000 + 512]
    if has_data(0x20000, SRM_SIZE):
        return data[0x20000:SRM_SIZE]

    raise ValueError("Não foi possível detectar o tipo de save no arquivo .eps")


# ── Interface gráfica ──────────────────────────────────────────────────────────

DARK_BG    = "#1e1e2e"
PANEL_BG   = "#2a2a3e"
ACCENT     = "#7c3aed"
ACCENT_HOV = "#6d28d9"
TEXT_MAIN  = "#e2e8f0"
TEXT_DIM   = "#94a3b8"
SUCCESS    = "#22c55e"
ERROR      = "#ef4444"
BORDER     = "#3f3f5a"
DROP_BG    = "#252538"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("GBA Save Converter")
        self.resizable(False, False)
        self.configure(bg=DARK_BG)

        # Centraliza na tela
        w, h = 520, 500
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

        self._input_path = tk.StringVar()
        self._output_path = tk.StringVar()
        self._mode = tk.StringVar(value="sav→eps")
        self._status_text = tk.StringVar(value="")

        self._build_ui()
        self._enable_drop()

    # ── construção da UI ───────────────────────────────────────────────────

    def _build_ui(self):
        PX = 20  # padding horizontal padrão

        # Cabeçalho
        header = tk.Frame(self, bg=ACCENT, height=6)
        header.pack(fill="x")

        tk.Label(
            self, text="GBA Save Converter",
            font=("Segoe UI", 15, "bold"),
            bg=DARK_BG, fg=TEXT_MAIN,
        ).pack(pady=(18, 2))

        tk.Label(
            self, text="gpSP  ↔  VBAnext",
            font=("Segoe UI", 9),
            bg=DARK_BG, fg=TEXT_DIM,
        ).pack(pady=(0, 14))

        # Seletor de modo
        mode_frame = tk.Frame(self, bg=DARK_BG)
        mode_frame.pack(padx=PX, fill="x", pady=(0, 12))

        tk.Label(mode_frame, text="Modo:", font=("Segoe UI", 9),
                 bg=DARK_BG, fg=TEXT_DIM).pack(side="left", padx=(0, 8))

        for text, val in [("gpSP → VBAnext  (.sav → .eps)", "sav→eps"),
                          ("VBAnext → gpSP  (.eps → .sav)", "eps→sav")]:
            rb = tk.Radiobutton(
                mode_frame, text=text, variable=self._mode, value=val,
                font=("Segoe UI", 9), bg=DARK_BG, fg=TEXT_MAIN,
                selectcolor=PANEL_BG, activebackground=DARK_BG,
                activeforeground=TEXT_MAIN,
                command=self._on_mode_change,
            )
            rb.pack(side="left", padx=4)

        # Zona de drop
        self._drop_frame = tk.Frame(
            self, bg=DROP_BG, highlightbackground=BORDER,
            highlightthickness=2, cursor="hand2",
        )
        self._drop_frame.pack(padx=PX, fill="x", ipady=18, pady=(0, 14))

        self._drop_icon = tk.Label(
            self._drop_frame, text="⬇", font=("Segoe UI", 22),
            bg=DROP_BG, fg=ACCENT,
        )
        self._drop_icon.pack()

        self._drop_label = tk.Label(
            self._drop_frame,
            text="Arraste um arquivo .sav aqui\nou clique para selecionar",
            font=("Segoe UI", 10), bg=DROP_BG, fg=TEXT_DIM,
            justify="center",
        )
        self._drop_label.pack()

        self._drop_fname = tk.Label(
            self._drop_frame, text="",
            font=("Segoe UI", 9, "bold"), bg=DROP_BG, fg=TEXT_MAIN,
        )
        self._drop_fname.pack()

        for widget in (self._drop_frame, self._drop_icon, self._drop_label, self._drop_fname):
            widget.bind("<Button-1>", lambda _: self._browse_input())
            widget.bind("<Enter>", lambda _: self._drop_frame.config(highlightbackground=ACCENT))
            widget.bind("<Leave>", lambda _: self._drop_frame.config(highlightbackground=BORDER))

        # Arquivo de saída
        out_frame = tk.Frame(self, bg=DARK_BG)
        out_frame.pack(padx=PX, fill="x", pady=(0, 14))

        tk.Label(out_frame, text="Salvar em:", font=("Segoe UI", 9),
                 bg=DARK_BG, fg=TEXT_DIM).pack(anchor="w")

        out_row = tk.Frame(out_frame, bg=DARK_BG)
        out_row.pack(fill="x", pady=(4, 0))

        self._out_entry = tk.Entry(
            out_row, textvariable=self._output_path,
            font=("Segoe UI", 9), bg=PANEL_BG, fg=TEXT_MAIN,
            insertbackground=TEXT_MAIN, relief="flat",
            highlightbackground=BORDER, highlightthickness=1,
        )
        self._out_entry.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 6))

        tk.Button(
            out_row, text="…", font=("Segoe UI", 9), bg=PANEL_BG,
            fg=TEXT_MAIN, relief="flat", cursor="hand2", padx=8,
            command=self._browse_output,
            activebackground=BORDER, activeforeground=TEXT_MAIN,
        ).pack(side="left")

        # Botão converter
        self._btn = tk.Button(
            self, text="Converter",
            font=("Segoe UI", 11, "bold"),
            bg=ACCENT, fg="white", relief="flat",
            cursor="hand2", pady=10,
            command=self._convert,
            activebackground=ACCENT_HOV, activeforeground="white",
        )
        self._btn.pack(padx=PX, fill="x", pady=(0, 14))
        self._btn.bind("<Enter>", lambda _: self._btn.config(bg=ACCENT_HOV))
        self._btn.bind("<Leave>", lambda _: self._btn.config(bg=ACCENT))

        # Status
        self._status_lbl = tk.Label(
            self, textvariable=self._status_text,
            font=("Segoe UI", 9), bg=DARK_BG, fg=TEXT_DIM,
            wraplength=460, justify="center",
        )
        self._status_lbl.pack(padx=PX, pady=(0, 10))

        # Rodapé
        tk.Label(
            self, text="Baseado em gbaconv.c · libretro/vba-next",
            font=("Segoe UI", 8), bg=DARK_BG, fg=TEXT_DIM,
        ).pack(side="bottom", pady=8)

    # ── drag & drop (Windows) ──────────────────────────────────────────────

    def _enable_drop(self):
        try:
            from tkinterdnd2 import DND_FILES
            self.drop_target_register(DND_FILES)
            self.dnd_bind("<<Drop>>", self._on_drop)
            self._drop_label.config(
                text="Arraste um arquivo .sav aqui\nou clique para selecionar"
            )
        except Exception:
            pass  # tkinterdnd2 não instalado — funciona só com browse

    def _on_drop(self, event):
        path = event.data.strip().strip("{}")
        self._set_input(path)

    # ── lógica de UI ──────────────────────────────────────────────────────

    def _on_mode_change(self):
        mode = self._mode.get()
        ext = ".sav" if mode == "sav→eps" else ".eps"
        self._drop_icon.config(text="⬇")
        self._drop_label.config(
            text=f"Arraste um arquivo {ext} aqui\nou clique para selecionar"
        )
        self._drop_fname.config(text="")
        self._input_path.set("")
        self._output_path.set("")
        self._set_status("", "")

    def _browse_input(self):
        mode = self._mode.get()
        ext = ".sav" if mode == "sav→eps" else ".eps"
        filetypes = [(f"Arquivos GBA ({ext})", f"*{ext}"), ("Todos os arquivos", "*.*")]
        path = filedialog.askopenfilename(filetypes=filetypes)
        if path:
            self._set_input(path)

    def _browse_output(self):
        mode = self._mode.get()
        ext = ".eps" if mode == "sav→eps" else ".sav"
        filetypes = [(f"Arquivos GBA ({ext})", f"*{ext}"), ("Todos os arquivos", "*.*")]
        path = filedialog.asksaveasfilename(
            defaultextension=ext, filetypes=filetypes,
            initialfile=os.path.basename(self._output_path.get() or ""),
        )
        if path:
            self._output_path.set(path)

    def _set_input(self, path: str):
        self._input_path.set(path)
        fname = os.path.basename(path)
        self._drop_fname.config(text=fname)
        self._drop_label.config(text="Arquivo selecionado:")
        self._drop_icon.config(text="📄")

        # Sugere caminho de saída automaticamente
        mode = self._mode.get()
        ext_out = ".eps" if mode == "sav→eps" else ".sav"
        out = os.path.splitext(path)[0] + ext_out
        self._output_path.set(out)
        self._set_status("", "")

    def _set_status(self, msg: str, color: str):
        self._status_text.set(msg)
        self._status_lbl.config(fg=color or TEXT_DIM)

    def _convert(self):
        inp = self._input_path.get().strip()
        out = self._output_path.get().strip()

        if not inp:
            self._set_status("⚠  Selecione um arquivo de entrada primeiro.", ERROR)
            return
        if not out:
            self._set_status("⚠  Defina o caminho de saída.", ERROR)
            return
        if not os.path.exists(inp):
            self._set_status("⚠  Arquivo de entrada não encontrado.", ERROR)
            return

        try:
            with open(inp, "rb") as f:
                data = f.read()

            mode = self._mode.get()
            if mode == "sav→eps":
                result = sav_to_eps(data)
                tipo = detect_type(data)
            else:
                result = eps_to_sav(data)
                tipo = detect_type(result)

            with open(out, "wb") as f:
                f.write(result)

            self._set_status(
                f"✔  Convertido com sucesso!\n"
                f"Tipo: {tipo}   |   "
                f"Entrada: {len(data):,} B   →   Saída: {len(result):,} B",
                SUCCESS,
            )
        except Exception as e:
            self._set_status(f"✘  Erro: {e}", ERROR)


# ── entrada ───────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Tenta carregar tkinterdnd2 para drag & drop nativo
    try:
        from tkinterdnd2 import TkinterDnD
        root_cls = TkinterDnD.Tk
    except ImportError:
        root_cls = tk.Tk

    # Substitui a classe base dinamicamente se necessário
    if root_cls is not tk.Tk:
        App.__bases__ = (root_cls,)

    app = App()
    app.mainloop()
