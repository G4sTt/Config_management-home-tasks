"""Точка входа переводчика."""

import argparse
import json
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from translator import translate


def save_json(path, value):
    """Заменяет выходной файл после успешной записи временной копии."""
    data = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    temporary = None
    try:
        with NamedTemporaryFile(
            dir=path.parent, delete=False, mode="wb"
        ) as stream:
            temporary = Path(stream.name)
            stream.write(data.encode("utf-8", errors="backslashreplace"))
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Перевод конфигурации в JSON")
    parser.add_argument("-o", "--output", required=True, type=Path,
                        help="путь к выходному файлу JSON")
    args = parser.parse_args()
    try:
        source = sys.stdin.buffer.read().decode("utf-8-sig")
        save_json(args.output, translate(source))
    except (ValueError, OSError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
