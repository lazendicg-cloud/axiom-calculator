"""Custom-drawn Tk widgets that give Axiom its instrument-panel look.

Everything here is built with the Python standard library. The widgets keep
keyboard focus, pointer pressed feedback, and visible focus rings.
"""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from typing import Callable


# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------

BG = "#080D13"
PANEL = "#111923"
PANEL_ALT = "#0E151E"
PANEL_RAISED = "#141E29"
BORDER = "#263548"
BORDER_SOFT = "#1C2835"
BORDER_STRONG = "#34485E"
TEXT = "#F5F8FC"
TEXT_SOFT = "#C2CFDF"
MUTED = "#92A3B7"
FAINT = "#7B8EA5"
ACCENT = "#FFA85C"
ACCENT_BRIGHT = "#FFC183"
ACCENT_INK = "#1D1308"
ACCENT_SOFT = "#37271A"
CYAN = "#84DDF7"
CYAN_BG = "#143541"
DANGER = "#FF8F97"
DANGER_BG = "#2D1C25"


BUTTON_STYLES: dict[str, dict] = {
    "num": {
        "fill": "#192532",
        "hover": "#213346",
        "pressed": "#121C27",
        "border": "#2C3D51",
        "fg": TEXT,
        "font": ("Segoe UI Semibold", 14),
        "focus": ACCENT,
    },
    "fn": {
        "fill": "#121B25",
        "hover": "#192735",
        "pressed": "#0D151D",
        "border": "#223143",
        "fg": TEXT_SOFT,
        "font": ("Segoe UI", 11),
        "focus": ACCENT,
    },
    "op": {
        "fill": "#1A2B3C",
        "hover": "#253C53",
        "pressed": "#132231",
        "border": "#314C67",
        "fg": "#FFC27C",
        "font": ("Segoe UI Semibold", 19),
        "focus": ACCENT_BRIGHT,
    },
    "equals": {
        "fill": ACCENT,
        "hover": "#FFBD7E",
        "pressed": "#E99C55",
        "border": "#FFD09F",
        "fg": ACCENT_INK,
        "font": ("Segoe UI Semibold", 20),
        "focus": "#FFFFFF",
    },
    "clear": {
        "fill": "#281E27",
        "hover": "#3A2832",
        "pressed": "#1F161D",
        "border": "#46313F",
        "fg": "#FFA3AB",
        "font": ("Segoe UI Semibold", 11),
        "focus": ACCENT_BRIGHT,
    },
    "second": {
        "fill": "#121D28",
        "hover": "#1A2C3C",
        "pressed": "#0D151D",
        "border": "#24394C",
        "fg": CYAN,
        "font": ("Segoe UI Semibold", 11),
        "focus": ACCENT_BRIGHT,
    },
    "second_on": {
        "fill": "#1A4658",
        "hover": "#20566C",
        "pressed": "#143643",
        "border": CYAN,
        "fg": "#DDF8FF",
        "font": ("Segoe UI Semibold", 11),
        "focus": "#FFFFFF",
    },
    "memory": {
        "fill": "#16212E",
        "hover": "#203144",
        "pressed": "#101820",
        "border": "#26384A",
        "fg": TEXT_SOFT,
        "font": ("Segoe UI Semibold", 9),
        "focus": ACCENT,
    },
    "ghost": {
        "fill": "#111923",
        "hover": "#1B2939",
        "pressed": "#0C131B",
        "border": "#28394C",
        "fg": TEXT_SOFT,
        "font": ("Segoe UI Semibold", 11),
        "focus": ACCENT,
    },
}


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------


