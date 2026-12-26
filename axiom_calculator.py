#!/usr/bin/env python3
"""Axiom — a polished, local scientific calculator built with Tkinter.

Run with:
    python axiom_calculator.py

Only the Python standard library is required (Python 3.10+ with Tk 8.6).
"""

from __future__ import annotations

import argparse
import ctypes
from dataclasses import dataclass
from datetime import datetime
import math
import os
from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox
import traceback

from axiom_engine import (
    ANGLE_DEGREES,
    ANGLE_MODES,
    ANGLE_RADIANS,
    CalculationError,
    EmptyExpressionError,
    complete_parentheses,
    evaluate,
    format_for_input,
    format_number,
    friendly_error,
)
from axiom_state import (
    MAX_HISTORY_ITEMS,
    history_now,
    is_directory_writable,
    load_state,
    portable_data_dir,
    resolve_data_dir,
    save_state,
)
from axiom_widgets import (
    ACCENT,
    ACCENT_BRIGHT,
    ACCENT_INK,
    ACCENT_SOFT,
    BG,
    BORDER,
    BORDER_SOFT,
    BORDER_STRONG,
    CYAN,
    DANGER,
    FAINT,
    MUTED,
    PANEL,
    PANEL_ALT,
    PANEL_RAISED,
    TEXT,
    TEXT_SOFT,
    CalculatorButton,
    HistoryCard,
    LinkButton,
    ModeSwitch,
    RoundedCard,
    SlimScrollbar,
    rounded_polygon,
)


APP_NAME = "Axiom"
APP_VERSION = "1.0.0"
WINDOW_WIDTH = 1180
WINDOW_HEIGHT = 700
MIN_WIDTH = 1000
MIN_HEIGHT = 660
MONTH_NAMES = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)

DEFAULT_FOOTER = (
    "ENTER  Calculate     ESC  Clear     F2  Angle     Ctrl+H  History     F1  Help"
)


@dataclass(frozen=True)
class KeySpec:
    label: str
    action: str
    arg: str = ""


FUNCTION_NORMAL = (
    (
        KeySpec("2nd", "second"),
        KeySpec("(", "insert", "("),
        KeySpec(")", "insert", ")"),
        KeySpec("π", "insert", "π"),
    ),
    (
        KeySpec("sin", "func", "sin"),
        KeySpec("cos", "func", "cos"),
        KeySpec("tan", "func", "tan"),
        KeySpec("ln", "func", "ln"),
    ),
    (
        KeySpec("log", "func", "log"),
        KeySpec("√x", "func", "sqrt"),
        KeySpec("xʸ", "operator", "^"),
        KeySpec("1/x", "reciprocal"),
    ),
    (
        KeySpec("x²", "power", "2"),
        KeySpec("n!", "func", "fact"),
        KeySpec("%", "percent"),
        KeySpec("e", "insert", "e"),
    ),
    (
        KeySpec("|x|", "func", "abs"),
        KeySpec("eˣ", "func", "exp"),
        KeySpec("10ˣ", "power10"),
        KeySpec("Ans", "insert", "Ans"),
    ),
)


FUNCTION_ALT = (
    FUNCTION_NORMAL[0],
    (
        KeySpec("sin⁻¹", "func", "asin"),
        KeySpec("cos⁻¹", "func", "acos"),
        KeySpec("tan⁻¹", "func", "atan"),
        KeySpec("sinh", "func", "sinh"),
    ),
    (
        KeySpec("cosh", "func", "cosh"),
        KeySpec("tanh", "func", "tanh"),
        KeySpec("asinh", "func", "asinh"),
        KeySpec("acosh", "func", "acosh"),
    ),
    (
        KeySpec("atanh", "func", "atanh"),
        KeySpec("log₂", "func", "log2"),
        KeySpec("ⁿ√x", "root"),
        KeySpec("x³", "power", "3"),
    ),
    (
        KeySpec("round", "func", "round"),
        KeySpec("floor", "func", "floor"),
        KeySpec("ceil", "func", "ceil"),
        KeySpec("Ans", "insert", "Ans"),
    ),
)


NUMERIC_GRID = (
    (
        ("AC", "clear", ""),
        ("⌫", "backspace", ""),
        ("%", "percent", "%"),
        ("÷", "operator", "÷"),
    ),
    (
        ("7", "insert", "7"),
        ("8", "insert", "8"),
        ("9", "insert", "9"),
        ("×", "operator", "×"),
    ),
    (
        ("4", "insert", "4"),
        ("5", "insert", "5"),
        ("6", "insert", "6"),
        ("−", "operator", "−"),
    ),
    (
        ("1", "insert", "1"),
        ("2", "insert", "2"),
        ("3", "insert", "3"),
        ("+", "operator", "+"),
    ),
    (
        ("±", "negate", ""),
        ("0", "insert", "0"),
        (".", "insert", "."),
        ("=", "calculate", ""),
    ),
)


HELP_SECTIONS = (
    ("label", "Quick reference"),
    (
        "body",
        "Axiom is a local scientific calculator. Type directly or use the keypad. "
        "Expressions follow standard precedence and may omit closing parentheses.\n",
    ),
    ("heading", "KEYBOARD"),
    (
        "mono",
        "Enter / =     Calculate\n"
        "Esc           Clear\n"
        "Backspace     Delete\n"
        "F2            Toggle DEG / RAD\n"
        "Ctrl+H        Show or hide history\n"
        "Ctrl+Shift+C  Copy raw result\n"
        "F1            This reference\n",
    ),
    ("heading", "FUNCTIONS"),
    (
        "body",
        "Trig: sin, cos, tan   Inverse: asin, acos, atan\n"
        "Hyperbolic: sinh, cosh, tanh, asinh, acosh, atanh\n"
        "Logs and roots: ln, log (base 10), log10, log2, sqrt, cbrt, root(x, n)\n"
        "Other: abs, exp, floor, ceil, round, fact, sign\n"
        "Constants: pi or π, e, tau or τ, phi or φ\n",
    ),
    ("heading", "TIPS"),
    (
        "body",
        "• 2nd swaps in inverse, hyperbolic, root and rounding keys.\n"
        "• Implicit multiplication works: 2π, 3(4+5), 2sin(30).\n"
        "• Percent is postfix: 50% = 0.5 and 200×10% = 20.\n"
        "• Angle mode controls trig input and inverse-trig output.\n"
        "• Ans recalls the latest answer; memory persists between sessions.\n"
        "• Click a history expression to load it; click COPY for its raw result.\n",
    ),
    ("heading", "SYNTAX EXAMPLES"),
    (
        "mono",
        "2^3^2             → 512\n"
        "sin(30)           → 0.5 in DEG\n"
        "root(27, 3)       → 3\n"
        "5!                → 120\n"
        "(2 + 3)(4 + 5)    → 45\n"
        "2π                 → 6.28318530718\n",
    ),
)


def resource_path(relative: str) -> Path:
    """Resolve a bundled asset both in source runs and in a PyInstaller build."""
    bundle_root = getattr(sys, "_MEIPASS", None)
    base = Path(bundle_root) if bundle_root else Path(__file__).resolve().parent
    return base / relative


def enable_dpi_awareness() -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _work_area(root: tk.Tk) -> tuple[int, int, int, int]:
    """Return (left, top, width, height) of the usable desktop area."""
    if sys.platform == "win32":
        try:
            from ctypes import wintypes

            rect = wintypes.RECT()
            ok = ctypes.windll.user32.SystemParametersInfoW(
                0x0030, 0, ctypes.byref(rect), 0,
            )
            if ok and rect.right > rect.left and rect.bottom > rect.top:
                return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top
        except Exception:
            pass
    width, height = root.winfo_screenwidth(), root.winfo_screenheight()
    return 0, 0, width, max(1, height - 48)


