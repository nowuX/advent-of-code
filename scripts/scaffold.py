#!/usr/bin/env python3
"""Genera la plantilla Rust y el archivo de ejemplo para un día de Advent of Code."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import NamedTuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from fetch_input import REPO_ROOT, load_default_year, validate_year_day


class ScaffoldResult(NamedTuple):
    source_path: Path
    source_created: bool
    example_path: Path
    example_created: bool


def scaffold_day(
    year: int,
    day: int,
    *,
    force: bool = False,
    repo_root: Path = REPO_ROOT,
) -> ScaffoldResult:
    """Crea `src/bin/y<year>_d<dd>.rs` y `inputs/<year>/day<dd>_example.txt`.

    Si `source_path` ya existe y `force` es False, no lo modifica.
    `example_path` solo se crea si no existe; nunca se sobrescribe (incluso con `force=True`).
    """
    validate_year_day(year, day)

    template_path = repo_root / "templates" / "day.rs.tmpl"
    if not template_path.is_file():
        raise FileNotFoundError(f"No se encontró la plantilla: {template_path}")

    target = repo_root / "src" / "bin" / f"y{year}_d{day:02d}.rs"
    if target.exists() and not force:
        source_created = False
    else:
        rendered = (
            template_path.read_text(encoding="utf-8")
            .replace("{{YEAR}}", str(year))
            .replace("{{DAY}}", str(day))
            .replace("{{DAY_PADDED}}", f"{day:02d}")
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rendered, encoding="utf-8")
        source_created = True

    example = repo_root / "inputs" / str(year) / f"day{day:02d}_example.txt"
    if example.exists():
        example_created = False
    else:
        example.parent.mkdir(parents=True, exist_ok=True)
        example.write_text("", encoding="utf-8")
        example_created = True

    return ScaffoldResult(
        source_path=target,
        source_created=source_created,
        example_path=example,
        example_created=example_created,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Crea el archivo binario Rust y el archivo de ejemplo para un día de Advent of Code."
    )
    parser.add_argument(
        "-d",
        "--day",
        type=int,
        required=True,
        help="Día del puzzle (1-25).",
    )
    parser.add_argument(
        "-y",
        "--year",
        type=int,
        help="Año del evento (por defecto AOC_YEAR o 2026).",
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="Sobrescribe el archivo Rust si ya existe (no toca el archivo de ejemplo).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        year = args.year if args.year is not None else load_default_year()
        result = scaffold_day(year, args.day, force=args.force)
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if result.source_created:
        print(f"Creado: {result.source_path}")
    else:
        print(f"Ya existe: {result.source_path} (usa --force para sobrescribir)")

    if result.example_created:
        print(f"Creado ejemplo vacío: {result.example_path}")
    else:
        print(f"Ejemplo ya existe (preservado): {result.example_path}")

    if result.source_created or result.example_created:
        print(f"Siguiente paso: just run {args.day} {year}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
