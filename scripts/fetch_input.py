#!/usr/bin/env python3
"""Descarga y guarda localmente los inputs personales de Advent of Code."""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_YEAR = 2026
DEFAULT_USER_AGENT = "aoc-rust-bootstrap (personal puzzle downloader)"
PLACEHOLDER_SESSIONS = {"", "your_session_cookie_here", "changeme", "change_me"}


def parse_dotenv(path: Path) -> dict[str, str]:
    """Lee pares KEY=VALUE desde un archivo .env sin dependencias externas."""
    if not path.is_file():
        return {}

    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export ") or line.startswith("export\t"):
            line = line[6:].lstrip()
        if "=" not in line:
            continue

        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
            val = val[1:-1]
        values[key] = val

    return values


def _strip_matching_quotes(val: str) -> str:
    while len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        val = val[1:-1].strip()
    return val


def normalize_session(raw: str) -> str:
    """Normaliza una cookie de sesión y descarta valores vacíos o de ejemplo."""
    val = _strip_matching_quotes(raw.strip())
    if val.lower().startswith("session="):
        val = _strip_matching_quotes(val[len("session=") :].strip())
    if val.lower() in PLACEHOLDER_SESSIONS:
        return ""
    return val


def load_session(cli_session: str | None, repo_root: Path = REPO_ROOT) -> str:
    """Obtiene la session key en orden: CLI > env > .env > .aoc_session."""
    candidates: list[str | None] = [
        cli_session,
        os.environ.get("AOC_SESSION"),
        parse_dotenv(repo_root / ".env").get("AOC_SESSION"),
    ]

    session_file = repo_root / ".aoc_session"
    if session_file.is_file():
        candidates.append(session_file.read_text(encoding="utf-8"))

    for candidate in candidates:
        if candidate is None:
            continue
        normalized = normalize_session(candidate)
        if normalized:
            return normalized

    raise ValueError(
        "No se encontró una cookie de sesión válida de Advent of Code.\n"
        "Configúrala con uno de estos métodos:\n"
        "  1. Copia `.env.example` a `.env` y asigna AOC_SESSION=<tu_cookie>\n"
        "  2. Exporta la variable de entorno AOC_SESSION=<tu_cookie>\n"
        "  3. Guarda tu cookie en el archivo `.aoc_session` (ignorado por Git)\n"
        "  4. Pasa `--session <tu_cookie>` por línea de comandos"
    )


def load_user_agent(cli_ua: str | None, repo_root: Path = REPO_ROOT) -> str:
    """Obtiene el User-Agent en orden: CLI > env > .env > valor por defecto."""
    candidates: list[str | None] = [
        cli_ua,
        os.environ.get("AOC_USER_AGENT"),
        parse_dotenv(repo_root / ".env").get("AOC_USER_AGENT"),
    ]
    for candidate in candidates:
        if candidate is not None and candidate.strip():
            return candidate.strip()
    return DEFAULT_USER_AGENT


def load_default_year(repo_root: Path = REPO_ROOT) -> int:
    """Lee AOC_YEAR desde entorno o .env; por defecto devuelve DEFAULT_YEAR."""
    raw = os.environ.get("AOC_YEAR") or parse_dotenv(repo_root / ".env").get("AOC_YEAR")
    if not raw or not raw.strip():
        return DEFAULT_YEAR
    try:
        return int(raw.strip())
    except ValueError as exc:
        raise ValueError(f"AOC_YEAR inválido: '{raw.strip()}'") from exc


def validate_year_day(year: int, day: int) -> None:
    """Valida que año y día pertenezcan al rango válido de Advent of Code."""
    if year < 2015:
        raise ValueError(f"Año inválido ({year}): Advent of Code comenzó en 2015.")
    if not 1 <= day <= 25:
        raise ValueError(f"Día inválido ({day}): debe estar entre 1 y 25.")


def default_aoc_day(now_utc: datetime | None = None) -> int | None:
    """Devuelve el día actual (1..25) en hora EST (UTC-5) si es diciembre."""
    current = now_utc or datetime.now(timezone.utc)
    est = current.astimezone(timezone(timedelta(hours=-5)))
    if est.month == 12 and 1 <= est.day <= 25:
        return est.day
    return None