def center_window(root: tk.Tk, width: int, height: int) -> None:
    left, top, area_width, area_height = _work_area(root)
    # Leave room for the native title bar so the window stays above the taskbar.
    title_allowance = 44
    x = left + max(0, (area_width - width) // 2)
    y = top + max(0, (area_height - height - title_allowance) // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")


def apply_dark_titlebar(root: tk.Tk) -> None:
    """Ask DWM for a dark title bar; harmless if the OS does not support it."""
    if sys.platform != "win32":
        return
    try:
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        if not hwnd:
            hwnd = root.winfo_id()
        value = ctypes.c_int(1)
        dwmapi = ctypes.windll.dwmapi
        for attribute in (20, 19):
            result = dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(hwnd),
                ctypes.c_uint(attribute),
                ctypes.byref(value),
                ctypes.c_uint(ctypes.sizeof(value)),
            )
            if result == 0:
                break
    except Exception:
        pass


def friendly_timestamp(iso_timestamp: str) -> str:
    try:
        moment = datetime.fromisoformat(iso_timestamp)
        moment = moment.astimezone()
    except (TypeError, ValueError):
        return ""
    now = datetime.now().astimezone()
    if moment.date() == now.date():
        return moment.strftime("%H:%M")
    if moment.year == now.year:
        return f"{MONTH_NAMES[moment.month - 1]} {moment.day}"
    return f"{MONTH_NAMES[moment.month - 1]} {moment.day}, {moment.year}"


class AxiomCalculator:
    """The main application window and its controller."""

    def __init__(self, root: tk.Tk, data_dir: str | os.PathLike[str] | None = None):
        self.root = root
        explicit_storage = data_dir is not None or bool(os.environ.get("AXIOM_CALC_DATA_DIR"))
        resolved_data_dir = resolve_data_dir(data_dir)
        self.using_fallback_data_dir = False
        if not explicit_storage and not is_directory_writable(resolved_data_dir):
            fallback = portable_data_dir()
            if is_directory_writable(fallback):
                resolved_data_dir = fallback
                self.using_fallback_data_dir = True
        self.data_dir = resolved_data_dir
        state = load_state(self.data_dir)
        self.angle_mode: str = state["angle_mode"]
        self.memory: float = float(state["memory"])
        self.history: list[dict] = list(state["history"])[:MAX_HISTORY_ITEMS]

        self.last_answer = 0.0
        self.just_evaluated = False
        self._final_expression_text = ""
        self.second_active = False
        self.history_visible = True
        self._suppress_expression_trace = False
        self._footer_after_id: str | None = None
        self._help_window: tk.Toplevel | None = None
        self._save_warning_shown = False
        self._history_cards: list[HistoryCard] = []

        self._configure_root()
        self._build_ui()
        self._bind_shortcuts()
        self._initialize_state()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.report_callback_exception = self._report_callback_exception  # type: ignore[method-assign]

    # ------------------------------------------------------------------
    # Window and layout
    # ------------------------------------------------------------------
    def _configure_root(self) -> None:
        self.root.configure(bg=BG)
        self.root.title(f"{APP_NAME} — Scientific Calculator")
        self.root.minsize(MIN_WIDTH, MIN_HEIGHT)
        icon = resource_path("assets/axiom.ico")
        if icon.exists():
            try:
                self.root.iconbitmap(default=str(icon))
            except tk.TclError:
                pass

    def _build_ui(self) -> None:
        self.outer = tk.Frame(self.root, bg=BG)
        self.outer.pack(fill="both", expand=True, padx=24, pady=(14, 10))
        self.outer.grid_columnconfigure(0, weight=1)
        self.outer.grid_rowconfigure(1, weight=1)

        self._build_header()

        self.body = tk.Frame(self.outer, bg=BG)
        self.body.grid(row=1, column=0, sticky="nsew")
        self.body.grid_rowconfigure(0, weight=1)
        self.body.grid_columnconfigure(0, weight=1, minsize=590)
        self.body.grid_columnconfigure(1, weight=0, minsize=336)

        self.main = tk.Frame(self.body, bg=BG)
        self.main.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(0, weight=0)
        self.main.grid_rowconfigure(1, weight=1)

        self._build_display(self.main)
        self._build_keypad(self.main)
        self._build_sidebar(self.body)
        self._build_footer()

    def _build_header(self) -> None:
        header = tk.Frame(self.outer, bg=BG)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.grid_columnconfigure(2, weight=1)

        logo = tk.Canvas(
            header, width=38, height=38, bg=BG, highlightthickness=0, bd=0,
        )
        logo.grid(row=0, column=0, sticky="w", padx=(0, 12))
        rounded_polygon(logo, 1, 1, 36, 36, 11, fill=ACCENT, outline="")
        logo.create_text(
            19, 18, text="A", fill=ACCENT_INK,
            font=("Bahnschrift SemiBold", 20), anchor="center",
        )
        logo.create_oval(26, 6, 32, 12, fill="#FFFFFF", outline="")

        brand = tk.Frame(header, bg=BG)
        brand.grid(row=0, column=1, sticky="w")
        tk.Label(
            brand, text="AXIOM", bg=BG, fg=TEXT,
            font=("Bahnschrift SemiBold", 16),
        ).pack(anchor="w")
        tk.Label(
            brand, text="SCIENTIFIC CALCULATOR", bg=BG, fg=MUTED,
            font=("Segoe UI Semibold", 8),
        ).pack(anchor="w", pady=(0, 0))

        right = tk.Frame(header, bg=BG)
        right.grid(row=0, column=3, sticky="e")

        local_chip = tk.Frame(right, bg=BG)
        local_chip.pack(side="left", padx=(0, 20))
        dot = tk.Canvas(
            local_chip, width=8, height=8, bg=BG, highlightthickness=0, bd=0,
        )
        dot.pack(side="left", padx=(0, 5))
        dot.create_oval(1, 1, 7, 7, fill=CYAN, outline="")
        tk.Label(
            local_chip, text="LOCAL", bg=BG, fg=MUTED,
            font=("Segoe UI Semibold", 8),
        ).pack(side="left")

        tk.Label(
            right, text="ANGLE", bg=BG, fg=MUTED,
            font=("Segoe UI Semibold", 8),
        ).pack(side="left", padx=(0, 8))

        self.mode_switch = ModeSwitch(
            right, self.angle_mode, self._on_mode_switch, width=154, height=36,
        )
        self.mode_switch.pack(side="left")

        self.help_button = CalculatorButton(
            right, "?", self.open_help, style="ghost",
            width=34, height=36, radius=10,
            font=("Segoe UI Semibold", 12), palette_bg=BG,
        )
        self.help_button.pack(side="left", padx=(10, 0))

    def _build_display(self, parent: tk.Frame) -> None:
        self.display_card = RoundedCard(
            parent, radius=18, padding=18, fill=PANEL, border=BORDER, height=196,
        )
        self.display_card.grid(row=0, column=0, sticky="ew")
        box = self.display_card.inner
        box.grid_columnconfigure(0, weight=1)
        box.grid_rowconfigure(2, weight=1)

        top = tk.Frame(box, bg=PANEL)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(0, weight=1)
        tk.Label(
            top, text="EXPRESSION", bg=PANEL, fg=MUTED,
            font=("Segoe UI Semibold", 8),
        ).grid(row=0, column=0, sticky="w")
        self.copy_link = LinkButton(
            top, "COPY RESULT", self.copy_result,
            color=ACCENT_BRIGHT, background=PANEL,
            font=("Segoe UI Semibold", 8), after_mouse=self._focus_entry,
        )
        self.copy_link.grid(row=0, column=1, sticky="e")

        self.entry_holder = tk.Frame(box, bg=PANEL, height=46)
        self.entry_holder.grid(row=1, column=0, sticky="ew", pady=(1, 0))
        self.entry_holder.grid_propagate(False)
        self.entry_holder.grid_columnconfigure(0, weight=1)
        self.entry_holder.grid_rowconfigure(0, weight=1)

        self.expr_var = tk.StringVar(master=self.root, value="")
        self.entry = tk.Entry(
            self.entry_holder,
            textvariable=self.expr_var,
            bg=PANEL,
            fg=TEXT,
            insertbackground=ACCENT,
            insertwidth=2,
            selectbackground="#2E4A63",
            selectforeground="#FFFFFF",
            relief="flat",
            bd=0,
            highlightthickness=0,
            font=("Bahnschrift", 20),
            justify="left",
        )
        self.entry.grid(row=0, column=0, sticky="nsew")
        self.entry.bind("<KeyPress>", self._on_entry_key)
        self.entry.bind("<FocusIn>", self._on_entry_focus)
        self.entry.bind("<Button-1>", self._on_entry_click)

        self.placeholder = tk.Label(
            self.entry_holder,
            text="Type a calculation or tap a key",
            bg=PANEL,
            fg=FAINT,
            font=("Bahnschrift", 19),
            anchor="w",
            cursor="xterm",
        )
        self.placeholder.place(x=2, rely=0.5, anchor="w")
        self.placeholder.bind("<Button-1>", self._on_placeholder_click)

        bottom = tk.Frame(box, bg=PANEL)
        bottom.grid(row=2, column=0, sticky="nsew")
        bottom.grid_columnconfigure(0, weight=1)
        bottom.grid_rowconfigure(0, weight=1)

        status = tk.Frame(bottom, bg=PANEL)
        status.grid(row=0, column=0, sticky="sw")
        state_row = tk.Frame(status, bg=PANEL)
        state_row.pack(anchor="w")
        self.state_dot = tk.Canvas(
            state_row, width=10, height=10, bg=PANEL,
            highlightthickness=0, bd=0,
        )
        self.state_dot.pack(side="left", padx=(0, 6))
        self.state_dot.create_oval(2, 2, 8, 8, fill=MUTED, outline="", tags="dot")
        self.state_label = tk.Label(
            state_row, text="READY", bg=PANEL, fg=MUTED,
            font=("Segoe UI Semibold", 8),
        )
        self.state_label.pack(side="left")
        self.answer_note = tk.Label(
            status,
            text="Type an expression or use the keypad.",
            bg=PANEL, fg=MUTED, font=("Segoe UI", 10),
            justify="left", anchor="w", wraplength=235,
        )
        self.answer_note.pack(anchor="w", pady=(4, 0))

        self.answer_label = tk.Label(
            bottom, text="0", bg=PANEL, fg=MUTED,
            font=("Bahnschrift SemiBold", 38), anchor="e",
        )
        self.answer_label.grid(row=0, column=1, sticky="se", padx=(14, 0))

    def _build_keypad(self, parent: tk.Frame) -> None:
        self.keypad = tk.Frame(parent, bg=BG)
        self.keypad.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        self.keypad.grid_rowconfigure(0, weight=1)
        self.keypad.grid_columnconfigure(0, weight=1, uniform="keypad-half")
        self.keypad.grid_columnconfigure(1, weight=1, uniform="keypad-half")

        fn_wrap = tk.Frame(self.keypad, bg=BG)
        fn_wrap.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        fn_wrap.grid_columnconfigure(0, weight=1)
        fn_wrap.grid_columnconfigure(1, weight=1)
        fn_wrap.grid_columnconfigure(2, weight=1)
        fn_wrap.grid_columnconfigure(3, weight=1)
        fn_wrap.grid_rowconfigure(0, weight=0)
        for row in range(1, 6):
            fn_wrap.grid_rowconfigure(row, weight=1, uniform="fn-row")

        self.fn_caption = tk.Label(
            fn_wrap, text="SCIENTIFIC", bg=BG, fg=MUTED,
            font=("Segoe UI Semibold", 8), anchor="w",
        )
        self.fn_caption.grid(
            row=0, column=0, columnspan=4, sticky="w", padx=5, pady=(0, 4),
        )

        self.fn_buttons: list[list[CalculatorButton]] = []
        for r in range(5):
            row_buttons: list[CalculatorButton] = []
            for c in range(4):
                spec = FUNCTION_NORMAL[r][c]
                if r == 0 and c == 0:
                    button = CalculatorButton(
                        fn_wrap, spec.label, self.toggle_second,
                        style="second", radius=13,
                        font=("Segoe UI Semibold", 11),
                        after_mouse=self._focus_entry,
                    )
                    self.second_button = button
                else:
                    button = CalculatorButton(
                        fn_wrap, spec.label,
                        lambda row=r, col=c: self._on_function_key(row, col),
                        style="fn", radius=13,
                        after_mouse=self._focus_entry,
                    )
                button.grid(
                    row=r + 1, column=c, sticky="nsew",
                    padx=4, pady=4,
                )
                row_buttons.append(button)
            self.fn_buttons.append(row_buttons)

        num_wrap = tk.Frame(self.keypad, bg=BG)
        num_wrap.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        for column in range(4):
            num_wrap.grid_columnconfigure(column, weight=1)
        num_wrap.grid_rowconfigure(0, weight=0)
        for row in range(1, 6):
            num_wrap.grid_rowconfigure(row, weight=1, uniform="num-row")

        tk.Label(
            num_wrap, text="KEYPAD", bg=BG, fg=MUTED,
            font=("Segoe UI Semibold", 8), anchor="w",
        ).grid(row=0, column=0, columnspan=4, sticky="w", padx=5, pady=(0, 4))

        self.num_buttons: list[list[CalculatorButton]] = []
        for r, row_specs in enumerate(NUMERIC_GRID):
            row_buttons = []
            for c, (label, action, arg) in enumerate(row_specs):
                style = "num"
                button_font = None
                if action == "clear":
                    style = "clear"
                elif action == "operator":
                    style = "op"
                elif action == "calculate":
                    style = "equals"
                elif action == "backspace":
                    style = "fn"
                    button_font = ("Segoe UI Symbol", 15)
                elif action == "percent":
                    style = "fn"
                    button_font = ("Segoe UI Semibold", 13)
                elif action == "negate":
                    style = "fn"
                    button_font = ("Segoe UI", 15)
                elif label == ".":
                    button_font = ("Bahnschrift SemiBold", 21)
                elif label.isdigit():
                    button_font = ("Bahnschrift SemiBold", 17)
                button = CalculatorButton(
                    num_wrap, label,
                    lambda row=r, col=c: self._on_numeric_key(row, col),
                    style=style, radius=13,
                    font=button_font,
                    after_mouse=self._focus_entry,
                )
                button.grid(
                    row=r + 1, column=c, sticky="nsew",
                    padx=4, pady=4,
                )
                row_buttons.append(button)
            self.num_buttons.append(row_buttons)

    def _build_sidebar(self, parent: tk.Frame) -> None:
        self.sidebar = RoundedCard(
            parent, radius=18, padding=18, fill=PANEL, border=BORDER, width=336,
        )
        self.sidebar.grid(row=0, column=1, sticky="nsew")
        inner = self.sidebar.inner
        inner.grid_columnconfigure(0, weight=1)
        inner.grid_rowconfigure(3, weight=1)

        # --- Memory --------------------------------------------------------
        memory = tk.Frame(inner, bg=PANEL)
        memory.grid(row=0, column=0, sticky="ew")
        memory.grid_columnconfigure(0, weight=1)
        header = tk.Frame(memory, bg=PANEL)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        tk.Label(
            header, text="MEMORY", bg=PANEL, fg=MUTED,
            font=("Segoe UI Semibold", 8),
        ).grid(row=0, column=0, sticky="w")
        self.memory_state_label = tk.Label(
            header, text="EMPTY", bg=PANEL, fg=MUTED,
            font=("Segoe UI Semibold", 8),
        )
        self.memory_state_label.grid(row=0, column=1, sticky="e")
        self.memory_value_label = tk.Label(
            memory, text="0", bg=PANEL, fg=TEXT_SOFT,
            font=("Bahnschrift SemiBold", 24), anchor="w",
        )
        self.memory_value_label.grid(row=1, column=0, sticky="w", pady=(2, 8))

        memory_buttons = tk.Frame(memory, bg=PANEL)
        memory_buttons.grid(row=2, column=0, sticky="ew")
        for column in range(4):
            memory_buttons.grid_columnconfigure(column, weight=1, uniform="mem-btn")
        for column, (label, handler) in enumerate(
            (
                ("MC", self.memory_clear),
                ("MR", self.memory_recall),
                ("M+", self.memory_add),
                ("M−", self.memory_subtract),
            )
        ):
            button = CalculatorButton(
                memory_buttons, label, handler,
                style="memory", height=30, radius=8,
                font=("Segoe UI Semibold", 9),
                after_mouse=self._focus_entry,
            )
            button.grid(row=0, column=column, sticky="ew", padx=3)

        separator = tk.Frame(inner, bg=BORDER_SOFT, height=1)
        separator.grid(row=1, column=0, sticky="ew", pady=(14, 12))

        # --- History header -------------------------------------------------
        history_header = tk.Frame(inner, bg=PANEL)
        history_header.grid(row=2, column=0, sticky="ew")
        history_header.grid_columnconfigure(1, weight=1)
        tk.Label(
            history_header, text="History", bg=PANEL, fg=TEXT,
            font=("Segoe UI Semibold", 16),
        ).grid(row=0, column=0, sticky="w")
        self.history_count = tk.Label(
            history_header, text="0", bg=PANEL_ALT, fg=MUTED,
            font=("Segoe UI Semibold", 8), padx=6, pady=1,
        )
        self.history_count.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.clear_history_link = LinkButton(
            history_header, "CLEAR", self.clear_history,
            color=MUTED, disabled_color=FAINT, background=PANEL,
            font=("Segoe UI Semibold", 8),
        )
        self.clear_history_link.grid(row=0, column=2, sticky="e")

        # --- Scrollable history list ---------------------------------------
        history_holder = tk.Frame(inner, bg=PANEL)
        history_holder.grid(row=3, column=0, sticky="nsew", pady=(9, 0))
        history_holder.grid_rowconfigure(0, weight=1)
        history_holder.grid_columnconfigure(0, weight=1)

        self.history_canvas = tk.Canvas(
            history_holder, bg=PANEL, highlightthickness=0, bd=0,
            yscrollincrement=28,
            yscrollcommand=self._on_history_yview,
        )
        self.history_canvas.grid(row=0, column=0, sticky="nsew")
        self.history_scrollbar = SlimScrollbar(
            history_holder, command=self._on_history_scroll, bg=PANEL,
        )
        self.history_scrollbar.grid(row=0, column=1, sticky="ns", padx=(5, 0))

        self.history_inner = tk.Frame(self.history_canvas, bg=PANEL)
        self._history_window = self.history_canvas.create_window(
            (0, 0), window=self.history_inner, anchor="nw",
        )
        self.history_canvas.bind("<Configure>", self._on_history_canvas_configure)
        self.history_inner.bind("<Configure>", self._on_history_inner_configure)

    def _build_footer(self) -> None:
        footer = tk.Frame(self.outer, bg=BG)
        footer.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        footer.grid_columnconfigure(0, weight=1)
        self.footer_label = tk.Label(
            footer, text=DEFAULT_FOOTER, bg=BG, fg=MUTED,
            font=("Segoe UI", 8), anchor="w",
        )
        self.footer_label.grid(row=0, column=0, sticky="w")
        tk.Label(
            footer, text=f"{APP_NAME.upper()}  {APP_VERSION}   ·   ON-DEVICE",
            bg=BG, fg=FAINT, font=("Segoe UI Semibold", 7), anchor="e",
        ).grid(row=0, column=1, sticky="e")

    # ------------------------------------------------------------------
    # Startup / persistence
    # ------------------------------------------------------------------
    def _initialize_state(self) -> None:
        self._update_memory_ui()
        self._update_function_pad()
        self._refresh_history(reset_scroll=True)
        self._update_placeholder()
        self._show_state("ready")
        self.mode_switch.set_value(self.angle_mode)
        self.expr_var.trace_add("write", self._on_expression_changed)
        self.entry.focus_set()
        if self.using_fallback_data_dir:
            self.root.after(
                300,
                lambda: self.show_status(
                    "Portable mode: history is saved in the data folder beside the app.",
                    duration=4200,
                ),
            )

    def _bind_shortcuts(self) -> None:
        self.root.bind("<F1>", self._on_help_key)
        self.root.bind("<F2>", self._on_angle_key)
        self.root.bind("<Escape>", self._on_escape_key)
        self.root.bind("<Control-h>", self._on_history_key)
        for sequence in ("<Control-Shift-c>", "<Control-Shift-C>"):
            try:
                self.root.bind(sequence, self._on_copy_key)
            except tk.TclError:
                pass
        self.root.bind_all("<MouseWheel>", self._on_mousewheel, add="+")

    def _save(self) -> bool:
        ok = save_state(
            self.data_dir,
            {
                "angle_mode": self.angle_mode,
                "memory": self.memory,
                "history": self.history,
            },
        )
        if not ok and not self._save_warning_shown:
            self._save_warning_shown = True
            self.show_status(
                "Could not save session data. Calculations still work.",
                is_error=True, duration=4000,
            )
        return ok

    def close(self) -> None:
        self._save()
        if self._footer_after_id is not None:
            try:
                self.root.after_cancel(self._footer_after_id)
            except tk.TclError:
                pass
        self.root.destroy()

    # ------------------------------------------------------------------
    # Display state
    # ------------------------------------------------------------------
    def _answer_font(self, text: str) -> tuple:
        length = len(text)
        if length <= 15:
            size = 38
        elif length <= 20:
            size = 32
        elif length <= 26:
            size = 26
        else:
            size = 21
        return ("Bahnschrift SemiBold", size)

    def _show_state(self, kind: str, *, value: float | None = None,
                    error: BaseException | None = None) -> None:
        if kind == "ready":
            answer_text = "0"
            answer_color = MUTED
            state_text, state_color = "READY", MUTED
            note_text = "Type an expression or use the keypad."
            note_color = MUTED
            border = BORDER
            dot_color = MUTED
        elif kind == "live" and value is not None:
            answer_text = "= " + format_number(value)
            answer_color = TEXT
            state_text, state_color = "LIVE PREVIEW", ACCENT
            note_text = "Press Enter to calculate."
            note_color = MUTED
            border = BORDER
            dot_color = ACCENT
        elif kind == "final" and value is not None:
            answer_text = format_number(value)
            answer_color = TEXT
            state_text, state_color = "ANSWER", ACCENT
            mode_word = "degrees" if self.angle_mode == ANGLE_DEGREES else "radians"
            note_text = f"Evaluated in {mode_word}. Added to history."
            note_color = MUTED
            border = BORDER
            dot_color = ACCENT
        elif kind == "live_error" and error is not None:
            answer_text = "—"
            answer_color = MUTED
            state_text, state_color = "IN PROGRESS", MUTED
            note_text = friendly_error(error)
            note_color = MUTED
            border = BORDER
            dot_color = MUTED
        elif kind == "final_error" and error is not None:
            answer_text = "—"
            answer_color = DANGER
            state_text, state_color = "CHECK INPUT", DANGER
            note_text = friendly_error(error)
            note_color = DANGER
            border = "#6B3B46"
            dot_color = DANGER
        else:
            raise ValueError(f"Unknown display state: {kind!r}")

        self.answer_label.configure(
            text=answer_text, fg=answer_color, font=self._answer_font(answer_text),
        )
        self.state_label.configure(text=state_text, fg=state_color)
        self.state_dot.itemconfigure("dot", fill=dot_color)
        self.answer_note.configure(text=note_text, fg=note_color)
        self.display_card.set_border(border)

    def _refresh_preview(self) -> None:
        text = self.expr_var.get()
        if not text.strip():
            self._show_state("ready")
            return
        try:
            value = evaluate(
                text, angle_mode=self.angle_mode, answer=self.last_answer,
                auto_close_parentheses=True,
            )
        except CalculationError as error:
            self._show_state("live_error", error=error)
            return
        self._show_state("live", value=value)

    def _update_placeholder(self) -> None:
        if self.expr_var.get():
            self.placeholder.place_forget()
        else:
            self.placeholder.place(x=2, rely=0.5, anchor="w")

    # ------------------------------------------------------------------
    # Entry and cursor helpers
    # ------------------------------------------------------------------
    def _focus_entry(self) -> None:
        try:
            if self.root.focus_get() is not self.entry:
                self.entry.focus_set()
        except (tk.TclError, KeyError):
            pass

    def _on_entry_focus(self, _event=None) -> None:
        pass

    def _on_entry_click(self, _event=None) -> None:
        pass

    def _on_placeholder_click(self, _event=None) -> str:
        self.entry.focus_set()
        return "break"

    def _get_selection(self) -> tuple[int, int] | None:
        try:
            return int(self.entry.index("sel.first")), int(self.entry.index("sel.last"))
        except tk.TclError:
            return None

    def _ensure_entry_visible(self, index: int) -> None:
        """Keep the editing caret visible without relying on Text's see()."""
        try:
            if index >= len(self.expr_var.get()):
                self.entry.xview_moveto(1.0)
            else:
                self.entry.xview(index)
        except tk.TclError:
            pass

    def _set_expression(self, text: str, caret: int | None = None,
                        *, refresh: bool = True) -> None:
        self._suppress_expression_trace = True
        self.expr_var.set(text)
        self._suppress_expression_trace = False
        if caret is None:
            caret = len(text)
        caret = max(0, min(len(text), caret))
        self.entry.icursor(caret)
        self._ensure_entry_visible(caret)
        self._update_placeholder()
        if refresh:
            self._refresh_preview()

    def _replace_range(self, start: int, end: int, replacement: str,
                       *, caret: int | None = None) -> None:
        text = self.expr_var.get()
        new_text = text[:start] + replacement + text[end:]
        if caret is None:
            caret = start + len(replacement)
        self.just_evaluated = False
        self._final_expression_text = ""
        self._set_expression(new_text, caret, refresh=True)

    def _start_new_if_final(self, *, continue_from_answer: bool = False) -> None:
        if not self.just_evaluated:
            return
        self.just_evaluated = False
        self._final_expression_text = ""
        prefix = "Ans" if continue_from_answer else ""
        self._suppress_expression_trace = True
        self.expr_var.set(prefix)
        self._suppress_expression_trace = False
        self.entry.icursor(len(prefix))
        self._ensure_entry_visible(len(prefix))

    def _insert_smart(self, text: str) -> None:
        """Insert typed text at the caret, honoring selection and result state."""
        if not text:
            return
        text = text.replace("\r", " ").replace("\n", " ")

        if self.just_evaluated:
            first = next((ch for ch in text.lstrip() if not ch.isspace()), "")
            continue_from_answer = first in "+-−×÷*/^%)!"
            self._start_new_if_final(continue_from_answer=continue_from_answer)

        selection = self._get_selection()
        if selection is not None:
            start, end = selection
        else:
            start = int(self.entry.index("insert"))
            end = start

        self.just_evaluated = False
        self._final_expression_text = ""
        self.entry.delete(start, end)
        self.entry.insert(start, text)
        self.entry.icursor(start + len(text))
        self._ensure_entry_visible(start + len(text))

    def _insert_operator(self, symbol: str) -> None:
        if self.just_evaluated:
            self._start_new_if_final(continue_from_answer=True)
        self._insert_smart(symbol)

    def _is_expression_valid(self, text: str) -> tuple[bool, float | None]:
        if not text.strip():
            return False, None
        try:
            return True, evaluate(
                text, angle_mode=self.angle_mode, answer=self.last_answer,
                auto_close_parentheses=True,
            )
        except CalculationError:
            return False, None

    @staticmethod
    def _entirely_negated(text: str) -> str | None:
        stripped = text.strip()
        if not (stripped.startswith("-(") and stripped.endswith(")")):
            return None
        depth = 0
        for index in range(1, len(stripped)):
            ch = stripped[index]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and index != len(stripped) - 1:
                    return None
        if depth != 0:
            return None
        return stripped[2:-1]

    # ------------------------------------------------------------------
    # Scientific actions
    # ------------------------------------------------------------------
    def _apply_function(self, name: str) -> None:
        selection = self._get_selection()
        text = self.expr_var.get()
        if selection is not None:
            start, end = selection
            selected = text[start:end]
            replacement = f"root({selected}, " if name == "root" else f"{name}({selected})"
            self._replace_range(start, end, replacement)
            return

        stripped = text.strip()
        valid, _ = self._is_expression_valid(stripped)
        if valid:
            replacement = f"root({stripped}, " if name == "root" else f"{name}({stripped})"
            self._replace_range(0, len(text), replacement, caret=len(replacement))
            return

        prefix = "root(" if name == "root" else f"{name}("
        self._insert_smart(prefix)

    def _apply_power(self, exponent: str) -> None:
        selection = self._get_selection()
        text = self.expr_var.get()
        if selection is not None:
            start, end = selection
            replacement = f"({text[start:end]})^{exponent}"
            self._replace_range(start, end, replacement)
            return
        stripped = text.strip()
        valid, _ = self._is_expression_valid(stripped)
        if not valid:
            self.show_status(
                f"Enter a value first, then apply x{'²' if exponent == '2' else '³'}.",
                is_error=True,
            )
            return
        replacement = f"({stripped})^{exponent}"
        self._replace_range(0, len(text), replacement, caret=len(replacement))

    def _apply_reciprocal(self) -> None:
        selection = self._get_selection()
        text = self.expr_var.get()
        if selection is not None:
            start, end = selection
            replacement = f"1/({text[start:end]})"
            self._replace_range(start, end, replacement)
            return
        stripped = text.strip()
        valid, _ = self._is_expression_valid(stripped)
        if valid:
            replacement = f"1/({stripped})"
            self._replace_range(0, len(text), replacement, caret=len(replacement))
            return
        self._insert_smart("1/(")

    def _apply_percent(self) -> None:
        selection = self._get_selection()
        text = self.expr_var.get()
        if selection is not None:
            start, end = selection
            replacement = f"({text[start:end]})%"
            self._replace_range(start, end, replacement)
            return
        stripped = text.strip()
        valid, _ = self._is_expression_valid(stripped)
        if not valid:
            self.show_status("Enter a value first, then apply percent.", is_error=True)
            return
        replacement = f"({stripped})%"
        self._replace_range(0, len(text), replacement, caret=len(replacement))

    def _apply_power10(self) -> None:
        selection = self._get_selection()
        text = self.expr_var.get()
        if selection is not None:
            start, end = selection
            replacement = f"10^({text[start:end]})"
            self._replace_range(start, end, replacement)
            return
        stripped = text.strip()
        valid, _ = self._is_expression_valid(stripped)
        if valid:
            replacement = f"10^({stripped})"
            self._replace_range(0, len(text), replacement, caret=len(replacement))
            return
        self._insert_smart("10^(")

    def _toggle_sign(self) -> None:
        selection = self._get_selection()
        text = self.expr_var.get()
        if selection is not None:
            start, end = selection
            selected = text[start:end]
            unwrapped = self._entirely_negated(selected)
            replacement = unwrapped if unwrapped is not None else f"-({selected})"
            self._replace_range(start, end, replacement)
            return
        stripped = text.strip()
        valid, _ = self._is_expression_valid(stripped)
        if valid:
            unwrapped = self._entirely_negated(stripped)
            replacement = unwrapped if unwrapped is not None else f"-({stripped})"
            self._replace_range(0, len(text), replacement, caret=len(replacement))
            return
        self._insert_smart("-")

    def _on_function_key(self, row: int, column: int) -> None:
        grid = FUNCTION_ALT if self.second_active else FUNCTION_NORMAL
        spec = grid[row][column]
        action = spec.action
        if action == "second":
            self.toggle_second()
        elif action == "insert":
            self._insert_smart(spec.arg)
        elif action == "func":
            self._apply_function(spec.arg)
        elif action == "operator":
            self._insert_operator(spec.arg)
        elif action == "power":
            self._apply_power(spec.arg)
        elif action == "reciprocal":
            self._apply_reciprocal()
        elif action == "percent":
            self._apply_percent()
        elif action == "power10":
            self._apply_power10()
        elif action == "root":
            self._apply_function("root")

    def _on_numeric_key(self, row: int, column: int) -> None:
        _label, action, arg = NUMERIC_GRID[row][column]
        if action == "insert":
            self._insert_smart(arg)
        elif action == "operator":
            self._insert_operator(arg)
        elif action == "clear":
            self.clear()
        elif action == "backspace":
            self._backspace()
        elif action == "percent":
            self._apply_percent()
        elif action == "negate":
            self._toggle_sign()
        elif action == "calculate":
            self.calculate()

    def _backspace(self) -> None:
        selection = self._get_selection()
        if selection is not None:
            self._replace_range(selection[0], selection[1], "")
            return
        pos = int(self.entry.index("insert"))
        if pos > 0:
            self._replace_range(pos - 1, pos, "", caret=pos - 1)

    def _delete_forward(self) -> None:
        selection = self._get_selection()
        if selection is not None:
            self._replace_range(selection[0], selection[1], "")
            return
        pos = int(self.entry.index("insert"))
        if pos < len(self.expr_var.get()):
            self._replace_range(pos, pos + 1, "", caret=pos)

    def toggle_second(self) -> None:
        self.second_active = not self.second_active
        self._update_function_pad()

    def _update_function_pad(self) -> None:
        grid = FUNCTION_ALT if self.second_active else FUNCTION_NORMAL
        for row in range(5):
            for column in range(4):
                if row == 0 and column == 0:
                    continue
                self.fn_buttons[row][column].set_text(grid[row][column].label)
        self.second_button.set_style("second_on" if self.second_active else "second")
        if self.second_active:
            self.fn_caption.configure(text="SCIENTIFIC  ·  2ND ACTIVE", fg=ACCENT_BRIGHT)
        else:
            self.fn_caption.configure(text="SCIENTIFIC", fg=MUTED)

    # ------------------------------------------------------------------
    # Entry keyboard handling
    # ------------------------------------------------------------------
    def _on_expression_changed(self, *_args) -> None:
        if self._suppress_expression_trace:
            return
        text = self.expr_var.get()
        if self.just_evaluated and text != self._final_expression_text:
            self.just_evaluated = False
            self._final_expression_text = ""
        self._update_placeholder()
        self._refresh_preview()

    def _on_entry_key(self, event) -> str | None:
        keysym = event.keysym
        state = event.state
        ctrl = bool(state & 0x4)
        shift = bool(state & 0x1)
        char = event.char

        if ctrl:
            key = keysym.lower()
            if key == "v":
                self._paste_from_clipboard()
                return "break"
            if key == "a":
                self.entry.selection_range(0, "end")
                self.entry.icursor("end")
                return "break"
            if key == "h":
                self.toggle_history()
                return "break"
            if key == "c" and shift:
                self.copy_result()
                return "break"
            return None

        if keysym in ("Return", "KP_Enter") or char == "=":
            self.calculate()
            return "break"
        if keysym == "Escape":
            self.clear()
            return "break"
        if keysym == "BackSpace":
            self._backspace()
            return "break"
        if keysym == "Delete":
            self._delete_forward()
            return "break"
        if keysym in ("Left", "Right", "Home", "End", "Up", "Down", "Tab"):
            return None

        numpad_map = {
            "KP_0": "0", "KP_1": "1", "KP_2": "2", "KP_3": "3",
            "KP_4": "4", "KP_5": "5", "KP_6": "6", "KP_7": "7",
            "KP_8": "8", "KP_9": "9",
            "KP_Add": "+", "KP_Subtract": "−", "KP_Multiply": "×",
            "KP_Divide": "÷", "KP_Decimal": ".",
        }
        if keysym in numpad_map:
            self._insert_smart(numpad_map[keysym])
            return "break"

        if not char or ord(char[0]) < 32:
            return None

        char = {
            "*": "×",
            "/": "÷",
            "-": "−",
        }.get(char, char)
        self._insert_smart(char)
        return "break"

    def _paste_from_clipboard(self) -> None:
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            return
        if not text:
            return
        text = " ".join(part.strip() for part in text.splitlines() if part.strip())
        if text:
            self._insert_smart(text)

    def _on_copy_key(self, _event=None) -> str:
        self.copy_result()
        return "break"

    def _on_help_key(self, _event=None) -> str:
        self.open_help()
        return "break"

    def _on_angle_key(self, _event=None) -> str:
        self.toggle_angle_mode()
        return "break"

    def _on_escape_key(self, _event=None) -> str:
        self.clear()
        return "break"

    def _on_history_key(self, _event=None) -> str:
        self.toggle_history()
        return "break"

    # ------------------------------------------------------------------
    # Calculate / copy / clear
    # ------------------------------------------------------------------
    def calculate(self) -> None:
        original = self.expr_var.get()
        if self.just_evaluated and original == self._final_expression_text:
            return
        if not original.strip():
            self._show_state(
                "final_error",
                error=EmptyExpressionError("Enter an expression to calculate."),
            )
            return
        try:
            prepared = complete_parentheses(original.strip())
            value = evaluate(
                prepared, angle_mode=self.angle_mode, answer=self.last_answer,
                auto_close_parentheses=False,
            )
        except CalculationError as error:
            self.just_evaluated = False
            self._show_state("final_error", error=error)
            return

        self.last_answer = float(value)
        self.just_evaluated = True
        self._final_expression_text = prepared

        if prepared != original:
            self._set_expression(prepared, len(prepared), refresh=False)

        self._show_state("final", value=value)
        result_text = format_number(value)
        self._add_history(prepared, result_text, float(value), self.angle_mode)
        self._save()

    def copy_result(self) -> None:
        if self.just_evaluated:
            text = format_for_input(self.last_answer)
        else:
            expression = self.expr_var.get()
            if not expression.strip():
                self.show_status("Nothing to copy yet.", is_error=True)
                return
            try:
                value = evaluate(
                    expression, angle_mode=self.angle_mode, answer=self.last_answer,
                    auto_close_parentheses=True,
                )
            except CalculationError as error:
                self._show_state("final_error", error=error)
                return
            text = format_for_input(value)
        self._copy_text(text, "Copied result to clipboard.")

    def _copy_text(self, text: str, message: str) -> None:
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.root.update_idletasks()
        except tk.TclError:
            self.show_status("Clipboard is not available right now.", is_error=True)
            return
        self.show_status(message)

    def clear(self) -> None:
        self.just_evaluated = False
        self._final_expression_text = ""
        self._set_expression("", 0, refresh=False)
        self._show_state("ready")
        self._focus_entry()

    # ------------------------------------------------------------------
    # Angle mode, history visibility, help
    # ------------------------------------------------------------------
    def _on_mode_switch(self, mode: str) -> None:
        self.set_angle_mode(mode)

    def set_angle_mode(self, mode: str, *, announce: bool = True) -> None:
        if mode not in ANGLE_MODES or mode == self.angle_mode:
            return
        self.angle_mode = mode
        self.mode_switch.set_value(mode)
        if self.just_evaluated:
            self.just_evaluated = False
            self._final_expression_text = ""
        self._refresh_preview()
        self._save()
        if announce:
            self.show_status(
                f"Angle mode: {'Degrees' if mode == ANGLE_DEGREES else 'Radians'}."
            )

    def toggle_angle_mode(self) -> None:
        self.set_angle_mode(ANGLE_RADIANS if self.angle_mode == ANGLE_DEGREES else ANGLE_DEGREES)

    def toggle_history(self) -> None:
        if self.history_visible:
            self.sidebar.grid_remove()
            self.body.grid_columnconfigure(1, minsize=0)
            self.main.grid_configure(padx=(0, 0))
            self.history_visible = False
            self.show_status("History hidden. Press Ctrl+H to bring it back.")
        else:
            self.sidebar.grid()
            self.body.grid_columnconfigure(1, minsize=336)
            self.main.grid_configure(padx=(0, 16))
            self.history_visible = True
            self._refresh_history(reset_scroll=False)
            self.show_status("History shown.")

    def open_help(self) -> None:
        if self._help_window is not None:
            try:
                if self._help_window.winfo_exists():
                    self._help_window.deiconify()
                    self._help_window.lift()
                    self._help_window.focus_set()
                    return
            except tk.TclError:
                pass
            self._help_window = None

        win = tk.Toplevel(self.root)
        self._help_window = win
        win.title(f"{APP_NAME} — Quick Reference")
        win.configure(bg=BG)
        win.resizable(False, False)
        win.transient(self.root)
        icon = resource_path("assets/axiom.ico")
        if icon.exists():
            try:
                win.iconbitmap(default=str(icon))
            except tk.TclError:
                pass
        width, height = 590, 680
        self.root.update_idletasks()
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - width) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - height) // 2)
        win.geometry(f"{width}x{height}+{x}+{y}")
        win.protocol("WM_DELETE_WINDOW", self._close_help)
        win.bind("<Escape>", lambda _e: self._close_help())
        win.bind("<F1>", lambda _e: self._close_help())

        card = RoundedCard(win, radius=18, padding=24, fill=PANEL, border=BORDER)
        card.pack(fill="both", expand=True, padx=18, pady=18)
        inner = card.inner
        inner.grid_columnconfigure(0, weight=1)
        inner.grid_rowconfigure(2, weight=1)

        heading = tk.Frame(inner, bg=PANEL)
        heading.grid(row=0, column=0, sticky="ew")
        heading.grid_columnconfigure(0, weight=1)
        tk.Label(
            heading, text="Quick reference", bg=PANEL, fg=TEXT,
            font=("Bahnschrift SemiBold", 22),
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            heading, text="Axiom · Scientific Calculator", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 9),
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))
        tk.Frame(inner, bg=BORDER_SOFT, height=1).grid(
            row=1, column=0, sticky="ew", pady=(13, 10),
        )

        text_holder = tk.Frame(inner, bg=PANEL)
        text_holder.grid(row=2, column=0, sticky="nsew")
        text_holder.grid_rowconfigure(0, weight=1)
        text_holder.grid_columnconfigure(0, weight=1)
        text = tk.Text(
            text_holder, bg=PANEL, fg=TEXT_SOFT, bd=0, highlightthickness=0,
            wrap="word", padx=0, pady=0, font=("Segoe UI", 10),
            spacing1=1, spacing2=2, spacing3=2, cursor="arrow",
            selectbackground="#2E4A63", selectforeground="#FFFFFF",
        )
        text.grid(row=0, column=0, sticky="nsew")
        scroll = SlimScrollbar(
            text_holder, command=lambda *args: text.yview(*args), bg=PANEL,
        )
        scroll.grid(row=0, column=1, sticky="ns", padx=(5, 0))
        text.configure(yscrollcommand=scroll.set)
        text.tag_configure(
            "label", font=("Segoe UI Semibold", 9), foreground=ACCENT,
            spacing3=5,
        )
        text.tag_configure("heading", font=("Segoe UI Semibold", 9), foreground=ACCENT,
                           spacing1=12, spacing3=5)
        text.tag_configure("body", foreground=TEXT_SOFT, spacing3=6)
        text.tag_configure(
            "mono", font=("Cascadia Mono", 9), foreground=TEXT,
            lmargin1=2, lmargin2=2, spacing2=3, spacing3=5,
        )
        first = True
        for tag, content in HELP_SECTIONS:
            if first and tag == "label":
                first = False
                continue
            text.insert("end", content + ("\n" if not content.endswith("\n") else ""), tag)
        text.configure(state="disabled")

        footer = tk.Frame(inner, bg=PANEL)
        footer.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        footer.grid_columnconfigure(0, weight=1)
        tk.Label(
            footer, text="Tip: type functions directly or press 2nd for extras.",
            bg=PANEL, fg=MUTED, font=("Segoe UI", 9),
        ).grid(row=0, column=0, sticky="w")
        close_button = CalculatorButton(
            footer, "Close", self._close_help, style="ghost",
            width=88, height=34, radius=10,
            font=("Segoe UI Semibold", 10), palette_bg=PANEL,
        )
        close_button.grid(row=0, column=1, sticky="e", padx=(12, 0))

        apply_dark_titlebar(win)
        try:
            win.grab_set()
        except tk.TclError:
            pass
        win.after_idle(self._focus_help)

    def _focus_help(self) -> None:
        if self._help_window is None:
            return
        try:
            self._help_window.focus_set()
        except tk.TclError:
            pass

    def _close_help(self) -> None:
        win = self._help_window
        self._help_window = None
        if win is not None:
            try:
                win.grab_release()
                win.destroy()
            except tk.TclError:
                pass
        try:
            self.root.after_idle(self._focus_entry)
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    # History
    # ------------------------------------------------------------------
    def _add_history(self, expression: str, result_text: str, value: float,
                     angle_mode: str) -> bool:
        if self.history:
            newest = self.history[0]
            if (
                newest.get("expression") == expression
                and newest.get("result") == result_text
                and newest.get("angle_mode") == angle_mode
            ):
                return False
        entry = {
            "expression": expression,
            "result": result_text,
            "value": float(value),
            "angle_mode": angle_mode,
            "timestamp": history_now(),
        }
        self.history.insert(0, entry)
        del self.history[MAX_HISTORY_ITEMS:]
        self._refresh_history(reset_scroll=True)
        return True

    def _refresh_history(self, *, reset_scroll: bool = False) -> None:
        for child in self.history_inner.winfo_children():
            child.destroy()
        self._history_cards.clear()

        if not self.history:
            self._build_history_empty_state()
        else:
            for entry in self.history:
                card = HistoryCard(
                    self.history_inner,
                    expression=entry.get("expression", ""),
                    result=entry.get("result", ""),
                    angle_mode=entry.get("angle_mode", ANGLE_DEGREES),
                    timestamp=friendly_timestamp(entry.get("timestamp", "")),
                    on_load=lambda item=entry: self._load_history_entry(item),
                    on_copy=lambda item=entry: self._copy_history_result(item),
                )
                card.pack(fill="x", padx=(0, 4), pady=(0, 8))
                self._history_cards.append(card)

        self.history_count.configure(text=str(len(self.history)))
        self.clear_history_link.set_enabled(bool(self.history))
        if reset_scroll:
            self.history_canvas.yview_moveto(0.0)
        self.history_inner.update_idletasks()
        self._sync_history_scroll()

    def _build_history_empty_state(self) -> None:
        empty = tk.Frame(self.history_inner, bg=PANEL)
        empty.pack(fill="both", expand=True, padx=2, pady=(16, 0))

        icon = tk.Canvas(
            empty, width=72, height=72, bg=PANEL, highlightthickness=0, bd=0,
        )
        icon.pack(pady=(20, 10))
        icon.create_oval(
            11, 11, 61, 61, outline=BORDER_STRONG, width=2,
        )
        icon.create_line(36, 20, 36, 36, fill=ACCENT, width=3,
                         capstyle="round", joinstyle="round")
        icon.create_line(36, 36, 47, 43, fill=ACCENT, width=3,
                         capstyle="round", joinstyle="round")
        icon.create_oval(32, 32, 40, 40, fill=ACCENT, outline="")
        tk.Label(
            empty, text="No calculations yet", bg=PANEL, fg=TEXT_SOFT,
            font=("Segoe UI Semibold", 12),
        ).pack()
        tk.Label(
            empty, text="Your results will be saved here\nautomatically.",
            bg=PANEL, fg=MUTED, font=("Segoe UI", 9), justify="center",
        ).pack(pady=(6, 0))

    def _sync_history_scroll(self) -> None:
        try:
            self.history_canvas.update_idletasks()
            canvas_width = max(1, self.history_canvas.winfo_width())
            canvas_height = max(1, self.history_canvas.winfo_height())
            self.history_canvas.itemconfigure(self._history_window, width=canvas_width)
            content_height = self.history_inner.winfo_reqheight()
            if not self.history:
                content_height = canvas_height
            elif content_height < canvas_height:
                content_height = canvas_height
            self.history_canvas.configure(
                scrollregion=(0, 0, canvas_width, max(1, content_height)),
            )
        except tk.TclError:
            pass

    def _on_history_canvas_configure(self, event) -> None:
        self.history_canvas.itemconfigure(self._history_window, width=event.width)
        self._sync_history_scroll()

    def _on_history_inner_configure(self, _event=None) -> None:
        self._sync_history_scroll()

    def _on_history_scroll(self, *args) -> None:
        self.history_canvas.yview(*args)

    def _on_history_yview(self, first, last) -> None:
        self.history_scrollbar.set(first, last)

    def _pointer_in_history(self, widget) -> bool:
        current = widget
        for _ in range(20):
            if current is self.history_canvas:
                return True
            current = getattr(current, "master", None)
            if current is None:
                return False
        return False

    def _on_mousewheel(self, event) -> str | None:
        try:
            if not self.history_visible:
                return None
            if not self._pointer_in_history(event.widget):
                return None
            delta = event.delta
            if delta == 0:
                return None
            steps = -int(delta / 120)
            if steps == 0:
                steps = -1 if delta > 0 else 1
            self.history_canvas.yview_scroll(steps, "units")
            return "break"
        except tk.TclError:
            return None

    def _load_history_entry(self, entry: dict) -> None:
        mode = entry.get("angle_mode", self.angle_mode)
        if mode in ANGLE_MODES and mode != self.angle_mode:
            self.set_angle_mode(mode, announce=False)
        self.just_evaluated = False
        self._final_expression_text = ""
        expression = entry.get("expression", "")
        self._set_expression(expression, len(expression), refresh=True)
        self._focus_entry()
        self.show_status("Loaded from history. Press Enter to calculate.")

    def _copy_history_result(self, entry: dict) -> None:
        try:
            text = format_for_input(float(entry.get("value", 0.0)))
        except (TypeError, ValueError, OverflowError):
            return
        self._copy_text(text, "Copied result to clipboard.")
        self._focus_entry()

    def clear_history(self) -> None:
        if not self.history:
            return
        should_clear = messagebox.askyesno(
            "Clear history",
            "Clear all saved calculations? This cannot be undone.",
            parent=self.root,
            icon="warning",
        )
        if not should_clear:
            return
        self.history.clear()
        self._refresh_history(reset_scroll=True)
        self._save()
        self.show_status("History cleared.")
        self._focus_entry()

    # ------------------------------------------------------------------
    # Memory
    # ------------------------------------------------------------------
    def _update_memory_ui(self) -> None:
        if self.memory == 0:
            value_text = "0"
            value_color = TEXT_SOFT
            state_text = "EMPTY"
            state_color = MUTED
        else:
            value_text = format_number(self.memory)
            value_color = TEXT
            state_text = "IN MEMORY"
            state_color = ACCENT
        size = 24 if len(value_text) <= 16 else 18 if len(value_text) <= 22 else 14
        self.memory_value_label.configure(
            text=value_text, fg=value_color,
            font=("Bahnschrift SemiBold", size),
        )
        self.memory_state_label.configure(text=state_text, fg=state_color)

    def _current_numeric_value(self) -> float:
        if self.just_evaluated:
            return self.last_answer
        text = self.expr_var.get()
        if not text.strip():
            raise EmptyExpressionError("Enter a value first.")
        return evaluate(
            text, angle_mode=self.angle_mode, answer=self.last_answer,
            auto_close_parentheses=True,
        )

    def _memory_store(self, value: float, message: str) -> None:
        if not math.isfinite(value):
            self.show_status("That memory value is too large.", is_error=True)
            return
        self.memory = float(value)
        self._update_memory_ui()
        self._save()
        self.show_status(message)

    def memory_add(self) -> None:
        try:
            value = self._current_numeric_value()
        except CalculationError as error:
            self.show_status(friendly_error(error), is_error=True)
            return
        new_value = self.memory + value
        self._memory_store(new_value, f"Added {format_number(value)} to memory.")

    def memory_subtract(self) -> None:
        try:
            value = self._current_numeric_value()
        except CalculationError as error:
            self.show_status(friendly_error(error), is_error=True)
            return
        new_value = self.memory - value
        self._memory_store(new_value, f"Subtracted {format_number(value)} from memory.")

    def memory_recall(self) -> None:
        text = format_for_input(self.memory)
        if self.memory < 0:
            text = f"({text})"
        self._insert_smart(text)
        self._focus_entry()
        self.show_status("Recalled memory.")

    def memory_clear(self) -> None:
        self.memory = 0.0
        self._update_memory_ui()
        self._save()
        self.show_status("Memory cleared.")

    # ------------------------------------------------------------------
    # Footer status
    # ------------------------------------------------------------------
    def show_status(self, message: str, *, is_error: bool = False,
                    duration: int = 2200) -> None:
        if self._footer_after_id is not None:
            try:
                self.root.after_cancel(self._footer_after_id)
            except tk.TclError:
                pass
            self._footer_after_id = None
        color = DANGER if is_error else ACCENT_BRIGHT
        self.footer_label.configure(text=message, fg=color)
        try:
            self._footer_after_id = self.root.after(duration, self._restore_footer)
        except tk.TclError:
            self._footer_after_id = None

    def _restore_footer(self) -> None:
        self._footer_after_id = None
        try:
            self.footer_label.configure(text=DEFAULT_FOOTER, fg=MUTED)
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    # Error reporting
    # ------------------------------------------------------------------
    def _report_callback_exception(self, exc_type, exc_value, exc_tb) -> None:
        details = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        log_path = self.data_dir / "axiom-error.log"
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write(f"\n[{datetime.now().isoformat(timespec='seconds')}]\n{details}\n")
        except OSError:
            log_path = None
        location = f"\n\nDetails were written to:\n{log_path}" if log_path else ""
        try:
            messagebox.showerror(
                f"{APP_NAME} — Unexpected error",
                "Axiom hit an unexpected problem. Your saved calculations are still in place."
                + location,
                parent=self.root,
            )
        except tk.TclError:
            pass


def run(data_dir: str | None = None) -> None:
    root = tk.Tk()
    root.withdraw()
    app = AxiomCalculator(root, data_dir=data_dir)
    center_window(root, WINDOW_WIDTH, WINDOW_HEIGHT)
    root.deiconify()
    root.after_idle(lambda: apply_dark_titlebar(root))
    root.after(80, app._focus_entry)
    root.mainloop()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Axiom — a local scientific calculator.",
    )
    parser.add_argument(
        "--data-dir", default=None,
        help="Store history and settings in this folder instead of the default.",
    )
    args = parser.parse_args(argv)
    enable_dpi_awareness()
    run(args.data_dir)


if __name__ == "__main__":
    main()
