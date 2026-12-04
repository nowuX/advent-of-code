use std::fmt::Display;
use std::io::ErrorKind;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

/// Selects which puzzle part(s) to execute.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PartFilter {
    Both,
    One,
    Two,
}

/// Parsed CLI options for an Advent of Code day binary.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CliConfig {
    pub part: PartFilter,
    pub input_path: Option<PathBuf>,
    pub show_help: bool,
}

/// Returns the default local path (`inputs/<year>/day<dd>.txt`) for a puzzle input.
pub fn input_path(year: u16, day: u8) -> PathBuf {
    PathBuf::from("inputs")
        .join(year.to_string())
        .join(format!("day{day:02}.txt"))
}

/// Returns the default local path (`inputs/<year>/day<dd>_example.txt`) for a puzzle example.
pub fn example_path(year: u16, day: u8) -> PathBuf {
    PathBuf::from("inputs")
        .join(year.to_string())
        .join(format!("day{day:02}_example.txt"))
}

/// Reads an example file from `path`, returning `None` only when it does not exist.
pub fn read_example_from(path: &Path) -> Option<String> {
    match std::fs::read_to_string(path) {
        Ok(content) => Some(content),
        Err(err) if err.kind() == ErrorKind::NotFound => None,
        Err(err) => panic!("Could not read example file '{}': {err}", path.display()),
    }
}

/// Reads `inputs/<year>/day<dd>_example.txt` from CWD or `CARGO_MANIFEST_DIR`, returning `None` if absent.
pub fn read_example(year: u16, day: u8) -> Option<String> {
    let rel = example_path(year, day);
    read_example_from(&rel)
        .or_else(|| read_example_from(&Path::new(env!("CARGO_MANIFEST_DIR")).join(&rel)))
}

/// Parses command-line arguments passed after the binary name.
pub fn parse_args(args: &[String]) -> Result<CliConfig, String> {
    let mut part = PartFilter::Both;
    let mut input_path: Option<PathBuf> = None;
    let mut show_help = false;

    let mut i = 0;
    while i < args.len() {
        let arg = &args[i];
        match arg.as_str() {
            "-h" | "--help" => {
                show_help = true;
            }
            "-p" | "--part" => {
                i += 1;
                let value = args
                    .get(i)
                    .ok_or_else(|| format!("Missing value for {arg} (expected 1 or 2)"))?;
                part = parse_part_value(value)?;
            }
            "-i" | "--input" => {
                i += 1;
                let value = args
                    .get(i)
                    .ok_or_else(|| format!("Missing value for {arg} (expected a file path)"))?;
                set_input_path(&mut input_path, value)?;
            }
            _ if arg.starts_with("--part=") => {
                let value = &arg["--part=".len()..];
                part = parse_part_value(value)?;
            }
            _ if arg.starts_with("--input=") => {
                let value = &arg["--input=".len()..];
                set_input_path(&mut input_path, value)?;
            }
            _ if arg.starts_with('-') => {
                return Err(format!("Unknown option: {arg}"));
            }
            _ => {
                set_input_path(&mut input_path, arg)?;
            }
        }
        i += 1;
    }

    Ok(CliConfig {
        part,
        input_path,
        show_help,
    })
}

fn parse_part_value(value: &str) -> Result<PartFilter, String> {
    match value {
        "1" => Ok(PartFilter::One),
        "2" => Ok(PartFilter::Two),
        _ => Err(format!("Invalid part '{value}' (expected 1 or 2)")),
    }
}

fn set_input_path(slot: &mut Option<PathBuf>, value: &str) -> Result<(), String> {
    if value.is_empty() {
        return Err("Input path cannot be empty".to_string());
    }
    if slot.is_some() {
        return Err(format!("Duplicate input path provided: '{value}'"));
    }
    *slot = Some(PathBuf::from(value));
    Ok(())
}

/// Formats an elapsed duration in `ns`, `µs`, `ms`, or `s`.
pub fn format_duration(duration: Duration) -> String {
    let nanos = duration.as_nanos();
    if nanos < 1_000 {
        format!("{nanos} ns")
    } else if nanos < 1_000_000 {
        format!("{:.2} µs", duration.as_secs_f64() * 1_000_000.0)
    } else if nanos < 1_000_000_000 {
        format!("{:.2} ms", duration.as_secs_f64() * 1_000.0)
    } else {
        format!("{:.3} s", duration.as_secs_f64())
    }
}

fn print_usage(year: u16, day: u8) {
    let default_path = input_path(year, day);
    println!(
        "Usage: y{year}_d{day:02} [OPTIONS] [INPUT_PATH]\n\n\
         Options:\n  \
         -p, --part <1|2>     Run only Part 1 or Part 2\n  \
         -i, --input <PATH>   Read puzzle input from PATH (default: {})\n  \
         -h, --help           Show this help message",
        default_path.display()
    );
}

fn run_part<T: Display>(label: &str, solver: fn(&str) -> T, input: &str) {
    let start = Instant::now();
    let answer = solver(input);
    let elapsed = format_duration(start.elapsed());
    println!("{label}: {answer} ({elapsed})");
}

