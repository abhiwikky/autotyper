#!/usr/bin/env python3
"""
AUTOTYPER — Standalone Desktop App
Types text into any focused application at your cursor position.

Requirements:
    pip install pyautogui pynput

Usage:
    python autotyper.py

Controls:
    - Paste/type your text in the input box
    - Adjust speed and toggle Human Mode
    - Press + (numpad or keyboard) OR click START
    - Click the app window FIRST to configure, then click where you want
      text typed, then press + to fire
    - Press + again or ESC to stop
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
import time
import random
import sys

try:
    import pyautogui
    import pynput
    from pynput import keyboard as pynput_keyboard
except ImportError:
    import subprocess, sys
    root = tk.Tk()
    root.withdraw()
    tk.messagebox.showerror(
        "Missing Dependencies",
        "Please install required packages:\n\n  pip install pyautogui pynput\n\nThen re-run this script."
    )
    sys.exit(1)

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0  # We handle our own timing


# ─────────────────────────────────────────────
#  CORE TYPER
# ─────────────────────────────────────────────

class AutoTyper:
    def __init__(self):
        self.running = False
        self.thread = None
        self.on_progress = None   # callback(chars_typed, total)
        self.on_finish = None     # callback()
        self.on_status = None     # callback(str)

    def start(self, text, wpm, human_mode, delay_before=3, shift_enter=False):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(
            target=self._run,
            args=(text, wpm, human_mode, delay_before, shift_enter),
            daemon=True
        )
        self.thread.start()

    def stop(self):
        self.running = False

    def _base_delay(self, wpm):
        return 60.0 / (wpm * 5)

    def _human_delay(self, char, wpm):
        base = self._base_delay(wpm)
        delay = base * random.uniform(0.5, 1.5)
        if char in '.!?':
            delay *= random.uniform(3, 6)
        elif char in ',;:':
            delay *= random.uniform(1.5, 3)
        elif char == '\n':
            delay *= random.uniform(4, 8)
        elif char == ' ':
            delay *= random.uniform(1.1, 1.4)
        return delay

    def _run(self, text, wpm, human_mode, delay_before, shift_enter=False):
        if self.on_status:
            for i in range(delay_before, 0, -1):
                if not self.running:
                    return
                self.on_status(f"Starting in {i}s... click your target!")
                time.sleep(1)
        if not self.running:
            return

        self.on_status("Typing...")

        TYPO_CHARS = list('qwertyuiopasdfghjklzxcvbnm')

        i = 0
        while i < len(text) and self.running:
            char = text[i]

            # Human mode typo simulation
            if human_mode and char.isalpha() and random.random() < 0.03:
                wrong = random.choice(TYPO_CHARS)
                pyautogui.write(wrong, interval=0)
                delay_wrong = self._base_delay(wpm) * random.uniform(1.2, 2.0)
                time.sleep(delay_wrong)
                if not self.running:
                    break
                pyautogui.hotkey('backspace')
                time.sleep(self._base_delay(wpm) * 0.5)
                if not self.running:
                    break

            # Type the real character
            if char == '\n':
                if shift_enter:
                    pyautogui.hotkey('shift', 'enter')
                else:
                    pyautogui.press('enter')
            elif char == '\t':
                pyautogui.press('tab')
            else:
                # pyautogui.write handles most printable chars
                try:
                    pyautogui.write(char, interval=0)
                except Exception:
                    pyautogui.hotkey(char)

            i += 1

            if self.on_progress:
                self.on_progress(i, len(text))

            delay = self._human_delay(char, wpm) if human_mode else self._base_delay(wpm)
            time.sleep(delay)

        self.running = False
        if self.on_status:
            self.on_status("Done." if i >= len(text) else "Stopped.")
        if self.on_finish:
            self.on_finish()


# ─────────────────────────────────────────────
#  GUI
# ─────────────────────────────────────────────

class App:
    BG       = "#0d0d0d"
    PANEL    = "#141414"
    BORDER   = "#252525"
    ACCENT   = "#00ff88"
    ACCENT2  = "#ff3366"
    TEXT     = "#e0e0e0"
    DIM      = "#555555"
    FONT_MONO = ("Courier New", 11)
    FONT_TITLE = ("Courier New", 28, "bold")
    FONT_LABEL = ("Courier New", 9)
    FONT_BTN   = ("Courier New", 10, "bold")

    def __init__(self):
        self.typer = AutoTyper()
        self.typer.on_progress = self._on_progress
        self.typer.on_finish   = self._on_finish
        self.typer.on_status   = self._on_status

        self.root = tk.Tk()
        self.root.title("AUTOTYPER")
        self.root.configure(bg=self.BG)
        self.root.resizable(True, True)
        self.root.minsize(560, 540)

        # Must be initialized before _build_ui
        self.always_on_top = tk.BooleanVar(value=True)
        self.root.attributes("-topmost", True)

        self._build_ui()
        self._setup_hotkey()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    # ── UI Construction ──────────────────────

    def _build_ui(self):
        root = self.root

        # ── Title bar
        title_frame = tk.Frame(root, bg=self.BG)
        title_frame.pack(fill="x", padx=20, pady=(20, 0))

        tk.Label(title_frame, text="AUTOTYPER", font=self.FONT_TITLE,
                 bg=self.BG, fg=self.ACCENT).pack(side="left")

        tk.Label(title_frame, text="v2.0  ·  DESKTOP", font=self.FONT_LABEL,
                 bg=self.BG, fg=self.DIM).pack(side="left", padx=12, pady=4)

        # Always on top checkbox
        aot_cb = tk.Checkbutton(
            title_frame, text="Always on Top",
            variable=self.always_on_top,
            font=self.FONT_LABEL,
            bg=self.BG, fg=self.DIM,
            activebackground=self.BG, activeforeground=self.TEXT,
            selectcolor=self.BG,
            command=self._toggle_topmost
        )
        aot_cb.pack(side="right")

        # ── Hotkey hint
        hint = tk.Label(
            root,
            text="Click START, then switch to your target app  ·  [ ESC ]  to stop",
            font=self.FONT_LABEL, bg=self.BG, fg=self.DIM
        )
        hint.pack(anchor="w", padx=20, pady=(6, 14))

        # ── Input text
        self._section_label(root, "INPUT TEXT")
        self.input_text = scrolledtext.ScrolledText(
            root, height=8,
            font=self.FONT_MONO,
            bg=self.PANEL, fg=self.TEXT,
            insertbackground=self.ACCENT,
            relief="flat", bd=0,
            wrap="word",
            highlightthickness=1,
            highlightbackground=self.BORDER,
            highlightcolor=self.ACCENT,
        )
        self.input_text.pack(fill="x", padx=20, pady=(4, 12))
        self.input_text.insert("1.0", "Paste or type your text here...")
        self.input_text.bind("<FocusIn>", self._clear_placeholder)

        # ── Controls row
        ctrl_frame = tk.Frame(root, bg=self.BG)
        ctrl_frame.pack(fill="x", padx=20, pady=(0, 12))
        ctrl_frame.columnconfigure(0, weight=3)
        ctrl_frame.columnconfigure(1, weight=1)
        ctrl_frame.columnconfigure(2, weight=1)
        ctrl_frame.columnconfigure(3, weight=1)

        # Speed
        speed_frame = tk.Frame(ctrl_frame, bg=self.PANEL,
                               highlightthickness=1, highlightbackground=self.BORDER)
        speed_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        speed_inner = tk.Frame(speed_frame, bg=self.PANEL)
        speed_inner.pack(fill="both", padx=12, pady=10)

        self.wpm_var = tk.IntVar(value=80)
        speed_top = tk.Frame(speed_inner, bg=self.PANEL)
        speed_top.pack(fill="x")
        tk.Label(speed_top, text="TYPING SPEED", font=self.FONT_LABEL,
                 bg=self.PANEL, fg=self.DIM).pack(side="left")
        self.wpm_label = tk.Label(speed_top, text="80 WPM", font=self.FONT_LABEL,
                                   bg=self.PANEL, fg=self.ACCENT)
        self.wpm_label.pack(side="right")

        self.speed_slider = tk.Scale(
            speed_inner, from_=10, to=300, orient="horizontal",
            variable=self.wpm_var, showvalue=False,
            bg=self.PANEL, fg=self.ACCENT,
            troughcolor=self.BORDER, highlightthickness=0,
            activebackground=self.ACCENT, sliderrelief="flat",
            command=self._update_speed_label
        )
        self.speed_slider.pack(fill="x")

        # Delay before
        delay_frame = tk.Frame(ctrl_frame, bg=self.PANEL,
                                highlightthickness=1, highlightbackground=self.BORDER)
        delay_frame.grid(row=0, column=1, sticky="nsew", padx=(0, 8))

        delay_inner = tk.Frame(delay_frame, bg=self.PANEL)
        delay_inner.pack(fill="both", padx=12, pady=10)

        self.delay_var = tk.IntVar(value=3)
        tk.Label(delay_inner, text="START DELAY", font=self.FONT_LABEL,
                 bg=self.PANEL, fg=self.DIM).pack(anchor="w")
        self.delay_label = tk.Label(delay_inner, text="3 sec", font=("Courier New", 16, "bold"),
                                     bg=self.PANEL, fg=self.ACCENT)
        self.delay_label.pack()

        delay_btn_row = tk.Frame(delay_inner, bg=self.PANEL)
        delay_btn_row.pack()
        tk.Button(delay_btn_row, text="−", font=self.FONT_BTN,
                  bg=self.BORDER, fg=self.TEXT, relief="flat", bd=0,
                  command=lambda: self._adjust_delay(-1), width=3).pack(side="left", padx=2)
        tk.Button(delay_btn_row, text="+", font=self.FONT_BTN,
                  bg=self.BORDER, fg=self.TEXT, relief="flat", bd=0,
                  command=lambda: self._adjust_delay(1), width=3).pack(side="left", padx=2)

        # Human mode
        human_frame = tk.Frame(ctrl_frame, bg=self.PANEL,
                                highlightthickness=1, highlightbackground=self.BORDER)
        human_frame.grid(row=0, column=2, sticky="nsew")

        human_inner = tk.Frame(human_frame, bg=self.PANEL)
        human_inner.pack(fill="both", padx=12, pady=10)

        tk.Label(human_inner, text="HUMAN MODE", font=self.FONT_LABEL,
                 bg=self.PANEL, fg=self.DIM).pack(anchor="w")
        tk.Label(human_inner, text="Typos &\nVariation", font=("Courier New", 9),
                 bg=self.PANEL, fg=self.DIM, justify="center").pack()

        self.human_var = tk.BooleanVar(value=False)
        self.human_btn = tk.Label(
            human_inner, text="OFF",
            font=("Courier New", 13, "bold"),
            bg=self.BORDER, fg=self.DIM,
            cursor="hand2", padx=8, pady=4
        )
        self.human_btn.pack(pady=(4, 0))
        self.human_btn.bind("<Button-1>", self._toggle_human)

        # Newline mode
        newline_frame = tk.Frame(ctrl_frame, bg=self.PANEL,
                                  highlightthickness=1, highlightbackground=self.BORDER)
        newline_frame.grid(row=0, column=3, sticky="nsew")

        newline_inner = tk.Frame(newline_frame, bg=self.PANEL)
        newline_inner.pack(fill="both", padx=12, pady=10)

        tk.Label(newline_inner, text="NEWLINE KEY", font=self.FONT_LABEL,
                 bg=self.PANEL, fg=self.DIM).pack(anchor="w")
        tk.Label(newline_inner, text="Enter or\nShift+Enter", font=("Courier New", 9),
                 bg=self.PANEL, fg=self.DIM, justify="center").pack()

        self.shift_enter_var = tk.BooleanVar(value=False)
        self.newline_btn = tk.Label(
            newline_inner, text="ENTER",
            font=("Courier New", 11, "bold"),
            bg=self.BORDER, fg=self.DIM,
            cursor="hand2", padx=8, pady=4
        )
        self.newline_btn.pack(pady=(4, 0))
        self.newline_btn.bind("<Button-1>", self._toggle_newline)

        # ── Progress bar
        prog_frame = tk.Frame(root, bg=self.BORDER, height=2)
        prog_frame.pack(fill="x", padx=20, pady=(0, 2))

        self.progress_canvas = tk.Canvas(prog_frame, height=3, bg=self.BORDER,
                                          highlightthickness=0)
        self.progress_canvas.pack(fill="x")
        self.progress_bar_item = self.progress_canvas.create_rectangle(
            0, 0, 0, 3, fill=self.ACCENT, outline=""
        )

        # ── Status
        self.status_var = tk.StringVar(value="Ready — press [ + ] after positioning cursor")
        status_bar = tk.Frame(root, bg=self.PANEL,
                               highlightthickness=1, highlightbackground=self.BORDER)
        status_bar.pack(fill="x", padx=20, pady=(4, 10))
        self.status_label = tk.Label(
            status_bar, textvariable=self.status_var,
            font=self.FONT_LABEL, bg=self.PANEL, fg=self.ACCENT,
            anchor="w", padx=10, pady=6
        )
        self.status_label.pack(fill="x")

        # ── Buttons
        btn_frame = tk.Frame(root, bg=self.BG)
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))

        self.start_btn = self._make_btn(btn_frame, "▶  START", self.ACCENT, "#000", self._start)
        self.start_btn.pack(side="left", padx=(0, 8))

        self.stop_btn = self._make_btn(btn_frame, "■  STOP", self.ACCENT2, "#fff", self._stop)
        self.stop_btn.pack(side="left", padx=(0, 8))

        self._make_btn(btn_frame, "✕  CLEAR INPUT", self.DIM, self.TEXT, self._clear).pack(side="left")

    def _make_btn(self, parent, text, color, fg, cmd):
        btn = tk.Label(
            parent, text=text, font=self.FONT_BTN,
            bg=self.PANEL, fg=color,
            relief="flat", bd=0,
            highlightthickness=1,
            highlightbackground=color,
            padx=14, pady=7,
            cursor="hand2"
        )
        btn.bind("<Button-1>", lambda e: cmd())
        btn.bind("<Enter>", lambda e, b=btn, c=color: b.config(bg=c, fg=self.BG if fg == "#000" else "#000"))
        btn.bind("<Leave>", lambda e, b=btn, c=color: b.config(bg=self.PANEL, fg=c))
        return btn

    def _section_label(self, parent, text):
        tk.Label(parent, text=f"// {text}", font=self.FONT_LABEL,
                 bg=self.BG, fg=self.DIM).pack(anchor="w", padx=20)

    # ── Callbacks ────────────────────────────

    def _clear_placeholder(self, event):
        if self.input_text.get("1.0", "end-1c") == "Paste or type your text here...":
            self.input_text.delete("1.0", "end")

    def _update_speed_label(self, val=None):
        self.wpm_label.config(text=f"{self.wpm_var.get()} WPM")

    def _adjust_delay(self, delta):
        new = max(0, min(15, self.delay_var.get() + delta))
        self.delay_var.set(new)
        self.delay_label.config(text=f"{new} sec")

    def _toggle_newline(self, event=None):
        self.shift_enter_var.set(not self.shift_enter_var.get())
        if self.shift_enter_var.get():
            self.newline_btn.config(text="⇧+ENTER", bg=self.ACCENT, fg="#000")
        else:
            self.newline_btn.config(text="ENTER", bg=self.BORDER, fg=self.DIM)

    def _toggle_human(self, event=None):
        self.human_var.set(not self.human_var.get())
        if self.human_var.get():
            self.human_btn.config(text="ON", bg=self.ACCENT, fg="#000")
        else:
            self.human_btn.config(text="OFF", bg=self.BORDER, fg=self.DIM)

    def _toggle_topmost(self):
        self.root.attributes("-topmost", self.always_on_top.get())

    def _start(self):
        if self.typer.running:
            return
        text = self.input_text.get("1.0", "end-1c").strip()
        if not text or text == "Paste or type your text here...":
            self._on_status("⚠  Enter some text first!")
            return
        # Minimize so the autotyper window doesn't steal typed characters
        self.root.iconify()
        self.typer.start(
            text=text,
            wpm=self.wpm_var.get(),
            human_mode=self.human_var.get(),
            delay_before=self.delay_var.get(),
            shift_enter=self.shift_enter_var.get()
        )

    def _stop(self):
        self.typer.stop()
        self._on_status("Stopped.")

    def _clear(self):
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", "Paste or type your text here...")
        self._update_progress(0, 1)

    def _on_progress(self, done, total):
        self.root.after(0, self._update_progress, done, total)

    def _update_progress(self, done, total):
        try:
            w = self.progress_canvas.winfo_width()
            pct = done / total if total else 0
            self.progress_canvas.coords(self.progress_bar_item, 0, 0, int(w * pct), 3)
        except Exception:
            pass

    def _on_finish(self):
        self.root.after(0, lambda: self._on_status("✓ Done!"))
        self.root.after(0, self.root.deiconify)

    def _on_status(self, msg):
        self.root.after(0, lambda: self.status_var.set(msg))

    # ── Global hotkey ─────────────────────────

    def _setup_hotkey(self):
        def on_press(key):
            try:
                if key == pynput_keyboard.Key.esc:
                    self.typer.stop()
                    self.root.after(0, lambda: self._on_status("Stopped (ESC)."))
            except Exception:
                pass

        listener = pynput_keyboard.Listener(on_press=on_press)
        listener.daemon = True
        listener.start()

    def _on_close(self):
        self.typer.stop()
        self.root.destroy()


# ─────────────────────────────────────────────
if __name__ == "__main__":
    App()
