from __future__ import annotations

import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from axiom_calculator import AxiomCalculator
from axiom_engine import ANGLE_DEGREES, ANGLE_RADIANS


def press(app: AxiomCalculator, keysym: str, char: str = "", state: int = 0):
    return app._on_entry_key(SimpleNamespace(keysym=keysym, state=state, char=char))


def type_text(app: AxiomCalculator, text: str) -> None:
    for character in text:
        press(app, character, character)


class CalculatorAppTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = __import__("tempfile").TemporaryDirectory()
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = AxiomCalculator(self.root, data_dir=self.temp_dir.name)
        self.root.update_idletasks()

    def tearDown(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        self.temp_dir.cleanup()


class AppEntryAndEvaluationTests(CalculatorAppTestCase):
    def test_initial_state(self):
        self.assertEqual(self.app.expr_var.get(), "")
        self.assertEqual(self.app.answer_label.cget("text"), "0")
        self.assertEqual(self.app.state_label.cget("text"), "READY")
        self.assertEqual(self.app.history, [])
        self.assertFalse(self.app.just_evaluated)

    def test_type_and_evaluate(self):
        type_text(self.app, "2+3*4")
        self.assertEqual(self.app.expr_var.get(), "2+3×4")
        self.assertEqual(self.app.state_label.cget("text"), "LIVE PREVIEW")
        self.assertEqual(self.app.answer_label.cget("text"), "= 14")
        press(self.app, "Return", "\r")
        self.assertTrue(self.app.just_evaluated)
        self.assertEqual(self.app.state_label.cget("text"), "ANSWER")
        self.assertEqual(self.app.answer_label.cget("text"), "14")
        self.assertEqual(self.app.last_answer, 14)
        self.assertEqual(len(self.app.history), 1)
        self.assertEqual(self.app.history[0]["expression"], "2+3×4")

    def test_enter_fills_missing_parentheses(self):
        type_text(self.app, "sin(30")
        press(self.app, "Return", "\r")
        self.assertEqual(self.app.expr_var.get(), "sin(30)")
        self.assertEqual(self.app.answer_label.cget("text"), "0.5")

    def test_division_by_zero_is_reported_not_raised(self):
        type_text(self.app, "1/0")
        press(self.app, "Return", "\r")
        self.assertEqual(self.app.state_label.cget("text"), "CHECK INPUT")
        self.assertEqual(self.app.answer_label.cget("text"), "—")
        self.assertIn("Cannot divide by zero", self.app.answer_note.cget("text"))
        self.assertFalse(self.app.just_evaluated)
        self.assertEqual(self.app.history, [])

    def test_live_incomplete_expression_is_quiet(self):
        type_text(self.app, "2+")
        self.assertEqual(self.app.state_label.cget("text"), "IN PROGRESS")
        self.assertEqual(self.app.answer_label.cget("text"), "—")
        self.assertIn("ends before", self.app.answer_note.cget("text"))

    def test_enter_repeat_does_not_recalculate_ans(self):
        type_text(self.app, "Ans+1")
        press(self.app, "Return", "\r")
        self.assertEqual(self.app.last_answer, 1)
        press(self.app, "Return", "\r")
        self.assertEqual(self.app.last_answer, 1)
        self.assertEqual(len(self.app.history), 1)

    def test_operator_after_answer_continues_with_ans(self):
        type_text(self.app, "2+2")
        press(self.app, "Return", "\r")
        press(self.app, "+", "+")
        type_text(self.app, "3")
        self.assertEqual(self.app.expr_var.get(), "Ans+3")
        self.assertEqual(self.app.answer_label.cget("text"), "= 7")

    def test_digit_after_answer_starts_fresh(self):
        type_text(self.app, "2+2")
        press(self.app, "Return", "\r")
        press(self.app, "7", "7")
        self.assertEqual(self.app.expr_var.get(), "7")
        self.assertEqual(self.app.state_label.cget("text"), "LIVE PREVIEW")

    def test_backspace_after_answer_resumes_editing(self):
        type_text(self.app, "12")
        press(self.app, "Return", "\r")
        press(self.app, "BackSpace")
        self.assertEqual(self.app.expr_var.get(), "1")
        self.assertFalse(self.app.just_evaluated)
        self.assertEqual(self.app.state_label.cget("text"), "LIVE PREVIEW")

    def test_escape_clears_but_keeps_answer_for_ans(self):
        type_text(self.app, "6×7")
        press(self.app, "Return", "\r")
        press(self.app, "Escape")
        self.assertEqual(self.app.expr_var.get(), "")
        self.assertEqual(self.app.state_label.cget("text"), "READY")
        self.assertEqual(self.app.last_answer, 42)
        type_text(self.app, "Ans")
        self.assertEqual(self.app.answer_label.cget("text"), "= 42")

    def test_paste_is_single_line_and_evaluates(self):
        self.app.root.clipboard_clear()
        self.app.root.clipboard_append("2+2\n×3")
        press(self.app, "v", "\x16", state=0x4)
        self.assertEqual(self.app.expr_var.get(), "2+2 ×3")
        self.assertEqual(self.app.answer_label.cget("text"), "= 8")

    def test_numpad_decimal_and_operator_mapping(self):
        press(self.app, "KP_1", "1")
        press(self.app, "KP_Decimal", ",")
        press(self.app, "KP_5", "5")
        press(self.app, "KP_Multiply", "")
        press(self.app, "KP_2", "2")
        self.assertEqual(self.app.expr_var.get(), "1.5×2")
        self.assertEqual(self.app.answer_label.cget("text"), "= 3")


class AppScienceAndAngleTests(CalculatorAppTestCase):
    def test_second_toggle_changes_labels_and_functions(self):
        self.assertTrue(self.app.fn_buttons[1][0]._button_text == "sin")
        self.app.toggle_second()
        self.assertEqual(self.app.fn_buttons[1][0]._button_text, "sin⁻¹")
        self.assertEqual(self.app.fn_buttons[3][2]._button_text, "ⁿ√x")
        self.assertEqual(self.app.fn_buttons[1][0]._style_name, "fn")
        self.assertEqual(self.app.second_button._style_name, "second_on")
        type_text(self.app, "0.5")
        self.app._on_function_key(1, 0)
        self.assertEqual(self.app.expr_var.get(), "asin(0.5)")
        press(self.app, "Return", "\r")
        self.assertAlmostEqual(self.app.last_answer, 30)
        self.app.toggle_second()
        self.assertEqual(self.app.fn_buttons[1][0]._button_text, "sin")
        self.assertEqual(self.app.second_button._style_name, "second")

    def test_square_reciprocal_percent_power10(self):
        type_text(self.app, "5")
        self.app._apply_power("2")
        self.assertEqual(self.app.expr_var.get(), "(5)^2")
        self.assertEqual(self.app.answer_label.cget("text"), "= 25")
        self.app.clear()
        type_text(self.app, "5")
        self.app._apply_reciprocal()
        self.assertEqual(self.app.answer_label.cget("text"), "= 0.2")
        self.app.clear()
        type_text(self.app, "50")
        self.app._apply_percent()
        self.assertEqual(self.app.answer_label.cget("text"), "= 0.5")
        self.app.clear()
        type_text(self.app, "3")
        self.app._apply_power10()
        self.assertEqual(self.app.answer_label.cget("text"), "= 1,000")

    def test_root_button_and_factorial(self):
        type_text(self.app, "27")
        self.app.toggle_second()
        self.app._on_function_key(3, 2)
        self.assertEqual(self.app.expr_var.get(), "root(27, ")
        type_text(self.app, "3")
        press(self.app, "Return", "\r")
        self.assertEqual(self.app.answer_label.cget("text"), "3")
        self.app.toggle_second()
        self.app.clear()
        type_text(self.app, "5")
        self.app._on_function_key(3, 1)
        self.assertEqual(self.app.expr_var.get(), "fact(5)")
        self.assertEqual(self.app.answer_label.cget("text"), "= 120")

    def test_selection_is_wrapped(self):
        type_text(self.app, "2+3")
        self.app.entry.selection_range(2, 3)
        self.app._apply_power("2")
        self.assertEqual(self.app.expr_var.get(), "2+(3)^2")
        self.assertEqual(self.app.answer_label.cget("text"), "= 11")

    def test_sign_toggle_round_trip(self):
        type_text(self.app, "5+3")
        self.app._toggle_sign()
        self.assertEqual(self.app.expr_var.get(), "-(5+3)")
        self.assertEqual(self.app.answer_label.cget("text"), "= -8")
        self.app._toggle_sign()
        self.assertEqual(self.app.expr_var.get(), "5+3")
        self.assertEqual(self.app.answer_label.cget("text"), "= 8")

    def test_angle_mode_after_answer_previews_new_value(self):
        type_text(self.app, "sin(30)")
        press(self.app, "Return", "\r")
        self.assertEqual(self.app.answer_label.cget("text"), "0.5")
        self.app.toggle_angle_mode()
        self.assertEqual(self.app.angle_mode, ANGLE_RADIANS)
        self.assertFalse(self.app.just_evaluated)
        self.assertEqual(self.app.state_label.cget("text"), "LIVE PREVIEW")
        self.assertAlmostEqual(float(self.app.answer_label.cget("text")[2:]), -0.988031624093, places=9)
        press(self.app, "Return", "\r")
        self.assertEqual(self.app.history[0]["angle_mode"], ANGLE_RADIANS)

    def test_angle_mode_persists(self):
        self.app.set_angle_mode(ANGLE_RADIANS)
        self.root.destroy()
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = AxiomCalculator(self.root, data_dir=self.temp_dir.name)
        self.assertEqual(self.app.angle_mode, ANGLE_RADIANS)
        self.assertEqual(self.app.mode_switch._value, ANGLE_RADIANS)


class AppSidebarTests(CalculatorAppTestCase):
    def test_memory_actions_and_persistence(self):
        type_text(self.app, "10")
        self.app.memory_add()
        self.assertEqual(self.app.memory, 10)
        self.assertEqual(self.app.memory_state_label.cget("text"), "IN MEMORY")
        self.app.memory_add()
        self.assertEqual(self.app.memory, 20)
        self.app.clear()
        type_text(self.app, "5")
        self.app.memory_subtract()
        self.assertEqual(self.app.memory, 15)
        self.app.memory_clear()
        self.assertEqual(self.app.memory, 0)
        self.app.memory_add()
        self.assertEqual(self.app.memory, 5)
        self.app.clear()
        self.app.memory_recall()
        self.assertEqual(self.app.expr_var.get(), "5")
        self.root.destroy()
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = AxiomCalculator(self.root, data_dir=self.temp_dir.name)
        self.assertEqual(self.app.memory, 5)

    def test_memory_add_invalid_expression_does_not_change_memory(self):
        type_text(self.app, "2+")
        self.app.memory_add()
        self.assertEqual(self.app.memory, 0)
        self.assertTrue(self.app.footer_label.cget("fg") == "#FF8F97")

    def test_negative_memory_recall_is_parenthesized(self):
        type_text(self.app, "5")
        self.app._toggle_sign()
        self.app.memory_add()
        self.app.clear()
        self.app.memory_recall()
        self.assertEqual(self.app.expr_var.get(), "(-5)")
        self.assertEqual(self.app.answer_label.cget("text"), "= -5")

    def test_history_adds_newest_first_and_deduplicates_consecutive(self):
        for expression, expected in (("2+2", "4"), ("3×3", "9")):
            self.app.clear()
            type_text(self.app, expression)
            press(self.app, "Return", "\r")
        self.assertEqual([h["expression"] for h in self.app.history], ["3×3", "2+2"])
        self.app.clear()
        type_text(self.app, "3×3")
        press(self.app, "Return", "\r")
        self.assertEqual(len(self.app.history), 2)

    def test_history_load_and_copy(self):
        type_text(self.app, "2+3")
        press(self.app, "Return", "\r")
        entry = self.app.history[0]
        self.app.clear()
        self.app._load_history_entry(entry)
        self.assertEqual(self.app.expr_var.get(), "2+3")
        self.assertEqual(self.app.answer_label.cget("text"), "= 5")
        self.app._copy_history_result(entry)
        self.assertEqual(self.app.root.clipboard_get(), "5")

    def test_clear_history_asks_and_clears(self):
        type_text(self.app, "2+2")
        press(self.app, "Return", "\r")
        self.assertTrue(self.app.clear_history_link._enabled)
        with patch("axiom_calculator.messagebox.askyesno", return_value=False) as ask:
            self.app.clear_history()
            ask.assert_called_once()
        self.assertEqual(len(self.app.history), 1)
        with patch("axiom_calculator.messagebox.askyesno", return_value=True):
            self.app.clear_history()
        self.assertEqual(self.app.history, [])
        self.assertFalse(self.app.clear_history_link._enabled)
        self.assertEqual(self.app.history_count.cget("text"), "0")

    def test_copy_current_result_strips_grouping(self):
        type_text(self.app, "2^10")
        press(self.app, "Return", "\r")
        self.assertEqual(self.app.answer_label.cget("text"), "1,024")
        self.app.copy_result()
        self.assertEqual(self.app.root.clipboard_get(), "1024")

    def test_history_toggle_and_ctrl_h(self):
        self.assertTrue(self.app.sidebar.grid_info())
        press(self.app, "h", "\x08", state=0x4)
        self.assertFalse(self.app.history_visible)
        self.assertEqual(self.app.sidebar.grid_info(), {})
        press(self.app, "h", "\x08", state=0x4)
        self.assertTrue(self.app.history_visible)
        self.assertTrue(self.app.sidebar.grid_info())

    def test_help_opens_and_closes(self):
        self.app.open_help()
        self.root.update_idletasks()
        self.assertIsNotNone(self.app._help_window)
        self.assertTrue(self.app._help_window.winfo_exists())
        self.app._close_help()
        self.root.update_idletasks()
        self.assertIsNone(self.app._help_window)


class AppLayoutTests(CalculatorAppTestCase):
    def test_minimum_size_keeps_controls_usable(self):
        self.root.deiconify()
        self.root.geometry("1000x660+20+20")
        self.root.update()
        self.assertEqual(self.app.sidebar.winfo_width(), 336)
        for button in (self.app.fn_buttons[4][3], self.app.num_buttons[4][3]):
            self.assertGreaterEqual(button.winfo_width(), 44)
            self.assertGreaterEqual(button.winfo_height(), 44)
        self.assertLessEqual(
            self.app.answer_label.winfo_rooty() + self.app.answer_label.winfo_height(),
            self.app.display_card.winfo_rooty() + self.app.display_card.winfo_height(),
        )
        self.assertLessEqual(
            self.app.answer_note.winfo_rooty() + self.app.answer_note.winfo_height(),
            self.app.display_card.winfo_rooty() + self.app.display_card.winfo_height(),
        )

    def test_default_layout_has_no_clipped_display_text(self):
        self.root.deiconify()
        self.root.geometry("1180x700+20+20")
        self.root.update()
        type_text(self.app, "sin(30)")
        press(self.app, "Return", "\r")
        self.root.update()
        card_bottom = self.app.display_card.winfo_rooty() + self.app.display_card.winfo_height()
        for widget in (self.app.answer_label, self.app.answer_note, self.app.state_label):
            self.assertLessEqual(widget.winfo_rooty() + widget.winfo_height(), card_bottom)
        self.assertGreater(self.app.fn_buttons[0][0].winfo_height(), 40)
        self.assertGreater(self.app.history_canvas.winfo_height(), 180)

    def test_initial_empty_history_state(self):
        empty_texts = []

        def collect(widget):
            try:
                text = widget.cget("text")
            except tk.TclError:
                text = ""
            if text:
                empty_texts.append(text)
            for child in widget.winfo_children():
                collect(child)

        collect(self.app.history_inner)
        self.assertIn("No calculations yet", empty_texts)


if __name__ == "__main__":
    unittest.main()
