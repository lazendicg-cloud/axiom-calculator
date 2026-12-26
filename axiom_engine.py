"""Safe expression engine for the Axiom scientific calculator.

The calculator never calls eval(). Expressions are tokenized, parsed with a
small recursive-descent parser, and evaluated with explicit numeric rules.
Only the Python standard library is required.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Iterable


class CalculationError(Exception):
    """Base class for errors that can be shown directly to the user."""


class EmptyExpressionError(CalculationError):
    """The expression has no tokens."""


class ExpressionSyntaxError(CalculationError):
    """The expression cannot be parsed."""


class MathDomainError(CalculationError):
    """The expression is valid but has no real result."""


ANGLE_DEGREES = "DEG"
ANGLE_RADIANS = "RAD"
ANGLE_MODES = (ANGLE_DEGREES, ANGLE_RADIANS)


_OPERATOR_TRANSLATION = str.maketrans(
    {
        "×": "*",
        "·": "*",
        "∙": "*",
        "÷": "/",
        "−": "-",
        "–": "-",
        "—": "-",
    }
)

_NUMBER_RE = re.compile(r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")

_CONSTANTS = {
    "pi": math.pi,
    "π": math.pi,
    "tau": math.tau,
    "τ": math.tau,
    "e": math.e,
    "phi": (1.0 + math.sqrt(5.0)) / 2.0,
    "φ": (1.0 + math.sqrt(5.0)) / 2.0,
}

_FUNCTION_ARITY = {
    "sin": 1,
    "cos": 1,
    "tan": 1,
    "asin": 1,
    "acos": 1,
    "atan": 1,
    "sinh": 1,
    "cosh": 1,
    "tanh": 1,
    "asinh": 1,
    "acosh": 1,
    "atanh": 1,
    "ln": 1,
    "log": 1,
    "log10": 1,
    "log2": 1,
    "sqrt": 1,
    "cbrt": 1,
    "root": 2,
    "abs": 1,
    "exp": 1,
    "floor": 1,
    "ceil": 1,
    "round": 1,
    "fact": 1,
    "sign": 1,
}

_IDENTIFIER_START = "_"


@dataclass(frozen=True)
class Token:
    kind: str
    value: object
    pos: int


def _is_identifier_start(ch: str) -> bool:
    return ch == "_" or ch.isalpha()


def _is_identifier_part(ch: str) -> bool:
    return ch == "_" or ch.isalnum()


def normalize_expression(expression: str) -> str:
    """Trim the input and fold display-only operators into parser syntax."""
    if expression is None:
        return ""
    return expression.replace("\u00a0", " ").translate(_OPERATOR_TRANSLATION).strip()


def complete_parentheses(expression: str) -> str:
    """Append missing closing parentheses, rejecting a stray closing one."""
    depth = 0
    for ch in expression:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                raise ExpressionSyntaxError("Unmatched closing parenthesis.")
    return expression + ")" * depth


def tokenize(expression: str) -> list[Token]:
    tokens: list[Token] = []
    i = 0
    length = len(expression)

    while i < length:
        ch = expression[i]

        if ch.isspace():
            i += 1
            continue

        number_match = _NUMBER_RE.match(expression, i)
        if number_match and (ch.isdigit() or ch == "."):
            raw = number_match.group(0)
            try:
                value = float(raw)
            except ValueError:
                raise ExpressionSyntaxError(f"Could not read the number “{raw}”.") from None
            if not math.isfinite(value):
                raise ExpressionSyntaxError("That number is too large to calculate.")
            tokens.append(Token("NUMBER", value, i))
            i = number_match.end()
            continue

        if _is_identifier_start(ch):
            start = i
            i += 1
            while i < length and _is_identifier_part(expression[i]):
                i += 1
            raw = expression[start:i]
            tokens.append(Token("IDENT", raw, start))
            continue

        if ch == "(":
            tokens.append(Token("LPAREN", ch, i))
            i += 1
            continue
        if ch == ")":
            tokens.append(Token("RPAREN", ch, i))
            i += 1
            continue
        if ch == ",":
            tokens.append(Token("COMMA", ch, i))
            i += 1
            continue

        if expression.startswith("**", i):
            tokens.append(Token("OP", "^", i))
            i += 2
            continue

        if ch in "+-*/^!%":
            tokens.append(Token("OP", ch, i))
            i += 1
            continue

        raise ExpressionSyntaxError(f"Unexpected character “{ch}”.")

    tokens.append(Token("EOF", None, length))
    return tokens


class _Parser:
    def __init__(self, tokens: Iterable[Token]):
        self.tokens = list(tokens)
        self.index = 0

    @property
    def current(self) -> Token:
        return self.tokens[self.index]

    def peek(self, offset: int = 1) -> Token:
        index = min(self.index + offset, len(self.tokens) - 1)
        return self.tokens[index]

    def advance(self) -> Token:
        token = self.current
        if token.kind != "EOF":
            self.index += 1
        return token

    def match_operator(self, *operators: str) -> Token | None:
        token = self.current
        if token.kind == "OP" and token.value in operators:
            self.index += 1
            return token
        return None

    def parse(self):
        if self.current.kind == "EOF":
            raise EmptyExpressionError("Enter an expression to calculate.")
        node = self.parse_expression()
        if self.current.kind != "EOF":
            token = self.current
            if token.kind == "NUMBER":
                raise ExpressionSyntaxError("Two values need an operator between them.")
            if token.kind == "RPAREN":
                raise ExpressionSyntaxError("Unmatched closing parenthesis.")
            raise ExpressionSyntaxError("Unexpected input after the expression.")
        return node

    def parse_expression(self):
        node = self.parse_term()
        while True:
            operator = self.match_operator("+", "-")
            if operator is None:
                return node
            right = self.parse_term()
            node = ("binary", operator.value, node, right)

    def parse_term(self):
        node = self.parse_unary()
        while True:
            operator = self.match_operator("*", "/")
            if operator is not None:
                right = self.parse_unary()
                node = ("binary", operator.value, node, right)
                continue

            # Implicit multiplication: 2π, 3(4+5), 2sin(30), (1+2)(3+4).
            if self.current.kind in ("IDENT", "LPAREN"):
                node = ("binary", "*", node, self.parse_unary())
                continue
            return node

    def parse_unary(self):
        token = self.match_operator("+", "-")
        if token is not None:
            return ("unary", token.value, self.parse_unary())
        return self.parse_power()

    def parse_power(self):
        base = self.parse_postfix()
        if self.match_operator("^") is not None:
            exponent = self.parse_unary()
            return ("binary", "^", base, exponent)
        return base

    def parse_postfix(self):
        node = self.parse_primary()
        while True:
            token = self.match_operator("!", "%")
            if token is None:
                return node
            node = ("postfix", token.value, node)

    def _parse_call(self, name: str, display_name: str):
        if self.current.kind != "LPAREN":
            raise ExpressionSyntaxError(
                f"Add “(” after {display_name} — for example, {display_name}(30)."
            )
        self.advance()

        arguments = []
        if self.current.kind == "RPAREN":
            self.advance()
        else:
            while True:
                arguments.append(self.parse_expression())
                if self.current.kind == "COMMA":
                    self.advance()
                    if self.current.kind == "RPAREN":
                        raise ExpressionSyntaxError("Expected a value after the comma.")
                    continue
                break
            if self.current.kind != "RPAREN":
                if self.current.kind == "EOF":
                    raise ExpressionSyntaxError("Missing a closing parenthesis.")
                raise ExpressionSyntaxError("Expected “)” or “,” in the function call.")
            self.advance()

        expected = _FUNCTION_ARITY[name]
        if len(arguments) != expected:
            noun = "argument" if expected == 1 else "arguments"
            raise ExpressionSyntaxError(
                f"{display_name}() takes {expected} {noun}, but received {len(arguments)}."
            )
        return ("call", name, arguments)

    def parse_primary(self):
        token = self.current

        if token.kind == "NUMBER":
            self.advance()
            return ("number", token.value)

        if token.kind == "IDENT":
            self.advance()
            raw = str(token.value)
            name = raw.lower()
            if name in _FUNCTION_ARITY:
                return self._parse_call(name, raw)
            if name in _CONSTANTS:
                return ("constant", name)
            if name in ("ans", "answer"):
                return ("ans",)
            raise ExpressionSyntaxError(
                f"Unknown name “{raw}”. Check the spelling or use the keypad."
            )

        if token.kind == "LPAREN":
            self.advance()
            node = self.parse_expression()
            if self.current.kind != "RPAREN":
                if self.current.kind == "EOF":
                    raise ExpressionSyntaxError("Missing a closing parenthesis.")
                raise ExpressionSyntaxError("Expected “)”.")
            self.advance()
            return node

        if token.kind == "EOF":
            raise ExpressionSyntaxError("The expression ends before it is complete.")
        if token.kind == "RPAREN":
            raise ExpressionSyntaxError("Expected a value before “)”.")
        if token.kind == "COMMA":
            raise ExpressionSyntaxError("Unexpected comma. Commas separate root(x, n) arguments.")
        if token.kind == "OP":
            raise ExpressionSyntaxError(f"Operator “{token.value}” needs a value before it.")
        raise ExpressionSyntaxError("Expected a number, constant, or function.")


def _ensure_finite(value: float) -> float:
    if not math.isfinite(value):
        raise MathDomainError("The result is too large to display.")
    return value


def _snap_tiny(value: float) -> float:
    return 0.0 if abs(value) < 1e-14 else value


def _factorial(value: float) -> float:
    if not math.isfinite(value):
        raise MathDomainError("The result is too large to display.")
    if value < 0 or abs(value - round(value)) > 1e-12:
        raise MathDomainError("Factorial needs a whole number from 0 to 170.")
    integer = int(round(value))
    if integer > 170:
        raise MathDomainError("Factorial needs a whole number from 0 to 170.")
    return _ensure_finite(float(math.factorial(integer)))


class _Evaluator:
    def __init__(self, angle_mode: str, answer: float):
        if angle_mode not in ANGLE_MODES:
            raise ValueError(f"Unknown angle mode: {angle_mode!r}")
        self.angle_mode = angle_mode
        self.answer = float(answer)

    def evaluate(self, node) -> float:
        try:
            result = self._visit(node)
            return _ensure_finite(float(result))
        except CalculationError:
            raise
        except ZeroDivisionError:
            raise MathDomainError("Cannot divide by zero.") from None
        except OverflowError:
            raise MathDomainError("The result is too large to display.") from None
        except ValueError:
            raise MathDomainError("The result is not a real number.") from None
        except (TypeError, ArithmeticError):
            raise MathDomainError("That calculation cannot be completed.") from None

    def _visit(self, node) -> float:
        kind = node[0]
        if kind == "number":
            return float(node[1])
        if kind == "constant":
            return float(_CONSTANTS[node[1]])
        if kind == "ans":
            return self.answer
        if kind == "unary":
            value = self._visit(node[2])
            return value if node[1] == "+" else -value
        if kind == "postfix":
            value = self._visit(node[2])
            if node[1] == "!":
                return _factorial(value)
            return value / 100.0
        if kind == "binary":
            left = self._visit(node[2])
            right = self._visit(node[3])
            operator = node[1]
            if operator == "+":
                return left + right
            if operator == "-":
                return left - right
            if operator == "*":
                return left * right
            if operator == "/":
                if right == 0:
                    raise MathDomainError("Cannot divide by zero.")
                return left / right
            return self._power(left, right)
        if kind == "call":
            arguments = [self._visit(argument) for argument in node[2]]
            return self._call(node[1], arguments)
        raise CalculationError("That expression could not be evaluated.")

    @staticmethod
    def _power(base: float, exponent: float) -> float:
        if base == 0 and exponent < 0:
            raise MathDomainError("Zero cannot be raised to a negative power.")
        result = base**exponent
        if isinstance(result, complex):
            raise MathDomainError("That power has no real result.")
        return _ensure_finite(float(result))

    def _to_radians(self, value: float) -> float:
        return math.radians(value) if self.angle_mode == ANGLE_DEGREES else value

    def _from_radians(self, value: float) -> float:
        return math.degrees(value) if self.angle_mode == ANGLE_DEGREES else value

    def _sin(self, value: float) -> float:
        result = math.sin(self._to_radians(value))
        return _snap_tiny(result)

    def _cos(self, value: float) -> float:
        result = math.cos(self._to_radians(value))
        return _snap_tiny(result)

    def _tan(self, value: float) -> float:
        if self.angle_mode == ANGLE_DEGREES:
            reduced = value % 180.0
            if abs(reduced - 90.0) < 1e-10:
                raise MathDomainError("tan is undefined at 90° + 180°k.")
            result = math.tan(math.radians(value))
        else:
            if abs(math.cos(value)) < 1e-12:
                raise MathDomainError("tan is undefined at π/2 + πk.")
            result = math.tan(value)
        return _snap_tiny(result)

    @staticmethod
    def _unit(value: float, name: str) -> float:
        if -1.0 - 1e-12 <= value <= 1.0 + 1e-12:
            return max(-1.0, min(1.0, value))
        raise MathDomainError(f"{name} is only defined for values from -1 to 1.")

    @staticmethod
    def _positive(value: float, name: str) -> float:
        if value <= 0:
            raise MathDomainError(f"{name} is only defined for positive numbers.")
        return value

    def _call(self, name: str, args: list[float]) -> float:
        value = args[0]

        if name == "sin":
            return self._sin(value)
        if name == "cos":
            return self._cos(value)
        if name == "tan":
            return self._tan(value)
        if name == "asin":
            return self._from_radians(math.asin(self._unit(value, "asin")))
        if name == "acos":
            return self._from_radians(math.acos(self._unit(value, "acos")))
        if name == "atan":
            return self._from_radians(math.atan(value))
        if name == "sinh":
            return math.sinh(value)
        if name == "cosh":
            return math.cosh(value)
        if name == "tanh":
            return math.tanh(value)
        if name == "asinh":
            return math.asinh(value)
        if name == "acosh":
            if value < 1:
                raise MathDomainError("acosh is only defined for values from 1 upward.")
            return math.acosh(value)
        if name == "atanh":
            if not (-1 < value < 1):
                raise MathDomainError("atanh is only defined strictly between -1 and 1.")
            return math.atanh(value)
        if name == "ln":
            return math.log(self._positive(value, "ln"))
        if name in ("log", "log10"):
            return math.log10(self._positive(value, "log"))
        if name == "log2":
            return math.log2(self._positive(value, "log2"))
        if name == "sqrt":
            if value < 0:
                raise MathDomainError("√ is only defined for non-negative numbers.")
            return math.sqrt(value)
        if name == "cbrt":
            return math.copysign(abs(value) ** (1.0 / 3.0), value)
        if name == "root":
            return self._root(value, args[1])
        if name == "abs":
            return abs(value)
        if name == "exp":
            return math.exp(value)
        if name == "floor":
            return float(math.floor(value))
        if name == "ceil":
            return float(math.ceil(value))
        if name == "round":
            return float(math.floor(value + 0.5) if value >= 0 else math.ceil(value - 0.5))
        if name == "fact":
            return _factorial(value)
        if name == "sign":
            return float((value > 0) - (value < 0))
        raise ExpressionSyntaxError(f"Unknown function “{name}”.")

    @staticmethod
    def _root(value: float, degree: float) -> float:
        if degree == 0:
            raise MathDomainError("A root needs a non-zero degree.")
        if value == 0:
            return 0.0
        if value < 0:
            integer_degree = round(degree)
            if abs(degree - integer_degree) > 1e-12 or integer_degree % 2 == 0:
                raise MathDomainError(
                    "An even root of a negative number is not real."
                )
            return -((-value) ** (1.0 / degree))
        return value ** (1.0 / degree)


def evaluate(
    expression: str,
    *,
    angle_mode: str = ANGLE_DEGREES,
    answer: float = 0.0,
    auto_close_parentheses: bool = True,
) -> float:
    """Evaluate an expression, raising CalculationError on invalid input.

    ``answer`` supplies the value for Ans. The parser accepts implicit
    multiplication (2π, 2(3+4), 2sin(30)) and missing closing parentheses.
    """

    normalized = normalize_expression(expression)
    if not normalized:
        raise EmptyExpressionError("Enter an expression to calculate.")
    if auto_close_parentheses:
        normalized = complete_parentheses(normalized)
    tokens = tokenize(normalized)
    tree = _Parser(tokens).parse()
    return _Evaluator(angle_mode, answer).evaluate(tree)


def prepare_expression(expression: str) -> str:
    """Return the normalized, parenthesis-completed form used for display."""
    normalized = normalize_expression(expression)
    if not normalized:
        return ""
    return complete_parentheses(normalized)


def format_number(value: float, *, significant: int = 12, grouping: bool = True) -> str:
    """Format a result for the display or for re-use as input."""
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Cannot format a non-finite number.")
    if number == 0:
        return "0"

    exponent = int(math.floor(math.log10(abs(number))))
    if exponent >= significant or exponent <= -10:
        mantissa, exponent_text = f"{number:.{significant - 1}e}".split("e")
        if "." in mantissa:
            mantissa = mantissa.rstrip("0").rstrip(".")
        return f"{mantissa}e{int(exponent_text):+d}"

    decimals = max(0, significant - 1 - exponent)
    text = f"{number:.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("", "-0"):
        return "0"

    if not grouping:
        return text
    sign = ""
    if text.startswith("-"):
        sign, text = "-", text[1:]
    whole, dot, fraction = text.partition(".")
    grouped = f"{int(whole):,}"
    return f"{sign}{grouped}{dot}{fraction}" if dot else f"{sign}{grouped}"


def format_for_input(value: float) -> str:
    """Format a number without grouping so it can be inserted into the field."""
    return format_number(value, grouping=False)


def friendly_error(error: BaseException) -> str:
    """Turn an engine exception into a display-ready sentence."""
    if isinstance(error, CalculationError):
        return str(error)
    return "That calculation could not be completed."
