import json
import tempfile
import unittest
from pathlib import Path

from axiom_state import (
    default_state,
    load_state,
    sanitize_history_entry,
    save_state,
    state_path,
)


class StateTests(unittest.TestCase):
    def test_missing_file_gives_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(load_state(Path(directory)), default_state())

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            state = default_state()
            state["angle_mode"] = "RAD"
            state["memory"] = 42.5
            state["history"] = [
                {
                    "expression": "sin(π/2)",
                    "result": "1",
                    "value": 1.0,
                    "angle_mode": "RAD",
                    "timestamp": "2026-12-26T12:00:00+01:00",
                }
            ]
            self.assertTrue(save_state(data_dir, state))
            self.assertEqual(load_state(data_dir), state)
            saved = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
            self.assertEqual(saved["version"], 1)

    def test_corrupt_file_is_safe(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            state_path(data_dir).write_text("{not json", encoding="utf-8")
            self.assertEqual(load_state(data_dir), default_state())

    def test_bad_values_are_filtered(self):
        raw = {
            "angle_mode": "GRAD",
            "memory": "nope",
            "history": [
                "not a dict",
                {"expression": "2+2", "result": "4", "value": 4, "angle_mode": "DEG"},
                {"expression": "", "result": "4", "value": 4, "angle_mode": "DEG"},
                {
                    "expression": "1/0",
                    "result": "inf",
                    "value": float("inf"),
                    "angle_mode": "DEG",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            state_path(data_dir).write_text(json.dumps(raw), encoding="utf-8")
            state = load_state(data_dir)
            self.assertEqual(state["angle_mode"], "DEG")
            self.assertEqual(state["memory"], 0.0)
            self.assertEqual(len(state["history"]), 1)
            self.assertEqual(state["history"][0]["expression"], "2+2")

    def test_history_cap(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            state = default_state()
            state["history"] = [
                {
                    "expression": f"{i}+1",
                    "result": str(i + 1),
                    "value": i + 1,
                    "angle_mode": "DEG",
                    "timestamp": "2026-12-26T12:00:00+01:00",
                }
                for i in range(80)
            ]
            save_state(data_dir, state)
            self.assertEqual(len(load_state(data_dir)["history"]), 60)

    def test_sanitize_entry(self):
        self.assertIsNone(sanitize_history_entry(None))
        self.assertIsNone(sanitize_history_entry({"expression": "2+2"}))


if __name__ == "__main__":
    unittest.main()
