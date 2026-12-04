// Advent of Code 2026 - Day 1
// https://adventofcode.com/2026/day/1

const YEAR: u16 = 2026;
const DAY: u8 = 1;

fn part1(input: &str) -> i64 {
    let mut counts: Vec<u32> = Vec::new();
    for line in input.lines() {
        let id: usize = line.trim().parse().unwrap();
        if id >= counts.len() {
            counts.resize(id + 1, 0);
        }
        counts[id] += 1;
    }

    let mut top: [(u32, usize); 3] = [(0, 0); 3];
    for (id, count) in counts.into_iter().enumerate() {
        if count > top[2].0 {
            top[2] = (count, id);
            if top[2].0 > top[1].0 {
                top.swap(1, 2);
                if top[1].0 > top[0].0 {
                    top.swap(0, 1);
                }
            }
        }
    }

    top.iter().map(|&(_, id)| id as i64).product()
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
        assert_eq!(part1(&input), 186276);
    }

    #[test]
    fn test_part2() {
        let Some(input) = aoc::read_example(YEAR, DAY) else {
            return;
        };
        assert_eq!(part2(&input), 0);
    }

    #[test]
    #[ignore = "benchmark (usa `just bench`)"]
    fn bench_day() {
        let Some(input) = aoc::read_input(YEAR, DAY) else {
            return;
        };
        zench::bench!(
            "part1" => zench::bx(part1(zench::bx(input.as_str()))),
            "part2" => zench::bx(part2(zench::bx(input.as_str()))),
        );
    }
}