def rounded_polygon(canvas: tk.Canvas, x1: float, y1: float, x2: float, y2: float,
                    radius: float, **kwargs):
    """Draw a rounded rectangle as a smoothed polygon and return its item id."""
    radius = max(0.0, min(radius, (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    return canvas.create_polygon(
        [
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1,
            x1 + radius, y1,
        ],
        smooth=True,
        splinesteps=20,
        **kwargs,
    )


def _paint_button(canvas: tk.Canvas, style: dict, width: int, height: int,
                  radius: float, hovered: bool, pressed: bool, focused: bool,
                  enabled: bool) -> None:
    canvas.delete("button")
    if width <= 1 or height <= 1:
        return

    fill = style["fill"]
    border = style["border"]
    fg = style["fg"]
    if not enabled:
        fill, border, fg = PANEL_ALT, BORDER_SOFT, FAINT
    elif pressed:
        fill = style["pressed"]
        border = style.get("focus", BORDER_STRONG)
    elif hovered:
        fill = style["hover"]
        border = style.get("focus", BORDER_STRONG)

    rounded_polygon(canvas, 0, 0, width - 1, height - 1, radius,
                    fill=border, outline="", tags="button")
    if width > 2 and height > 2:
        rounded_polygon(canvas, 1, 1, width - 2, height - 2, max(0, radius - 1),
                        fill=fill, outline="", tags="button")

    if focused and enabled:
        rounded_polygon(
            canvas, 3, 3, width - 4, height - 4, max(0, radius - 3),
            fill="", outline=style.get("focus", ACCENT), width=2, tags="button",
        )

    canvas.create_text(
        width / 2, height / 2 - 1, text=canvas._button_text,  # type: ignore[attr-defined]
        fill=fg, font=canvas._button_font, anchor="center", tags="button",  # type: ignore[attr-defined]
    )


class CalculatorButton(tk.Canvas):
    """A rounded, focusable push button that works with mouse and keyboard."""

    def __init__(
        self,
        parent: tk.Misc,
        text: str,
        command: Callable[[], None],
        *,
        style: str = "num",
        width: int = 68,
        height: int = 48,
        radius: float = 14,
        font: tuple | None = None,
        after_mouse: Callable[[], None] | None = None,
        takefocus: bool = True,
        palette_bg: str | None = None,
    ):
        bg = palette_bg or parent.cget("bg")
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=bg,
            highlightthickness=0,
            bd=0,
            takefocus=1 if takefocus else 0,
            cursor="hand2",
        )
        self._style_name = style
        self._style = BUTTON_STYLES[style]
        self._button_text = text
        self._button_font = font or self._style["font"]
        self._radius = radius
        self._command = command
        self._after_mouse = after_mouse
        self._hovered = False
        self._pressed = False
        self._focused = False
        self._enabled = True
        self._width = width
        self._height = height

        self.bind("<Configure>", self._on_configure)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<KeyPress-space>", self._on_keyboard_invoke)
        self.bind("<KeyPress-Return>", self._on_keyboard_invoke)
        self.bind("<KeyPress-KP_Enter>", self._on_keyboard_invoke)
        self._redraw()

    # -- public API -------------------------------------------------------
    def set_text(self, text: str) -> None:
        self._button_text = text
        self._redraw()

    def set_style(self, style: str) -> None:
        self._style_name = style
        self._style = BUTTON_STYLES[style]
        self._button_font = self._style["font"]
        self._redraw()

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow",
                       takefocus=1 if enabled else 0)
        self._redraw()

    def invoke(self) -> None:
        if self._enabled:
            self._command()

    # -- events -----------------------------------------------------------
    def _on_configure(self, event) -> None:
        self._width, self._height = event.width, event.height
        self._redraw()

    def _on_enter(self, _event=None) -> None:
        self._hovered = True
        self._redraw()

    def _on_leave(self, _event=None) -> None:
        self._hovered = False
        self._pressed = False
        self._redraw()

    def _on_press(self, event) -> None:
        self.focus_set()
        if self._enabled:
            self._pressed = True
            self._redraw()
        return "break"

    def _on_release(self, event) -> None:
        was_pressed = self._pressed
        self._pressed = False
        inside = 0 <= event.x <= self._width and 0 <= event.y <= self._height
        self._redraw()
        if was_pressed and inside and self._enabled:
            self._command()
            if self._after_mouse is not None:
                self.after_idle(self._after_mouse)
        return "break"

    def _on_focus_in(self, _event=None) -> None:
        self._focused = True
        self._redraw()

    def _on_focus_out(self, _event=None) -> None:
        self._focused = False
        self._running_keyboard = False
        self._redraw()

    def _on_keyboard_invoke(self, _event=None) -> str:
        self.invoke()
        return "break"

    def _redraw(self) -> None:
        _paint_button(
            self, self._style, self._width, self._height, self._radius,
            self._hovered, self._pressed, self._focused, self._enabled,
        )


class RoundedCard(tk.Canvas):
    """A rounded panel whose content lives in the ``inner`` frame."""

    def __init__(
        self,
        parent: tk.Misc,
        *,
        radius: float = 18,
        padding: int = 18,
        fill: str = PANEL,
        border: str = BORDER,
        height: int | None = None,
        width: int | None = None,
    ):
        options = {
            "bg": parent.cget("bg"),
            "highlightthickness": 0,
            "bd": 0,
        }
        if height is not None:
            options["height"] = height
        if width is not None:
            options["width"] = width
        super().__init__(parent, **options)
        self._radius = radius
        self._padding = padding
        self._fill = fill
        self._border = border
        self._width = 1
        self._height = height or 1
        self.inner = tk.Frame(self, bg=fill)
        self._window = self.create_window(
            padding, padding, window=self.inner, anchor="nw",
        )
        self.bind("<Configure>", self._on_configure)

    def set_border(self, border: str) -> None:
        if border != self._border:
            self._border = border
            self._redraw()

    def _on_configure(self, event) -> None:
        self._width, self._height = event.width, event.height
        self._redraw()

    def _redraw(self) -> None:
        w, h = self._width, self._height
        if w <= 2 or h <= 2:
            return
        self.delete("chrome")
        rounded_polygon(
            self, 0, 0, w - 1, h - 1, self._radius,
            fill=self._border, outline="", tags="chrome",
        )
        if w > 2 and h > 2:
            rounded_polygon(
                self, 1, 1, w - 2, h - 2, max(0, self._radius - 1),
                fill=self._fill, outline="", tags="chrome",
            )
        self.tag_lower("chrome")
        self.coords(self._window, self._padding, self._padding)
        self.itemconfigure(
            self._window,
            width=max(1, w - 2 * self._padding),
            height=max(1, h - 2 * self._padding),
        )


class LinkButton(tk.Label):
    """A compact text action with hover, focus, and keyboard activation."""

    def __init__(
        self,
        parent: tk.Misc,
        text: str,
        command: Callable[[], None],
        *,
        color: str = ACCENT_BRIGHT,
        disabled_color: str = FAINT,
        background: str = PANEL,
        font: tuple = ("Segoe UI Semibold", 8),
        after_mouse: Callable[[], None] | None = None,
        takefocus: bool = True,
    ):
        super().__init__(
            parent,
            text=text,
            bg=background,
            fg=color,
            font=font,
            cursor="hand2",
            takefocus=1 if takefocus else 0,
            padx=3,
            pady=2,
            highlightthickness=1,
            highlightbackground=background,
            highlightcolor=color,
        )
        self._command = command
        self._color = color
        self._disabled_color = disabled_color
        self._background = background
        self._after_mouse = after_mouse
        self._enabled = True
        self._hovered = False
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Return>", self._on_key)
        self.bind("<space>", self._on_key)

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self.configure(
            cursor="hand2" if enabled else "arrow",
            takefocus=1 if enabled else 0,
            fg=self._color if enabled else self._disabled_color,
        )

    def _on_enter(self, _event=None) -> None:
        if self._enabled:
            self._hovered = True
            self.configure(fg="#FFFFFF")

    def _on_leave(self, _event=None) -> None:
        self._hovered = False
        if self._enabled:
            self.configure(fg=self._color)

    def _on_click(self, _event=None) -> str:
        if self._enabled:
            self._command()
            if self._after_mouse is not None:
                self.after_idle(self._after_mouse)
        return "break"

    def _on_key(self, _event=None) -> str:
        if self._enabled:
            self._command()
        return "break"


class ModeSwitch(tk.Canvas):
    """A two-option DEG/RAD segmented control."""

    def __init__(
        self,
        parent: tk.Misc,
        value: str,
        command: Callable[[str], None],
        *,
        width: int = 154,
        height: int = 36,
    ):
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=parent.cget("bg"),
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            takefocus=1,
        )
        self._value = value
        self._command = command
        self._hovered_side: str | None = None
        self._focused = False
        self._width = width
        self._height = height
        self.bind("<Configure>", self._on_configure)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<space>", self._on_toggle)
        self.bind("<Left>", self._on_left)
        self.bind("<Right>", self._on_right)
        self._redraw()

    def set_value(self, value: str) -> None:
        self._value = value
        self._redraw()

    def _side_at(self, x: float) -> str:
        return "DEG" if x < self._width / 2 else "RAD"

    def _select(self, side: str) -> None:
        if side == self._value:
            return
        self._value = side
        self._redraw()
        self._command(side)

    def _on_configure(self, event) -> None:
        self._width, self._height = event.width, event.height
        self._redraw()

    def _on_click(self, event) -> str:
        self.focus_set()
        self._select(self._side_at(event.x))
        return "break"

    def _on_motion(self, event) -> None:
        side = self._side_at(event.x)
        if side != self._hovered_side:
            self._hovered_side = side
            self._redraw()

    def _on_leave(self, _event=None) -> None:
        self._hovered_side = None
        self._redraw()

    def _on_focus_in(self, _event=None) -> None:
        self._focused = True
        self._redraw()

    def _on_focus_out(self, _event=None) -> None:
        self._focused = False
        self._redraw()

    def _on_toggle(self, _event=None) -> str:
        self._select("RAD" if self._value == "DEG" else "DEG")
        return "break"

    def _on_left(self, _event=None) -> str:
        self._select("DEG")
        return "break"

    def _on_right(self, _event=None) -> str:
        self._select("RAD")
        return "break"

    def _redraw(self) -> None:
        self.delete("all")
        w, h = self._width, self._height
        if w <= 2 or h <= 2:
            return

        rounded_polygon(self, 0, 0, w - 1, h - 1, 11, fill=BORDER, outline="")
        rounded_polygon(self, 1, 1, w - 2, h - 2, 10, fill=PANEL_ALT, outline="")

        pad = 3
        middle = w / 2
        for side, x1, x2 in (("DEG", pad, middle - 1), ("RAD", middle + 1, w - pad - 1)):
            active = side == self._value
            if active:
                rounded_polygon(self, x1, pad, x2, h - pad - 1, 8,
                                fill=ACCENT, outline="")
                text_color = ACCENT_INK
            else:
                if self._hovered_side == side:
                    rounded_polygon(self, x1, pad, x2, h - pad - 1, 8,
                                    fill="#172332", outline="")
                text_color = TEXT_SOFT if self._hovered_side == side else MUTED
            self.create_text(
                (x1 + x2) / 2, h / 2 - 1, text=side, fill=text_color,
                font=("Segoe UI Semibold", 9), anchor="center",
            )

        if self._focused:
            rounded_polygon(self, 2, 2, w - 3, h - 3, 9,
                            fill="", outline="#FFFFFF", width=2)