def download_input(
    year: int,
    day: int,
    session: str,
    user_agent: str,
    timeout: int = 15,
    opener=urllib.request.urlopen,
) -> bytes:
    """Descarga los bytes exactos del input personal desde adventofcode.com."""
    url = f"https://adventofcode.com/{year}/day/{day}/input"
    req = urllib.request.Request(
        url,
        headers={
            "Cookie": f"session={session}",
            "User-Agent": user_agent,
        },
    )

    try:
        with opener(req, timeout=timeout) as response:
            data: bytes = response.read()
    except urllib.error.HTTPError as exc:
        code = exc.code
        reason = exc.reason
        exc.close()
        if code in (400, 500):
            raise RuntimeError(
                f"Error HTTP {code}: tu cookie de sesión es inválida o expiró. "
                "Actualiza AOC_SESSION."
            ) from exc
        if code == 404:
            raise RuntimeError(
                f"Error HTTP 404: el puzzle {year} día {day} no está disponible "
                "o aún no se desbloquea (00:00 EST / UTC-5)."
            ) from exc
        if code == 429:
            raise RuntimeError(
                "Error HTTP 429: demasiadas peticiones. Espera un momento antes de reintentar."
            ) from exc
        raise RuntimeError(
            f"Error HTTP {code} al descargar {url}: {reason}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Error de red al conectar con adventofcode.com: {exc.reason}"
        ) from exc

    if not data:
        raise RuntimeError("El servidor devolvió un input vacío.")
    if b"Puzzle inputs differ by user" in data:
        raise RuntimeError(
            "La cookie de sesión (AOC_SESSION) es inválida o ha expirado."
        )

    return data


def write_atomic(dest: Path, data: bytes) -> None:
    """Escribe bytes de forma atómica creando el directorio destino si no existe."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=dest.parent,
            prefix=f".{dest.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
            handle.write(data)
            handle.flush()
        os.replace(tmp_path, dest)
    except BaseException:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def fetch_and_save(
    year: int,
    day: int,
    out_path: Path | None = None,
    *,
    session: str | None = None,
    user_agent: str | None = None,
    force: bool = False,
    repo_root: Path = REPO_ROOT,
    opener=urllib.request.urlopen,
) -> tuple[Path, bool]:
    """Obtiene el input desde caché local o descargándolo desde adventofcode.com.

    Devuelve `(ruta_destino, fue_descargado)`.
    """
    validate_year_day(year, day)
    dest = (
        out_path
        if out_path is not None
        else repo_root / "inputs" / str(year) / f"day{day:02d}.txt"
    )

    if dest.exists() and dest.stat().st_size > 0 and not force:
        return dest, False

    resolved_session = load_session(session, repo_root=repo_root)
    resolved_ua = load_user_agent(user_agent, repo_root=repo_root)
    data = download_input(
        year,
        day,
        resolved_session,
        resolved_ua,
        opener=opener,
    )
    write_atomic(dest, data)
    return dest, True


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Descarga tu input personal de Advent of Code usando tu session cookie."
    )
    parser.add_argument(
        "-d",
        "--day",
        type=int,
        help="Día del puzzle (1-25). En diciembre (UTC-5) usa el día actual si se omite.",
    )
    parser.add_argument(
        "-y",
        "--year",
        type=int,
        help="Año del evento (por defecto AOC_YEAR o 2026).",
    )
    parser.add_argument(
        "-o",
        "--out",
        type=Path,
        help="Ruta personalizada de salida (por defecto inputs/<year>/day<dd>.txt).",
    )
    parser.add_argument(
        "-s",
        "--session",
        help="Cookie `session` de adventofcode.com (anula AOC_SESSION).",
    )
    parser.add_argument(
        "--user-agent",
        help="Header User-Agent personalizado (anula AOC_USER_AGENT).",
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="Sobrescribe el archivo aunque ya exista en caché local.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        year = args.year if args.year is not None else load_default_year()
        day = args.day if args.day is not None else default_aoc_day()
        if day is None:
            raise ValueError("Debes indicar --day <1-25>.")

        dest, downloaded = fetch_and_save(
            year,
            day,
            args.out,
            session=args.session,
            user_agent=args.user_agent,
            force=args.force,
        )
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if downloaded:
        print(f"Input guardado en: {dest}")
    else:
        print(f"Input ya en caché: {dest} (usa --force para re-descargar)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
