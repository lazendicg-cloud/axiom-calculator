"""Small, defensive persistence layer for Axiom's session state."""

from __future__ import annotations

from datetime import datetime
import json
import math
import os
from pathlib import Path
import sys
import time
from typing import Any

from axiom_engine import ANGLE_DEGREES, ANGLE_MODES


STATE_VERSION = 1
MAX_HISTORY_ITEMS = 60


def resolve_data_dir(explicit: str | os.PathLike[str] | None = None) -> Path:
    """Pick where state lives, allowing tests and demos to isolate it."""
    if explicit is not None:
        return Path(explicit).expanduser().resolve()
    override = os.environ.get("AXIOM_CALC_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "AxiomCalculator"
    return Path.home() / ".axiom_calculator"


def portable_data_dir() -> Path:
    """Writable fallback beside the app, used only when the default is blocked."""
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent
    return base / "data"


def is_directory_writable(directory: Path) -> bool:
    """Probe the folder rather than trusting a permissions check on Windows."""
    probe = None
    try:
        directory.mkdir(parents=True, exist_ok=True)
        probe = directory / f".axiom-write-test-{os.getpid()}-{time.time_ns()}.tmp"
        with probe.open("w", encoding="utf-8") as handle:
            handle.write("ok")
        return True
    except OSError:
        return False
    finally:
        if probe is not None:
            try:
                probe.unlink(missing_ok=True)
            except OSError:
                pass


def default_state() -> dict[str, Any]:
    return {
        "version": STATE_VERSION,
        "angle_mode": ANGLE_DEGREES,
        "memory": 0.0,
        "history": [],
    }


def _finite_float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def sanitize_history_entry(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    expression = raw.get("expression")
    result = raw.get("result")
    value = _finite_float(raw.get("value"))
    angle_mode = raw.get("angle_mode")
    timestamp = raw.get("timestamp")
    if not isinstance(expression, str) or not expression.strip():
        return None
    if not isinstance(result, str) or not result.strip():
        return None
    if value is None or angle_mode not in ANGLE_MODES:
        return None
    if not isinstance(timestamp, str):
        timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    return {
        "expression": expression[:2000],
        "result": result[:200],
        "value": value,
        "angle_mode": angle_mode,
        "timestamp": timestamp[:64],
    }


def sanitize_state(raw: Any) -> dict[str, Any]:
    state = default_state()
    if not isinstance(raw, dict):
        return state

    angle_mode = raw.get("angle_mode")
    if angle_mode in ANGLE_MODES:
        state["angle_mode"] = angle_mode

    memory = _finite_float(raw.get("memory", 0.0))
    if memory is not None:
        state["memory"] = memory

    history = raw.get("history")
    if isinstance(history, list):
        clean = [entry for item in history if (entry := sanitize_history_entry(item))]
        state["history"] = clean[:MAX_HISTORY_ITEMS]
    return state


def state_path(data_dir: Path) -> Path:
    return data_dir / "state.json"


def load_state(data_dir: Path) -> dict[str, Any]:
    """Read state; a missing, corrupt, or unreadable file is simply a fresh start."""
    try:
        with state_path(data_dir).open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, ValueError, TypeError):
        return default_state()
    return sanitize_state(raw)


def save_state(data_dir: Path, state: dict[str, Any]) -> bool:
    """Atomically write state. Returns False instead of interrupting the UI."""
    clean = sanitize_state(
        {
            "angle_mode": state.get("angle_mode"),
            "memory": state.get("memory"),
            "history": state.get("history"),
        }
    )
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        target = state_path(data_dir)
        temporary = target.with_suffix(".json.tmp")
        with temporary.open("w", encoding="utf-8", newline="\n") as handle:
            json.dump(clean, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temporary, target)
        return True
    except OSError:
        return False


def history_now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")