class SlimScrollbar(tk.Canvas):
    """A quiet scrollbar used beside the history list."""

    def __init__(self, parent: tk.Misc, command: Callable[..., None], *, bg: str = PANEL):
        super().__init__(parent, width=8, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self._command = command
        self._first = 0.0
        self._last = 1.0
        self._drag_offset: float | None = None
        self._hovered = False
        self._height = 1
        self._width = 8
        self.bind("<Configure>", self._on_configure)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)

    def set(self, first, last) -> None:
        self._first = max(0.0, min(1.0, float(first)))
        self._last = max(0.0, min(1.0, float(last)))
        self._redraw()

    def _thumb_geometry(self) -> tuple[float, float]:
        h = max(1, self._height)
        pad = 3
        first = max(0.0, min(1.0, self._first))
        last = max(first, min(1.0, self._last))
        y1 = pad + first * (h - 2 * pad)
        y2 = pad + last * (h - 2 * pad)
        if y2 - y1 < 28:
            mid = (y1 + y2) / 2
            y1 = max(pad, mid - 14)
            y2 = min(h - pad, y1 + 28)
            y1 = max(pad, y2 - 28)
        return y1, y2

    def _on_configure(self, event) -> None:
        self._width, self._height = event.width, event.height
        self._redraw()

    def _on_enter(self, _event=None) -> None:
        self._hovered = True
        self._redraw()

    def _on_leave(self, _event=None) -> None:
        self._hovered = False
        self._redraw()

    def _on_press(self, event) -> str:
        y1, y2 = self._thumb_geometry()
        if y1 <= event.y <= y2:
            self._drag_offset = event.y - y1
        else:
            self._drag_offset = (y2 - y1) / 2
            self._jump_to(event.y)
        return "break"

    def _on_drag(self, event) -> str:
        if self._drag_offset is not None:
            self._jump_to(event.y)
        return "break"

    def _on_release(self, _event=None) -> str:
        self._drag_offset = None
        return "break"

    def _jump_to(self, pointer_y: float) -> None:
        y1, y2 = self._thumb_geometry()
        offset = self._drag_offset if self._drag_offset is not None else (y2 - y1) / 2
        pad = 3
        travel = max(1, self._height - 2 * pad - (y2 - y1))
        fraction = (pointer_y - offset - pad) / travel
        self._command("moveto", max(0.0, min(1.0, fraction)))

    def _redraw(self) -> None:
        self.delete("all")
        if self._last - self._first >= 0.999 or self._height <= 4:
            return
        y1, y2 = self._thumb_geometry()
        fill = BORDER_STRONG if self._hovered else BORDER
        rounded_polygon(self, 1, y1, self._width - 1, y2, 3, fill=fill, outline="")


