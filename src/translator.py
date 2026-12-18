"""Перевод учебного языка варианта 13 в значения JSON."""

import json
from pathlib import Path

from lark import Lark, Transformer, UnexpectedInput, v_args
from lark.exceptions import VisitError

GRAMMAR = Path(__file__).with_name("grammar.lark")
PARSER = Lark.open(GRAMMAR, parser="lalr", maybe_placeholders=False)
BINARY_ARITY = 2


class ConfigError(ValueError):
    """Ошибка исходной конфигурации."""


def fail(token, message):
    raise ConfigError(f"Строка {token.line}, столбец {token.column}: {message}")


def apply_operation(stack, token):
    unary = str(token) in {"chr", "chr()"}
    arity = 1 if unary else BINARY_ARITY
    if len(stack) < arity:
        fail(token, f"для {token} нужно значений: {arity}")
    values = stack[-arity:]
    if not all(isinstance(value, int) for value in values):
        fail(token, f"{token} принимает только числа")
    del stack[-arity:]
    if unary:
        try:
            result = chr(values[0])
        except (ValueError, OverflowError):
            fail(token, "код символа вне диапазона Unicode")
    elif token == "+":
        result = values[0] + values[1]
    else:
        result = values[0] - values[1]
    stack.append(result)


@v_args(inline=True)
class Evaluator(Transformer):
    """Обходит дерево слева направо, вычисляя значения по мере обхода."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def number(self, token):
        return int(token)

    def string(self, token):
        return json.loads(token)

    def array(self, *values):
        return list(values)

    def declaration(self, keyword, name, value):
        if name in self.constants:
            fail(name, f"константа {name} уже объявлена")
        self.constants[name] = value

    def reference(self, name):
        if name in self.constants:
            return self.constants[name]
        if name == "chr":
            return name
        fail(name, f"неизвестная константа {name}")

    def operation(self, token):
        return token

    def expression(self, *items):
        from lark import Token

        stack = []
        for item in items:
            if isinstance(item, Token):
                apply_operation(stack, item)
            else:
                stack.append(item)
        if len(stack) != 1:
            raise ConfigError("В выражении должно остаться одно значение")
        return stack[0]

    def start(self, *items):
        return items[-1]


def translate(source):
    """Возвращает значение документа или сообщает об ошибке языка."""
    try:
        tree = PARSER.parse(source)
        return Evaluator().transform(tree)
    except UnexpectedInput as error:
        raise ConfigError(
            f"Строка {error.line}, столбец {error.column}: ошибка синтаксиса"
        ) from error
    except VisitError as error:
        if isinstance(error.orig_exc, ValueError):
            raise ConfigError(str(error.orig_exc)) from error
        raise
