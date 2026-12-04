// Advent of Code 2026 - Day 1
// https://adventofcode.com/2026/day/1

const YEAR: u16 = 2026;
const DAY: u8 = 1;

fn part1(input: &str) -> i64 {
    let _ = input;
    0
}

fn part2(input: &str) -> i64 {
    let _ = input;
    0
}

fn main() {
    aoc::run(YEAR, DAY, part1, part2);
}

#[cfg(test)]
mod tests {
    use super::*;

    // Pega el ejemplo del puzzle en `inputs/2026/day01_example.txt` (ignorado por Git).
    #[test]
    fn test_part1() {
        let Some(input) = aoc::read_example(YEAR, DAY) else {
            return;
        };
        assert_eq!(part1(&input), 0);
    }

    #[test]
    fn test_part2() {
        let Some(input) = aoc::read_example(YEAR, DAY) else {
            return;
        };
        assert_eq!(part2(&input), 0);
    }
}