/// CLI entrypoint for each Advent of Code day binary.
pub fn run<T1, T2>(year: u16, day: u8, part1: fn(&str) -> T1, part2: fn(&str) -> T2)
where
    T1: Display,
    T2: Display,
{
    let args: Vec<String> = std::env::args().skip(1).collect();
    let config = match parse_args(&args) {
        Ok(cfg) => cfg,
        Err(err) => {
            eprintln!("Error: {err}");
            eprintln!("Try '--help' for usage information.");
            std::process::exit(2);
        }
    };

    if config.show_help {
        print_usage(year, day);
        return;
    }

    let path = config
        .input_path
        .or_else(|| {
            std::env::var_os("AOC_INPUT")
                .filter(|v| !v.is_empty())
                .map(PathBuf::from)
        })
        .unwrap_or_else(|| input_path(year, day));

    let input = match std::fs::read_to_string(&path) {
        Ok(content) => content,
        Err(err) => {
            eprintln!(
                "Could not read input file '{}': {err}\n\
                 Hint: run `just fetch {day} {year}` to download your input, \
                 or pass `--input <path>`.",
                path.display()
            );
            std::process::exit(1);
        }
    };

    println!("=== Advent of Code {year} - Day {day:02} ===");
    match config.part {
        PartFilter::Both => {
            run_part("Part 1", part1, &input);
            run_part("Part 2", part2, &input);
        }
        PartFilter::One => run_part("Part 1", part1, &input),
        PartFilter::Two => run_part("Part 2", part2, &input),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn vec_args(items: &[&str]) -> Vec<String> {
        items.iter().map(|s| (*s).to_string()).collect()
    }

    #[test]
    fn test_input_path() {
        assert_eq!(input_path(2026, 1), PathBuf::from("inputs/2026/day01.txt"));
        assert_eq!(input_path(2024, 15), PathBuf::from("inputs/2024/day15.txt"));
    }

    #[test]
    fn test_example_path() {
        assert_eq!(
            example_path(2026, 1),
            PathBuf::from("inputs/2026/day01_example.txt")
        );
        assert_eq!(
            example_path(2024, 15),
            PathBuf::from("inputs/2024/day15_example.txt")
        );
    }

    #[test]
    fn test_read_example_from() {
        let missing =
            std::env::temp_dir().join(format!("aoc_missing_example_{}.txt", std::process::id()));
        let _ = std::fs::remove_file(&missing);
        assert_eq!(read_example_from(&missing), None);

        let existing =
            std::env::temp_dir().join(format!("aoc_existing_example_{}.txt", std::process::id()));
        std::fs::write(&existing, "line 1\nline 2\n").expect("should write temp example file");
        let loaded = read_example_from(&existing);
        let _ = std::fs::remove_file(&existing);
        assert_eq!(loaded.as_deref(), Some("line 1\nline 2\n"));
    }

    #[test]
    fn test_parse_args_defaults() {
        let cfg = parse_args(&[]).expect("empty args should succeed");
        assert_eq!(
            cfg,
            CliConfig {
                part: PartFilter::Both,
                input_path: None,
                show_help: false,
            }
        );
    }

    #[test]
    fn test_parse_args_part_and_input() {
        let cfg = parse_args(&vec_args(&["-p", "1", "-i", "/tmp/test.txt"]))
            .expect("short flags should parse");
        assert_eq!(cfg.part, PartFilter::One);
        assert_eq!(cfg.input_path, Some(PathBuf::from("/tmp/test.txt")));
        assert!(!cfg.show_help);

        let cfg_long = parse_args(&vec_args(&["--part", "2", "--input", "custom.in"]))
            .expect("long flags should parse");
        assert_eq!(cfg_long.part, PartFilter::Two);
        assert_eq!(cfg_long.input_path, Some(PathBuf::from("custom.in")));

        let cfg_eq = parse_args(&vec_args(&["--part=1", "--input=eq.in"]))
            .expect("equals syntax should parse");
        assert_eq!(cfg_eq.part, PartFilter::One);
        assert_eq!(cfg_eq.input_path, Some(PathBuf::from("eq.in")));
    }

    #[test]
    fn test_parse_args_positional_and_help() {
        let cfg_pos = parse_args(&vec_args(&["sample.txt"])).expect("positional path should parse");
        assert_eq!(cfg_pos.input_path, Some(PathBuf::from("sample.txt")));
        assert_eq!(cfg_pos.part, PartFilter::Both);

        let cfg_help = parse_args(&vec_args(&["-h"])).expect("help flag should parse");
        assert!(cfg_help.show_help);

        let cfg_help_long =
            parse_args(&vec_args(&["--help"])).expect("long help flag should parse");
        assert!(cfg_help_long.show_help);
    }

    #[test]
    fn test_parse_args_errors() {
        assert!(parse_args(&vec_args(&["-p"])).is_err());
        assert!(parse_args(&vec_args(&["--part", "3"])).is_err());
        assert!(parse_args(&vec_args(&["-i"])).is_err());
        assert!(parse_args(&vec_args(&["--unknown"])).is_err());
        assert!(parse_args(&vec_args(&["a.txt", "b.txt"])).is_err());
        assert!(parse_args(&vec_args(&["-i", "a.txt", "--input", "b.txt"])).is_err());
    }

    #[test]
    fn test_format_duration() {
        assert_eq!(format_duration(Duration::from_nanos(420)), "420 ns");
        assert_eq!(format_duration(Duration::from_micros(15)), "15.00 µs");
        assert_eq!(format_duration(Duration::from_millis(12)), "12.00 ms");
        assert_eq!(format_duration(Duration::from_millis(1500)), "1.500 s");
    }
}
