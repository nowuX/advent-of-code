# Advent of Code (Rust + just + Python)

Plantilla de repositorio para resolver [Advent of Code](https://adventofcode.com/2026) en Rust, usando `just` como runner de tareas y un script en Python (solo librería estándar) para descargar y cachear tus *inputs* personales.

## Índice

- [Requisitos previos](#requisitos-previos)
- [Configuración inicial](#configuración-inicial)
- [Flujo de trabajo con `just`](#flujo-de-trabajo-con-just)
  - [Uso diario](#uso-diario)
  - [Extras](#extras)
  - [Opciones del binario de cada día](#opciones-del-binario-de-cada-día)
  - [Archivo de ejemplo para tests (`mod tests`)](#archivo-de-ejemplo-para-tests-mod-tests)
- [Cumplimiento con los términos de Advent of Code (TOS)](#cumplimiento-con-los-términos-de-advent-of-code-tos)
- [Estructura del repositorio](#estructura-del-repositorio)

## Requisitos previos

- `rustc` y `cargo` (edición 2024)
- `just`
- `python3`
- `git`

## Configuración inicial

1. **Copia el archivo de entorno de ejemplo:**

   ```bash
   cp .env.example .env
   ```

2. **Obtén tu cookie `session` de Advent of Code:**
   - Inicia sesión en [adventofcode.com](https://adventofcode.com).
   - Abre las herramientas de desarrollador del navegador (`F12`).
   - Ve a **Application** (Chrome/Edge) o **Storage** (Firefox) -> **Cookies** -> `https://adventofcode.com`.
   - Copia el valor de la cookie llamada `session`.

3. **Configura `.env`:**

   ```env
   AOC_SESSION=tu_cookie_de_sesion_real
   AOC_YEAR=2026
   AOC_USER_AGENT="github.com/tu-usuario/tu-repo by tu-email@example.com"
   ```

   > También puedes guardar la cookie en `.aoc_session`, pasar `--session` al script o exportar `AOC_SESSION` en tu shell. El archivo `.env` y `.aoc_session` están ignorados por Git.

4. **Verifica el entorno:**

   ```bash
   just doctor
   ```

## Flujo de trabajo con `just`

### Uso diario

| Comando | Descripción | Ejemplo |
| --- | --- | --- |
| `just start <día> [año]` | Crea la plantilla Rust, el archivo de ejemplo y descarga el input | `just start 1` |
| `just run <día> [año]` | Ejecuta el binario en modo debug | `just run 1` / `just run 1 --part 1` |
| `just test [día] [año]` | Ejecuta todos los tests o los de un día | `just test` / `just test 1` |

### Extras

| Comando | Descripción | Ejemplo |
| --- | --- | --- |
| `just release <día> [año]` | Ejecuta el binario compilado en `--release` | `just release 1` |
| `just bench [día] [año]` | Ejecuta benchmarks con `zench` en `--release` | `just bench 1` / `just bench` |
| `just new <día> [año]` | Crea `src/bin/y<año>_d<día>.rs` e `inputs/<año>/day<día>_example.txt` | `just new 1` / `just new 1 2025` |
| `just fetch <día> [año]` | Descarga y cachea `inputs/<año>/day<día>.txt` | `just fetch 1` / `just fetch 1 --force` |
| `just check` | Ejecuta `fmt --check`, `clippy`, `cargo test` y Python | `just check` |
| `just fmt` | Formatea el código Rust con `rustfmt` | `just fmt` |
| `just test-scripts` | Ejecuta los tests unitarios de Python | `just test-scripts` |
| `just doctor` | Verifica herramientas, sesión y `.gitignore` | `just doctor` |
| `just clean` | Ejecuta `cargo clean` | `just clean` |

### Opciones del binario de cada día

Cada día soporta:

- `-p, --part <1|2>`: ejecuta solo la parte 1 o la parte 2.
- `-i, --input <ruta>` (o ruta posicional): usa un archivo de entrada alternativo (útil para probar con ejemplos).
- `-h, --help`: muestra la ayuda del binario.

### Archivo de ejemplo para tests (`mod tests`)

`just new` (y `just start`) también crean automáticamente `inputs/<año>/day<dd>_example.txt` (ignorado por Git). Puedes pegar ahí el ejemplo del enunciado y `mod tests` lo carga en tiempo de ejecución mediante `aoc::read_example(YEAR, DAY)` — así nunca subes ejemplos/inputs al repo y el proyecto sigue compilando y pasando `cargo test` al clonarlo en limpio.

También puedes usar el script de descarga directamente:

```bash
python3 scripts/fetch_input.py --day 1 --year 2026
```

## Cumplimiento con los términos de Advent of Code (TOS)

Según [adventofcode.com/2026/about](https://adventofcode.com/2026/about):

- **No subas tus inputs ni el enunciado de los puzzles** si publicas este repositorio: la carpeta `inputs/` está ignorada en `.gitignore` (solo se versiona `inputs/.gitkeep`).
- **No subas tu cookie de sesión**: `.env`, `.env.*` y `.aoc_session` están ignorados en `.gitignore`.
- **Caché local por defecto**: `fetch_input.py` evita repetir peticiones si el archivo ya existe localmente (solo vuelve a descargar con `--force`) y envía `User-Agent` personalizado.
- **Tus soluciones son tuyas**: AoC permite publicar tu código de solución y enlazar a los problemas.

## Estructura del repositorio

```text
.
├── .env.example          # Plantilla de variables de entorno (sin secretos)
├── .gitignore            # Excluye target/, inputs/*, .env y .aoc_session
├── Cargo.toml            # Crate Rust (edition 2024; `zench` en dev-dependencies)
├── README.md
├── justfile              # Comandos de automatización con just
├── inputs/
│   └── .gitkeep          # Mantiene el directorio sin versionar inputs
├── scripts/
│   ├── fetch_input.py    # Descargador de inputs con caché y manejo de errores
│   ├── scaffold.py       # Generador de días desde la plantilla
│   └── test_scripts.py   # Tests unitarios Python (stdlib unittest)
├── src/
│   ├── lib.rs            # Re-exportaciones y punto para tus módulos/algoritmos
│   ├── cli.rs            # CLI común, runner y medición de tiempos
│   ├── input.rs          # Rutas y lectura de inputs/ejemplos
│   └── bin/              # Binarios por día: y<año>_d<día>.rs
└── templates/
    └── day.rs.tmpl       # Plantilla base para nuevos días
```
