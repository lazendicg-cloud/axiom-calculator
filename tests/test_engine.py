import math
import unittest

from axiom_engine import (
    ANGLE_DEGREES,
    ANGLE_RADIANS,
    CalculationError,
    EmptyExpressionError,
    ExpressionSyntaxError,
    MathDomainError,
    evaluate,
    format_for_input,
    format_number,
    prepare_expression,
)


class ArithmeticTests(unittest.TestCase):
    def assertCalc(self, expression, expected, **kwargs):
        self.assertAlmostEqual(evaluate(expression, **kwargs), expected, places=10)

    def test_precedence_and_parentheses(self):
        self.assertCalc("2 + 3 × 4", 14)
        self.assertCalc("(2 + 3) × 4", 20)
        self.assertCalc("10 − 3 − 2", 5)
        self.assertCalc("12 ÷ 3 ÷ 2", 2)

    def test_powers_are_right_associative(self):
        self.assertCalc("2^3^2", 512)
        self.assertCalc("-2^2", -4)
        self.assertCalc("(-2)^2", 4)
        self.assertCalc("2^-3", 0.125)
        self.assertCalc("2**5", 32)

    def test_implicit_multiplication(self):
        self.assertCalc("2π", 2 * math.pi)
        self.assertCalc("2(3 + 4)", 14)
        self.assertCalc("(2)(3)", 6)
        self.assertCalc("2sin(30)", 1)
        self.assertCalc("2e", 2 * math.e)

    def test_postfix_operators(self):
        self.assertCalc("5!", 120)
        self.assertCalc("0!", 1)
        self.assertCalc("3!!", 720)
        self.assertCalc("50%", 0.5)
        self.assertCalc("200 × 10%", 20)
        self.assertCalc("2^3!", 64)
        self.assertCalc("3!^2", 36)

    def test_scientific_notation(self):
        self.assertCalc("1e3", 1000)
        self.assertCalc("2.5E-2", 0.025)
        self.assertCalc("2e+3", 2000)


class TrigonometryTests(unittest.TestCase):
    def assertCalc(self, expression, expected, **kwargs):
        self.assertAlmostEqual(evaluate(expression, **kwargs), expected, places=10)

    def test_degree_mode(self):
        self.assertCalc("sin(30)", 0.5)
        self.assertCalc("cos(60)", 0.5)
        self.assertCalc("tan(45)", 1)
        self.assertCalc("sin(180)", 0)
        self.assertCalc("cos(90)", 0)
        self.assertCalc("asin(0.5)", 30)
        self.assertCalc("acos(0)", 90)
        self.assertCalc("atan(1)", 45)

    def test_radian_mode(self):
        self.assertCalc("sin(π/2)", 1, angle_mode=ANGLE_RADIANS)
        self.assertCalc("cos(π)", -1, angle_mode=ANGLE_RADIANS)
        self.assertCalc("asin(1)", math.pi / 2, angle_mode=ANGLE_RADIANS)

    def test_tan_singularities(self):
        with self.assertRaises(MathDomainError):
            evaluate("tan(90)")
        with self.assertRaises(MathDomainError):
            evaluate("tan(270)")
        with self.assertRaises(MathDomainError):
            evaluate("tan(π/2)", angle_mode=ANGLE_RADIANS)

    def test_hyperbolic_functions(self):
        self.assertCalc("sinh(1)", math.sinh(1))
        self.assertCalc("cosh(1)", math.cosh(1))
        self.assertCalc("tanh(1)", math.tanh(1))
        self.assertCalc("asinh(1)", math.asinh(1))
        self.assertCalc("acosh(2)", math.acosh(2))
        self.assertCalc("atanh(0.5)", math.atanh(0.5))


