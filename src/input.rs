use std::io::ErrorKind;
use std::path::{Path, PathBuf};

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

#[cfg(test)]
mod tests {
    use super::*;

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
}
