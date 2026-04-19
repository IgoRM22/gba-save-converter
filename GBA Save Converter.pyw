#!/usr/bin/env python3
"""
GBA Save Converter — gpSP (.sav) <-> VBAnext (.eps)
Based on gbaconv.c from libretro/vba-next
"""

import os
import tkinter as tk
from tkinter import filedialog

# ── Conversion logic ──────────────────────────────────────────────────────────

SRM_SIZE = 0x20000 + 0x2000  # 139264 bytes

SAVE_TYPES = {
    512:     "EEPROM 4Kbit  (512 B)",
    0x2000:  "EEPROM 64Kbit (8 KB)",
    0x8000:  "SRAM          (32 KB)",
    0x10000: "Flash 512Kbit (64 KB)",
    0x20000: "Flash 1Mbit   (128 KB)",
}


def detect_type(data: bytes) -> str:
    return SAVE_TYPES.get(len(data), f"Unknown ({len(data)} bytes)")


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
        raise ValueError(f"Unsupported save size: {size} bytes")
    return bytes(buf)


def eps_to_sav(data: bytes) -> bytes:
    if len(data) != SRM_SIZE:
        raise ValueError(f"Invalid .eps file: expected {SRM_SIZE} bytes, got {len(data)}")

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

    raise ValueError("Could not detect save type in .eps file")


# ── UI ────────────────────────────────────────────────────────────────────────

