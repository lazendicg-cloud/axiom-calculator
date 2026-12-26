# Axiom — Scientific Calculator

![Axiom running on Windows](screenshots/axiom-main.png)

A polished, fully offline scientific calculator for Windows, written in Python with Tkinter.
It is a native desktop app with a dark precision-instrument interface, live evaluation, persistent
history and memory, a full scientific keypad, and complete keyboard support. The runtime uses
only the Python standard library.

## Run it

| Option | How |
| --- | --- |
| **Portable app (recommended)** | Double-click **`dist\AxiomCalculator\AxiomCalculator.exe`** — no installer and no Python required. |
| **ZIP for sharing** | `dist\AxiomCalculator-1.0.0-windows-x64.zip` contains the same portable folder. Unzip it, then run the exe inside. |
| **From source** | Double-click **`run_calculator.bat`**, or run `python axiom_calculator.py` from this folder. |
| **Custom data folder** | `python axiom_calculator.py --data-dir D:\some\folder` (also works with the exe). |

Source runs need Python 3.10 or newer with Tk 8.6 (included with the normal Windows Python installer).
Keep the `_internal` folder beside the portable executable; it contains the bundled Python runtime.

> **Fresh clone?** The generated `build\` and `dist\` folders are intentionally excluded from Git.
> Rebuild the portable app with `powershell -ExecutionPolicy Bypass -File .\build_exe.ps1`
> (install `requirements-build.txt` first), or run the app directly from source with
> `python axiom_calculator.py` / `run_calculator.bat`. Attach the resulting ZIP to a release
> when sharing it.

## Features

- **Expression calculator, not a chain calculator** — standard operator precedence, parentheses,
  unary signs, right-associative powers, postfix factorial/percent, and scientific notation.
- **Scientific functions** — sin, cos, tan, their inverses, hyperbolic and inverse-hyperbolic
  functions, natural/base-10/base-2 logarithms, square/cube roots, nth roots, `abs`, `exp`,
  rounding, factorial, and sign.
- **Constants and references** — `π`/`pi`, `e`, `τ`/`tau`, `φ`/`phi`, and `Ans`.
- **DEG / RAD modes** — set from the header, with `F2`. Angles affect trig input and inverse-trig output.
- **2nd layer** — exposes inverse trig, hyperbolics, `log₂`, nth root, cube, and rounding functions.
- **Live preview** — the answer updates as you type, with clear, calm messages for incomplete or invalid input.
- **History** — newest first, click to load, copy raw result, clear, and automatic disk persistence.
- **Memory** — MC, MR, M+, M−; persists between sessions along with the angle mode and history.
- **Keyboard-first** — type naturally, use the numpad, and navigate controls with Tab, Space, and Enter.
- **Local by design** — no network requests, accounts, telemetry, or third-party runtime packages.

## Keyboard shortcuts

| Keys | Action |
| --- | --- |
| `Enter`, numpad Enter, or `=` | Calculate the expression |
| `Esc` | Clear the expression (keeps `Ans` and memory) |
| `Backspace` / `Delete` | Delete before / after the caret |
| `F2` | Toggle DEG / RAD |
| `Ctrl+H` | Show or hide the history sidebar |
| `Ctrl+Shift+C` | Copy the current raw result |
| `F1` | Open the quick reference |
| `Ctrl+A`, `Ctrl+C`, `Ctrl+X`, `Ctrl+V` | Standard entry editing |

Tab moves the focus ring through controls. Focused keypad buttons can be pressed with
`Space` or `Enter`. The header help button and the COPY links are also focusable.

![Axiom Quick Reference window](screenshots/axiom-quick-reference.png)

## Typing expressions

You can type formulas directly into the expression field, use the keypad, or mix both.

```text
2 + 3 × 4                  → 14
2^3^2                      → 512
sin(30)                    → 0.5      (DEG)
sin(π/2)                   → 1        (RAD)
ln(e^3)                    → 3
log(1000)                  → 3        (base 10)
log2(8)                    → 3
sqrt(81)                   → 9
root(27, 3)                → 3
5!                         → 120
50%                        → 0.5
200 × 10%                  → 20
2π                         → 6.28318530718
3(4 + 5)                   → 27
2sin(30)                   → 1        (DEG)
Ans + 1                    → uses the most recent answer
```

Notes:

- **Implicit multiplication** is supported: `2π`, `3(4+5)`, `(1+2)(3+4)`, `2sin(30)`.
- **Missing closing parentheses** are completed when you press Enter, so `sin(30` works.
- `log(x)` and `log10(x)` are base 10; `ln(x)` is natural log; `log2(x)` is base 2.
- `root(x, n)` is the nth root of x. The `ⁿ√x` key builds that call for you.
- `%` is postfix division by 100. `50%` is 0.5 and `200 × 10%` is 20.
- `fact(x)` and postfix `x!` accept whole numbers from 0 to 170.
- Results are shown to 12 significant figures with locale-style thousands grouping; COPY copies a
  clean, parseable number such as `1024`.
- Higher precision inputs remain available through `Ans`; this is a double-precision calculator, not
  an arbitrary-precision math package.

## Using the sidebar

- **Memory**: `M+` and `M−` use the current valid expression (or the displayed answer). `MR` inserts
  the stored value at the caret; negative values are inserted in parentheses. `MC` clears memory.
- **History**: click a card (or tab to it and press Enter) to load its expression and angle mode.
  Click `COPY` (or focus the card and press `Ctrl+C`) to copy the raw result.
  `CLEAR` asks for confirmation before removing saved calculations. Up to 60 entries are kept.
- History shows the latest calculation first. Repeating Enter on an unchanged answer does not
  duplicate or re-evaluate an `Ans`-dependent expression.

## Where data lives

History, memory, and angle mode are stored in a small JSON file:

```text
%APPDATA%\AxiomCalculator\state.json
```

Pass `--data-dir` or set `AXIOM_CALC_DATA_DIR` to use a different folder. A missing/corrupt state
file starts a fresh session safely; the calculator remains usable even if the folder is read-only.
No calculation leaves your computer.

If the standard per-user folder is blocked (for example by a restricted or low-integrity folder),
Axiom automatically falls back to a `data\state.json` folder beside the executable and mentions
portable mode in the footer on launch. This keeps the portable folder self-contained. An explicit
`--data-dir` or `AXIOM_CALC_DATA_DIR` is never redirected; you will see a save warning if that
location is not writable.

## Tests and project layout

```powershell
python -m unittest discover -s tests -v
```

The suite covers the expression parser/evaluator, domain and syntax errors, formatting, state
persistence, button and keyboard workflows, memory, history, angle switching, help, and layout
clipping at the minimum window size.

```text
axiom_calculator.py    Tkinter app, keypad, sidebar, shortcuts, persistence wiring
axiom_engine.py        safe tokenizer + recursive-descent parser + evaluator + formatting
axiom_state.py         defensive atomic state persistence and history validation
axiom_widgets.py       rounded cards, custom buttons, mode switch, scrollbar, history cards
tests\                 unittest suites
assets\                app icon (ICO/PNG)
screenshots\           verified captures of the running app and Quick Reference
tools\make_icon.py     optional Pillow-based icon generator
packaging\             Windows version metadata
run_calculator.bat     source launcher
build_exe.ps1          one-command PyInstaller build
dist\                  portable AxiomCalculator\ folder + ZIP archive
```

The expression engine never calls `eval`: it tokenizes, parses into an explicit syntax tree, and
evaluates with domain checks. Errors such as division by zero, invalid roots/logs, and factorial
limits are shown in plain language.

## Rebuilding the executable

```powershell
python -m pip install -r requirements-build.txt
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```

The script runs the tests first, then builds a windowed application folder at
`dist\AxiomCalculator\AxiomCalculator.exe` using PyInstaller, copies this README into that
folder, and creates the shareable ZIP. Use `-SkipTests` only when iterating on packaging.
To regenerate the icon, run `python tools\make_icon.py` (requires Pillow).

## Design notes

- **Palette** — graphite-blue surfaces with warm amber for primary actions and operations, cyan for
  the 2nd layer and local indicator. Text pairs were checked for WCAG contrast; supporting text
  stays at least 5.2:1 on its surface, and most labels exceed 6.6:1.
- **Typography** — Bahnschrift for display numerals and the expression/result field, Segoe UI for
  controls and body copy, Cascadia Mono for typed history expressions.
- **Interaction** — pressed, hover, and focus states are distinct; focus rings are visible on every
  focusable control; number keys are large and readable. No emoji or icon fonts are used as
  structural icons.
- **Scope** — Windows-first packaging; the source uses portable Tk and should also run on macOS/Linux
  where Tk 8.6 and the listed Windows-font fallbacks are available.

Axiom 1.0.0 · local · offline · Python standard library at runtime