class FunctionTests(unittest.TestCase):
    def assertCalc(self, expression, expected, **kwargs):
        self.assertAlmostEqual(evaluate(expression, **kwargs), expected, places=10)

    def test_logarithms_and_roots(self):
        self.assertCalc("ln(e)", 1)
        self.assertCalc("log(1000)", 3)
        self.assertCalc("log10(100)", 2)
        self.assertCalc("log2(8)", 3)
        self.assertCalc("sqrt(81)", 9)
        self.assertCalc("cbrt(-27)", -3)
        self.assertCalc("cbrt(8)", 2)
        self.assertCalc("root(27, 3)", 3)
        self.assertCalc("root(-32, 5)", -2)

    def test_miscellaneous_functions(self):
        self.assertCalc("abs(-5)", 5)
        self.assertCalc("exp(1)", math.e)
        self.assertCalc("floor(2.9)", 2)
        self.assertCalc("ceil(2.1)", 3)
        self.assertCalc("round(2.5)", 3)
        self.assertCalc("round(-2.5)", -3)
        self.assertCalc("fact(6)", 720)
        self.assertCalc("sign(-3)", -1)
        self.assertCalc("sign(0)", 0)
        self.assertCalc("sign(3)", 1)

    def test_constants_and_answer(self):
        self.assertCalc("tau", math.tau)
        self.assertCalc("phi", (1 + math.sqrt(5)) / 2)
        self.assertCalc("Ans + 2", 12, answer=10)
        self.assertCalc("answer × 2", 20, answer=10)

    def test_parenthesis_completion(self):
        self.assertCalc("sin(30", 0.5)
        self.assertCalc("(2 + 3", 5)
        self.assertCalc("root(27, 3", 3)
        self.assertEqual(prepare_expression("sin(30"), "sin(30)")


class ErrorTests(unittest.TestCase):
    def test_empty_expression(self):
        with self.assertRaises(EmptyExpressionError):
            evaluate("   ")

    def test_syntax_errors(self):
        cases = [
            "2 +",
            "* 3",
            "2 3",
            "1.2.3",
            "foo(1)",
            "sin 30",
            "sin()",
            "root(27)",
            "root(27, 3, 2)",
            "2)",
            ")(",
            "2 $ 3",
        ]
        for expression in cases:
            with self.subTest(expression=expression):
                with self.assertRaises(ExpressionSyntaxError):
                    evaluate(expression)

    def test_domain_errors(self):
        cases = [
            "1 / 0",
            "sqrt(-1)",
            "ln(0)",
            "log(-10)",
            "log2(0)",
            "asin(2)",
            "acos(-2)",
            "acosh(0)",
            "atanh(1)",
            "(-1)!",
            "1.5!",
            "171!",
            "0^-1",
            "(-8)^(1/3)",
            "root(-8, 2)",
            "root(8, 0)",
            "exp(1000)",
        ]
        for expression in cases:
            with self.subTest(expression=expression):
                with self.assertRaises(MathDomainError):
                    evaluate(expression)

    def test_no_code_execution(self):
        cases = [
            "__import__('os').system('echo nope')",
            "().__class__",
            "open('secret')",
            "power(2,3)",
        ]
        for expression in cases:
            with self.subTest(expression=expression):
                with self.assertRaises(CalculationError):
                    evaluate(expression)

    def test_unknown_angle_mode(self):
        with self.assertRaises(ValueError):
            evaluate("sin(1)", angle_mode="GRAD")


class FormattingTests(unittest.TestCase):
    def test_rounding_cleans_float_noise(self):
        self.assertEqual(format_number(0.1 + 0.2), "0.3")
        self.assertEqual(format_number(1 / 3), "0.333333333333")
        self.assertEqual(format_number(-0.0), "0")

    def test_grouping(self):
        self.assertEqual(format_number(1234567.89), "1,234,567.89")
        self.assertEqual(format_number(-9876543.21), "-9,876,543.21")
        self.assertEqual(format_for_input(1234567.89), "1234567.89")

    def test_scientific_formatting(self):
        self.assertEqual(format_number(1.2345678912e15), "1.2345678912e+15")
        self.assertEqual(format_number(1e-10), "1e-10")
        self.assertEqual(format_number(1e12), "1e+12")
        self.assertEqual(format_number(0.00000123456789123), "0.00000123456789123")

    def test_non_finite_format_raises(self):
        for value in (math.inf, -math.inf, math.nan):
            with self.assertRaises(ValueError):
                format_number(value)


if __name__ == "__main__":
    unittest.main()