DARK_BG    = "#1e1e2e"
PANEL_BG   = "#2a2a3e"
ACCENT     = "#7c3aed"
ACCENT_HOV = "#6d28d9"
TEXT_MAIN  = "#e2e8f0"
TEXT_DIM   = "#94a3b8"
SUCCESS    = "#22c55e"
ERROR      = "#ef4444"
BORDER     = "#3f3f5a"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("GBA Save Converter")
        self.resizable(False, False)
        self.configure(bg=DARK_BG)

        w, h = 500, 380
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

        self._input_path  = tk.StringVar()
        self._output_path = tk.StringVar()
        self._mode        = tk.StringVar(value="sav>eps")
        self._status_text = tk.StringVar(value="")

        self._build_ui()

    def _build_ui(self):
        PX = 24

        # Top accent bar
        tk.Frame(self, bg=ACCENT, height=6).pack(fill="x")

        # Title
        tk.Label(
            self, text="GBA Save Converter",
            font=("Segoe UI", 15, "bold"),
            bg=DARK_BG, fg=TEXT_MAIN,
        ).pack(pady=(18, 2))

        tk.Label(
            self, text="gpSP  \u2194  VBAnext",
            font=("Segoe UI", 9),
            bg=DARK_BG, fg=TEXT_DIM,
        ).pack(pady=(0, 16))

        # Mode selector
        mode_frame = tk.Frame(self, bg=DARK_BG)
        mode_frame.pack(padx=PX, fill="x", pady=(0, 16))

        tk.Label(mode_frame, text="Mode:", font=("Segoe UI", 9),
                 bg=DARK_BG, fg=TEXT_DIM).pack(side="left", padx=(0, 10))

        for text, val in [("gpSP \u2192 VBAnext  (.sav \u2192 .eps)", "sav>eps"),
                          ("VBAnext \u2192 gpSP  (.eps \u2192 .sav)", "eps>sav")]:
            tk.Radiobutton(
                mode_frame, text=text, variable=self._mode, value=val,
                font=("Segoe UI", 9), bg=DARK_BG, fg=TEXT_MAIN,
                selectcolor=PANEL_BG, activebackground=DARK_BG,
                activeforeground=TEXT_MAIN,
                command=self._on_mode_change,
            ).pack(side="left", padx=4)

        # Input file row
        self._build_file_row(
            label="Input file:", var=self._input_path,
            btn_text="Browse\u2026", cmd=self._browse_input, px=PX,
        )

        # Output file row
        self._build_file_row(
            label="Save as:", var=self._output_path,
            btn_text="Browse\u2026", cmd=self._browse_output, px=PX,
        )

        # Convert button
        self._btn = tk.Button(
            self, text="Convert",
            font=("Segoe UI", 11, "bold"),
            bg=ACCENT, fg="white", relief="flat",
            cursor="hand2", pady=10,
            command=self._convert,
            activebackground=ACCENT_HOV, activeforeground="white",
        )
        self._btn.pack(padx=PX, fill="x", pady=(8, 0))
        self._btn.bind("<Enter>", lambda _: self._btn.config(bg=ACCENT_HOV))
        self._btn.bind("<Leave>", lambda _: self._btn.config(bg=ACCENT))

        # Status label
        self._status_lbl = tk.Label(
            self, textvariable=self._status_text,
            font=("Segoe UI", 9), bg=DARK_BG, fg=TEXT_DIM,
            wraplength=450, justify="center",
        )
        self._status_lbl.pack(padx=PX, pady=(10, 0))

        # Footer
        tk.Label(
            self, text="Based on gbaconv.c \u00b7 libretro/vba-next",
            font=("Segoe UI", 8), bg=DARK_BG, fg=TEXT_DIM,
        ).pack(side="bottom", pady=10)

    def _build_file_row(self, label, var, btn_text, cmd, px):
        frame = tk.Frame(self, bg=DARK_BG)
        frame.pack(padx=px, fill="x", pady=(0, 10))

        tk.Label(frame, text=label, font=("Segoe UI", 9),
                 bg=DARK_BG, fg=TEXT_DIM).pack(anchor="w")

        row = tk.Frame(frame, bg=DARK_BG)
        row.pack(fill="x", pady=(4, 0))

        tk.Entry(
            row, textvariable=var,
            font=("Segoe UI", 9), bg=PANEL_BG, fg=TEXT_MAIN,
            insertbackground=TEXT_MAIN, relief="flat",
            highlightbackground=BORDER, highlightthickness=1,
        ).pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 6))

        tk.Button(
            row, text=btn_text, font=("Segoe UI", 9),
            bg=PANEL_BG, fg=TEXT_MAIN, relief="flat",
            cursor="hand2", padx=10, command=cmd,
            activebackground=BORDER, activeforeground=TEXT_MAIN,
        ).pack(side="left")

    # ── event handlers ────────────────────────────────────────────────────────

    def _on_mode_change(self):
        self._input_path.set("")
        self._output_path.set("")
        self._set_status("", "")

    def _browse_input(self):
        mode = self._mode.get()
        ext = ".sav" if mode == "sav>eps" else ".eps"
        path = filedialog.askopenfilename(
            filetypes=[(f"GBA save ({ext})", f"*{ext}"), ("All files", "*.*")]
        )
        if path:
            self._input_path.set(path)
            ext_out = ".eps" if mode == "sav>eps" else ".sav"
            self._output_path.set(os.path.splitext(path)[0] + ext_out)
            self._set_status("", "")

    def _browse_output(self):
        mode = self._mode.get()
        ext = ".eps" if mode == "sav>eps" else ".sav"
        path = filedialog.asksaveasfilename(
            defaultextension=ext,
            filetypes=[(f"GBA save ({ext})", f"*{ext}"), ("All files", "*.*")],
            initialfile=os.path.basename(self._output_path.get() or ""),
        )
        if path:
            self._output_path.set(path)

    def _set_status(self, msg: str, color: str):
        self._status_text.set(msg)
        self._status_lbl.config(fg=color or TEXT_DIM)

    def _convert(self):
        inp = self._input_path.get().strip()
        out = self._output_path.get().strip()

        if not inp:
            self._set_status("\u26a0  Select an input file first.", ERROR)
            return
        if not out:
            self._set_status("\u26a0  Set an output path.", ERROR)
            return
        if not os.path.exists(inp):
            self._set_status("\u26a0  Input file not found.", ERROR)
            return

        try:
            with open(inp, "rb") as f:
                data = f.read()

            mode = self._mode.get()
            if mode == "sav>eps":
                result = sav_to_eps(data)
                save_type = detect_type(data)
            else:
                result = eps_to_sav(data)
                save_type = detect_type(result)

            with open(out, "wb") as f:
                f.write(result)

            self._set_status(
                f"\u2714  Converted successfully!\n"
                f"Type: {save_type}   |   "
                f"Input: {len(data):,} B  \u2192  Output: {len(result):,} B",
                SUCCESS,
            )
        except Exception as e:
            self._set_status(f"\u2718  Error: {e}", ERROR)


# ── entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = App()
    app.mainloop()