def ellipsize(text: str, font: tkfont.Font, max_width: float) -> str:
    """Shorten text with an ellipsis so it fits inside max_width pixels."""
    if max_width <= 0:
        return "…"
    if font.measure(text) <= max_width:
        return text
    ellipsis = "…"
    low, high = 0, len(text)
    while low < high:
        middle = (low + high + 1) // 2
        candidate = text[:middle].rstrip() + ellipsis
        if font.measure(candidate) <= max_width:
            low = middle
        else:
            high = middle - 1
    return text[:low].rstrip() + ellipsis


class HistoryCard(tk.Canvas):
    """A tappable, keyboard-focusable history row."""

    def __init__(
        self,
        parent: tk.Misc,
        *,
        expression: str,
        result: str,
        angle_mode: str,
        timestamp: str,
        on_load: Callable[[], None],
        on_copy: Callable[[], None],
        background: str = PANEL,
    ):
        super().__init__(
            parent,
            height=90,
            bg=background,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            takefocus=1,
        )
        self._expression = expression
        self._result = result
        self._angle_mode = angle_mode
        self._timestamp = timestamp
        self._on_load = on_load
        self._on_copy = on_copy
        self._hovered = False
        self._focused = False
        self._copy_hovered = False
        self._width = 1
        self._height = 90
        self._copy_rect = (0, 0, 0, 0)
        self._expr_font = tkfont.Font(family="Cascadia Mono", size=9)
        self._meta_font = tkfont.Font(family="Segoe UI", size=8)
        self._result_font = tkfont.Font(family="Bahnschrift SemiBold", size=17)
        self._link_font = tkfont.Font(family="Segoe UI Semibold", size=7)

        self.bind("<Configure>", self._on_configure)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Motion>", self._on_motion)
        self.bind("<Button-1>", self._on_click)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<Return>", self._on_key_load)
        self.bind("<space>", self._on_key_load)
        self.bind("<Control-c>", self._on_key_copy)
        self.bind("<Control-C>", self._on_key_copy)

    def _on_configure(self, event) -> None:
        self._width, self._height = event.width, event.height
        self._redraw()

    def _on_enter(self, _event=None) -> None:
        self._hovered = True
        self._redraw()

    def _on_leave(self, _event=None) -> None:
        self._hovered = False
        self._copy_hovered = False
        self._redraw()

    def _on_motion(self, event) -> None:
        x1, y1, x2, y2 = self._copy_rect
        hovered = x1 <= event.x <= x2 and y1 <= event.y <= y2
        if hovered != self._copy_hovered:
            self._copy_hovered = hovered
            self._redraw()

    def _on_click(self, event) -> str:
        self.focus_set()
        x1, y1, x2, y2 = self._copy_rect
        if x1 <= event.x <= x2 and y1 <= event.y <= y2:
            self._on_copy()
        else:
            self._on_load()
        return "break"

    def _on_focus_in(self, _event=None) -> None:
        self._focused = True
        self._redraw()

    def _on_focus_out(self, _event=None) -> None:
        self._focused = False
        self._redraw()

    def _on_key_load(self, _event=None) -> str:
        self._on_load()
        return "break"

    def _on_key_copy(self, _event=None) -> str:
        self._on_copy()
        return "break"

    def _redraw(self) -> None:
        self.delete("all")
        w, h = self._width, self._height
        if w <= 4 or h <= 4:
            return

        if self._hovered or self._focused:
            border = ACCENT if self._focused else BORDER_STRONG
            fill = "#172433"
        else:
            border, fill = "#233243", "#131D28"

        rounded_polygon(self, 0, 0, w - 1, h - 1, 11, fill=border, outline="")
        rounded_polygon(self, 1, 1, w - 2, h - 2, 10, fill=fill, outline="")
        if self._focused:
            rounded_polygon(self, 2, 2, w - 3, h - 3, 9,
                            fill="", outline=ACCENT_BRIGHT, width=1)

        pad = 13
        top_y = 15
        meta = f"{self._angle_mode}  ·  {self._timestamp}"
        meta_width = self._meta_font.measure(meta)
        self.create_text(w - pad, top_y, text=meta, fill=MUTED,
                         font=self._meta_font, anchor="ne")
        expr_width = max(0, w - 2 * pad - meta_width - 10)
        expression = ellipsize(self._expression, self._expr_font, expr_width)
        self.create_text(pad, top_y, text=expression, fill=TEXT_SOFT,
                         font=self._expr_font, anchor="nw")

        # Bottom row: result on the left, a COPY hit target on the right.
        link_width = self._link_font.measure("COPY") + 10
        x2 = w - 9
        x1 = x2 - link_width
        y2 = h - 7
        y1 = y2 - 22
        self._copy_rect = (x1, y1, x2, y2)
        if self._copy_hovered:
            rounded_polygon(self, x1, y1, x2, y2, 6,
                            fill="#223448", outline="#39526B")
        self.create_text((x1 + x2) / 2, (y1 + y2) / 2 - 1, text="COPY",
                         fill=ACCENT_BRIGHT if self._copy_hovered else ACCENT,
                         font=self._link_font, anchor="center")

        result_text = f"= {self._result}"
        max_result_width = max(0, x1 - pad - 8)
        result = ellipsize(result_text, self._result_font, max_result_width)
        self.create_text(pad, h - 18, text=result, fill=TEXT,
                         font=self._result_font, anchor="sw")
