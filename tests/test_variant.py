import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from translator import ConfigError, translate


class LanguageTests(unittest.TestCase):
    def test_literals(self):
        for source, value in [('009', 9), ('"Привет"', 'Привет'),
                              ('""', ''), (r'"a\nb"', 'a\nb')]:
            with self.subTest(source=source):
                self.assertEqual(translate(source), value)

    def test_nested_arrays(self):
        self.assertEqual(translate('<<<<>>, <<1, "x">>>>'), [[], [1, "x"]])

    def test_constant_types(self):
        source = '(def a 2)(def b "Z")(def c <<${a}, ${b}>>) ${c}'
        self.assertEqual(translate(source), [2, "Z"])

    def test_nested_expressions(self):
        source = '(def x ${6 9 -}) <<${10 ${x 1 +} -}, ${4 4 + 3 -}>>'
        self.assertEqual(translate(source), [12, 5])

    def test_character(self):
        self.assertEqual(translate('${1000 40 + chr()}'), 'А')
        self.assertEqual(translate('${128512 chr}'), '😀')

    def test_arrays_in_expressions(self):
        self.assertEqual(translate('${<<${1 2 +}, <<>>>>}'), [3, []])

    def test_invalid_syntax(self):
        for source in ['', '1 2', '-1', '1.5', '"abc', '<<1 2>>', '<<1,>>',
                       '<<1', '(def A 1) 0', '(def a 2', '${}', '${2 *}']:
            with self.subTest(source=source), self.assertRaises(ConfigError):
                translate(source)

    def test_invalid_expressions(self):
        for source in ['${x}', '(def a 1)(def a 2) 0', '${+}', '${2 -}',
                       '${1 2}', '${"x" 2 +}', '${<<>> chr()}',
                       '${1114112 chr()}', '${0 1 - chr()}']:
            with self.subTest(source=source), self.assertRaises(ConfigError):
                translate(source)


class CommandTests(unittest.TestCase):
    def run_cli(self, source, output):
        return subprocess.run(
            [sys.executable, str(ROOT / "src/main.py"), "-o", str(output)],
            input=source, capture_output=True, check=False,
        )

    def test_both_examples(self):
        cases = {
            'greenhouse': ['Теплица', ['день', 24], ['ночь', 18]],
            'music': ['Ноты', ['A', 4], ['C', 4]],
        }
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'result.json'
            for name, expected in cases.items():
                with self.subTest(name=name):
                    source = (ROOT / 'examples' / f'{name}.cfg').read_bytes()
                    run = self.run_cli(source, output)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertEqual(run.stdout, b'')
                    data = output.read_text(encoding='utf-8')
                    self.assertEqual(json.loads(data), expected)

    def test_invalid_input_preserves_file(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'result.json'
            output.write_bytes(b'42')
            run = self.run_cli(b'<<1,,2>>', output)
            self.assertNotEqual(run.returncode, 0)
            self.assertTrue(run.stderr)
            self.assertEqual(output.read_bytes(), b'42')
