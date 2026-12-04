set shell := ["bash", "-euo", "pipefail", "-c"]
set dotenv-load := true

default_year := env("AOC_YEAR", "2026")

# Muestra todas las recetas disponibles
[private]
default:
    @just --list --unsorted

# --- Uso diario ---

# Prepara un día completo (plantilla Rust, archivo de ejemplo e input real)
[group('uso diario')]
start day year=default_year:
    just new {{day}} {{year}}
    just fetch {{day}} {{year}}

# Ejecuta un día en modo debug: `just run <day> [year] [--part 1|2] [--input PATH]`
[group('uso diario')]
[positional-arguments]
run day *args:
    #!/usr/bin/env bash
    set -euo pipefail
    day="$1"
    shift
    if [[ ! "$day" =~ ^[0-9]+$ ]]; then
        echo "Error: día inválido '$day' (usa un número 1-25)." >&2
        exit 2
    fi
    year="{{default_year}}"
    if [[ $# -ge 1 && "$1" =~ ^[0-9]{4}$ ]]; then
        year="$1"
        shift
    fi
    day_pad=$(printf '%02d' "$((10#${day}))")
    cargo run --bin "y${year}_d${day_pad}" -- "$@"

# Ejecuta tests de Rust (`just test` para todos, o `just test <day> [year]`)
[group('uso diario')]
[positional-arguments]
test *args:
    #!/usr/bin/env bash
    set -euo pipefail
    if [[ $# -eq 0 ]]; then
        cargo test
        exit 0
    fi
    if [[ "$1" =~ ^[0-9]+$ ]]; then
        day="$1"
        shift
        year="{{default_year}}"
        if [[ $# -ge 1 && "$1" =~ ^[0-9]{4}$ ]]; then
            year="$1"
            shift
        fi
        day_pad=$(printf '%02d' "$((10#${day}))")
        cargo test --bin "y${year}_d${day_pad}" -- "$@"
    else
        cargo test "$@"
    fi

# --- Extras ---

# Ejecuta un día en modo release: `just release <day> [year] [--part 1|2] [--input PATH]`
[group('extras')]
[positional-arguments]
release day *args:
    #!/usr/bin/env bash
    set -euo pipefail
    day="$1"
    shift
    if [[ ! "$day" =~ ^[0-9]+$ ]]; then
        echo "Error: día inválido '$day' (usa un número 1-25)." >&2
        exit 2
    fi
    year="{{default_year}}"
    if [[ $# -ge 1 && "$1" =~ ^[0-9]{4}$ ]]; then
        year="$1"
        shift
    fi
    day_pad=$(printf '%02d' "$((10#${day}))")
    cargo run --release --bin "y${year}_d${day_pad}" -- "$@"

# Ejecuta benchmarks con zench en release (`just bench` o `just bench <day> [year]`)
[group('extras')]
[positional-arguments]
bench *args:
    #!/usr/bin/env bash
    set -euo pipefail
    if [[ $# -eq 0 ]]; then
        cargo test --release bench_ -- --include-ignored --nocapture
        exit 0
    fi
    if [[ "$1" =~ ^[0-9]+$ ]]; then
        day="$1"
        shift
        year="{{default_year}}"
        if [[ $# -ge 1 && "$1" =~ ^[0-9]{4}$ ]]; then
            year="$1"
            shift
        fi
        day_pad=$(printf '%02d' "$((10#${day}))")
        cargo test --release --bin "y${year}_d${day_pad}" bench_ -- --include-ignored --nocapture "$@"
    else
        cargo test --release bench_ -- --include-ignored --nocapture "$@"
    fi

# Crea el archivo Rust y `inputs/<year>/day<dd>_example.txt`: `just new <day> [year] [--force]`
[group('extras')]
[positional-arguments]
new day *args:
    #!/usr/bin/env bash
    set -euo pipefail
    day="$1"
    shift
    if [[ ! "$day" =~ ^[0-9]+$ ]]; then
        echo "Error: día inválido '$day' (usa un número 1-25)." >&2
        exit 2
    fi
    year="{{default_year}}"
    if [[ $# -ge 1 && "$1" =~ ^[0-9]{4}$ ]]; then
        year="$1"
        shift
    fi
    python3 scripts/scaffold.py --year "$year" --day "$((10#${day}))" "$@"

# Descarga el input de un día (con caché local): `just fetch <day> [year] [--force]`
[group('extras')]
[positional-arguments]
fetch day *args:
    #!/usr/bin/env bash
    set -euo pipefail
    day="$1"
    shift
    if [[ ! "$day" =~ ^[0-9]+$ ]]; then
        echo "Error: día inválido '$day' (usa un número 1-25)." >&2
        exit 2
    fi
    year="{{default_year}}"
    if [[ $# -ge 1 && "$1" =~ ^[0-9]{4}$ ]]; then
        year="$1"
        shift
    fi
    python3 scripts/fetch_input.py --year "$year" --day "$((10#${day}))" "$@"

# Verifica formato, clippy, tests de Rust y tests de Python
[group('extras')]
check:
    cargo fmt --check
    cargo clippy --all-targets -- -D warnings
    cargo test
    just test-scripts

# Formatea el código Rust
[group('extras')]
fmt:
    cargo fmt

# Ejecuta los tests unitarios de los scripts Python
[group('extras')]
test-scripts:
    python3 -m unittest discover -s scripts -p "test_*.py" -v

# Comprueba herramientas instaladas, estado de la sesión y reglas de .gitignore
[group('extras')]
doctor:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "rustc:   $(rustc --version)"
    echo "cargo:   $(cargo --version)"
    echo "just:    $(just --version)"
    echo "python3: $(python3 --version)"
    if python3 -c 'import sys; sys.path.insert(0, "scripts"); import fetch_input; fetch_input.load_session(None)' >/dev/null 2>&1; then
        echo "session: CONFIGURADA"
    else
        echo "session: PENDIENTE (copia .env.example a .env y configura AOC_SESSION)"
    fi
    if git check-ignore -q inputs/2026/day01.txt; then
        echo "gitignore inputs/: OK"
    else
        echo "gitignore inputs/: FALLO" >&2
        exit 1
    fi
    if git check-ignore -q .env; then
        echo "gitignore .env:    OK"
    else
        echo "gitignore .env:    FALLO" >&2
        exit 1
    fi

# Limpia artefactos de compilación de Cargo
[group('extras')]
clean:
    cargo clean
