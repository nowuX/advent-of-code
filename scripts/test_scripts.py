#!/usr/bin/env python3
"""Tests unitarios (sin red) para fetch_input.py y scaffold.py."""

from __future__ import annotations

import io
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import fetch_input
import scaffold


class _FakeResponse:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


class FetchInputTests(unittest.TestCase):
    def test_parse_dotenv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dotenv = Path(tmp) / ".env"
            dotenv.write_text(
                "\n"
                "# comentario\n"
                "AOC_SESSION=\"abc=123==\"\n"
                "export AOC_YEAR='2026'\n"
                "AOC_USER_AGENT=my-agent\n"
                "INVALID_LINE\n",
                encoding="utf-8",
            )
            parsed = fetch_input.parse_dotenv(dotenv)
            self.assertEqual(
                parsed,
                {
                    "AOC_SESSION": "abc=123==",
                    "AOC_YEAR": "2026",
                    "AOC_USER_AGENT": "my-agent",
                },
            )

    def test_normalize_session(self) -> None:
        self.assertEqual(fetch_input.normalize_session("  'session=secret123'  "), "secret123")
        self.assertEqual(fetch_input.normalize_session('SESSION="tok_456"'), 'tok_456')
        self.assertEqual(fetch_input.normalize_session("your_session_cookie_here"), "")
        self.assertEqual(fetch_input.normalize_session("CHANGEME"), "")
        self.assertEqual(fetch_input.normalize_session("   "), "")

    def test_load_session_precedence_and_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ValueError):
                    fetch_input.load_session(None, repo_root=root)

                (root / ".aoc_session").write_text("from_file\n", encoding="utf-8")
                self.assertEqual(fetch_input.load_session(None, repo_root=root), "from_file")

                (root / ".env").write_text("AOC_SESSION=from_dotenv\n", encoding="utf-8")
                self.assertEqual(fetch_input.load_session(None, repo_root=root), "from_dotenv")

                with mock.patch.dict(os.environ, {"AOC_SESSION": "from_env"}, clear=False):
                    self.assertEqual(fetch_input.load_session(None, repo_root=root), "from_env")
                    self.assertEqual(
                        fetch_input.load_session("from_cli", repo_root=root),
                        "from_cli",
                    )

    def test_fetch_and_save_downloads_caches_and_forces(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seen_requests: list[tuple[str, str | None, str | None]] = []
            payload_v1 = b"100\n200\n  trailing\n"
            payload_v2 = b"999\n"

            def fake_opener(req, timeout=15):
                seen_requests.append(
                    (
                        req.full_url,
                        req.get_header("Cookie"),
                        req.get_header("User-agent"),
                    )
                )
                payload = payload_v1 if len(seen_requests) == 1 else payload_v2
                return _FakeResponse(payload)

            with mock.patch.dict(os.environ, {}, clear=True):
                dest, downloaded = fetch_input.fetch_and_save(
                    2026,
                    4,
                    session="secret_token_123",
                    user_agent="test-ua/1.0",
                    repo_root=root,
                    opener=fake_opener,
                )

            self.assertTrue(downloaded)
            self.assertEqual(dest, root / "inputs" / "2026" / "day04.txt")
            self.assertEqual(dest.read_bytes(), payload_v1)
            self.assertEqual(
                seen_requests,
                [
                    (
                        "https://adventofcode.com/2026/day/4/input",
                        "session=secret_token_123",
                        "test-ua/1.0",
                    )
                ],
            )

            # Sin sesión ni red, el hit de caché debe funcionar sin llamar a opener.
            def fail_opener(req, timeout=15):
                raise AssertionError("No debería llamarse opener en cache hit")

            with mock.patch.dict(os.environ, {}, clear=True):
                cached_dest, cached_downloaded = fetch_input.fetch_and_save(
                    2026,
                    4,
                    repo_root=root,
                    opener=fail_opener,
                )
            self.assertFalse(cached_downloaded)
            self.assertEqual(cached_dest, dest)

            # Con force=True debe volver a descargar y sobrescribir.
            dest_forced, downloaded_forced = fetch_input.fetch_and_save(
                2026,
                4,
                session="secret_token_123",
                user_agent="test-ua/1.0",
                force=True,
                repo_root=root,
                opener=fake_opener,
            )
            self.assertTrue(downloaded_forced)
            self.assertEqual(dest_forced.read_bytes(), payload_v2)

    def test_download_errors_never_leak_session(self) -> None:
        secret = "super_secret_cookie_value"

        def bad_session_opener(req, timeout=15):
            return _FakeResponse(b"Puzzle inputs differ by user.  Please log in to get your puzzle input.")

        with self.assertRaises(RuntimeError) as ctx:
            fetch_input.download_input(2026, 1, secret, "ua", opener=bad_session_opener)
        self.assertNotIn(secret, str(ctx.exception))

        for code in (400, 404, 429):
            def http_err_opener(req, timeout=15, status=code):
                raise urllib.error.HTTPError(
                    req.full_url,
                    status,
                    "Error",
                    hdrs=None,  # type: ignore[arg-type]
                    fp=io.BytesIO(b""),
                )

            with self.assertRaises(RuntimeError) as err_ctx:
                fetch_input.download_input(2026, 1, secret, "ua", opener=http_err_opener)
            self.assertIn(str(code), str(err_ctx.exception))
            self.assertNotIn(secret, str(err_ctx.exception))


class ScaffoldTests(unittest.TestCase):
    def test_scaffold_day_create_skip_and_force(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tmpl = root / "templates" / "day.rs.tmpl"
            tmpl.parent.mkdir(parents=True, exist_ok=True)
            tmpl.write_text(
                (fetch_input.REPO_ROOT / "templates" / "day.rs.tmpl").read_text(encoding="utf-8"),
                encoding="utf-8",
            )

            result = scaffold.scaffold_day(2026, 5, repo_root=root)
            self.assertTrue(result.source_created)
            self.assertTrue(result.example_created)
            self.assertEqual(result.source_path, root / "src" / "bin" / "y2026_d05.rs")
            self.assertEqual(
                result.example_path, root / "inputs" / "2026" / "day05_example.txt"
            )
            content = result.source_path.read_text(encoding="utf-8")
            self.assertIn("const YEAR: u16 = 2026;", content)
            self.assertIn("const DAY: u8 = 5;", content)
            self.assertIn("https://adventofcode.com/2026/day/5", content)
            self.assertIn("aoc::read_example(YEAR, DAY)", content)
            self.assertIn("inputs/2026/day05_example.txt", content)
            self.assertEqual(result.example_path.read_text(encoding="utf-8"), "")

            # Sin force no debe sobrescribir cambios locales en ninguno de los dos archivos.
            result.source_path.write_text("// custom code\n", encoding="utf-8")
            result.example_path.write_text("custom sample\n", encoding="utf-8")
            skipped = scaffold.scaffold_day(2026, 5, repo_root=root)
            self.assertFalse(skipped.source_created)
            self.assertFalse(skipped.example_created)
            self.assertEqual(
                result.source_path.read_text(encoding="utf-8"), "// custom code\n"
            )
            self.assertEqual(
                result.example_path.read_text(encoding="utf-8"), "custom sample\n"
            )

            # Con force=True regenera el .rs pero preserva el archivo de ejemplo manual.
            forced = scaffold.scaffold_day(2026, 5, force=True, repo_root=root)
            self.assertTrue(forced.source_created)
            self.assertFalse(forced.example_created)
            self.assertIn(
                "const YEAR: u16 = 2026;",
                result.source_path.read_text(encoding="utf-8"),
            )
            self.assertEqual(
                result.example_path.read_text(encoding="utf-8"), "custom sample\n"
            )

            # Si falta el archivo de ejemplo, scaffold_day sin force lo recrea sin tocar el .rs.
            result.example_path.unlink()
            recreated_ex = scaffold.scaffold_day(2026, 5, repo_root=root)
            self.assertFalse(recreated_ex.source_created)
            self.assertTrue(recreated_ex.example_created)
            self.assertEqual(result.example_path.read_text(encoding="utf-8"), "")


if __name__ == "__main__":
    unittest.main()
