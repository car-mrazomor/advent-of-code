//! Advent of Code 2026 Day 6: Obscured Airfield
//!
//! Parse the wire manual (id -> connected ids), reconstruct the square grid
//! the wires describe, then report the ID of the light exactly in the middle.
//!
//! Usage:
//!   cargo run -- example.txt
//!   cargo run -- input.txt

use std::collections::HashMap;
use std::fs;

const DIRS: [(i64, i64); 4] = [(0, 1), (0, -1), (1, 0), (-1, 0)];

/// id -> list of ids it is wired to (both directions, since wires aren't
/// directional).
fn parse(input: &str) -> HashMap<u64, Vec<u64>> {
    let mut adj: HashMap<u64, Vec<u64>> = HashMap::new();

    for line in input.lines().map(str::trim).filter(|l| !l.is_empty()) {
        let (head, tail) = line.split_once('-').expect("line without '-'");
        let id: u64 = head.trim().parse().expect("bad light id");

        adj.entry(id).or_default();
        for other in tail.split(',').map(str::trim).filter(|s| !s.is_empty()) {
            let other: u64 = other.parse().expect("bad neighbour id");
            adj.entry(id).or_default().push(other);
            adj.entry(other).or_default().push(id);
        }
    }

    adj
}

/// Where every light sits on the grid, as (row, col).
///
/// A light's position is forced by its already-placed neighbours: a light with
/// one placed neighbour has a few options, but with two perpendicular ones the
/// spot is unique, and with three there is exactly one cell left. So the
/// search always picks the light with the most placed neighbours first, and
/// backtracks when a guess paints itself into a corner.
fn reconstruct(adj: &HashMap<u64, Vec<u64>>) -> HashMap<u64, (i64, i64)> {
    let _start = *adj
        .keys()
        .find(|id| adj[*id].len() == 2)
        .expect("no corner light (degree 2) found");

    let mut pos: HashMap<u64, (i64, i64)> = HashMap::new();
    let mut taken: HashMap<(i64, i64), u64> = HashMap::new();

    fn candidates(
        adj: &HashMap<u64, Vec<u64>>,
        id: u64,
        pos: &HashMap<u64, (i64, i64)>,
        taken: &HashMap<(i64, i64), u64>,
    ) -> Vec<(i64, i64)> {
        let placed: Vec<(i64, i64)> = adj[&id]
            .iter()
            .filter_map(|n| pos.get(n).copied())
            .collect();

        match placed.first() {
            // first light ever placed: it defines the origin
            None => vec![(0, 0)],
            Some(&(r, c)) => DIRS
                .into_iter()
                .map(|(dr, dc)| (r + dr, c + dc))
                .filter(|p| !taken.contains_key(p))
                // ...and must also touch every other placed neighbour
                .filter(|&(r, c)| {
                    placed.iter().all(|&(pr, pc)| pr.abs_diff(r) + pc.abs_diff(c) == 1)
                })
                .collect(),
        }
    }

    fn place(
        adj: &HashMap<u64, Vec<u64>>,
        pos: &mut HashMap<u64, (i64, i64)>,
        taken: &mut HashMap<(i64, i64), u64>,
    ) -> bool {
        if pos.len() == adj.len() {
            return true;
        }

        // most-constrained-first: the light with the most placed neighbours
        let next = adj
            .keys()
            .filter(|id| !pos.contains_key(id))
            .map(|id| {
                let placed = adj[id].iter().filter(|n| pos.contains_key(n)).count();
                (*id, placed)
            })
            .max_by_key(|(_, placed)| *placed)
            .map(|(id, _)| id)
            .expect("lights left but none adjacent to the placed ones");

        for candidate in candidates(adj, next, pos, taken) {
            pos.insert(next, candidate);
            taken.insert(candidate, next);

            if place(adj, pos, taken) {
                return true;
            }

            pos.remove(&next);
            taken.remove(&candidate);
        }

        false
    }

    assert!(place(adj, &mut pos, &mut taken), "no grid layout fits the wires");
    pos
}

fn main() {
    let path = std::env::args()
        .nth(1)
        .expect("usage: aoc-day6 <input.txt>");
    let input = fs::read_to_string(&path).expect("cannot read input");
    let adj = parse(&input);

    let wires: usize = adj.values().map(Vec::len).sum::<usize>() / 2;
    println!("{} lights, {} wires", adj.len(), wires);

    let pos = reconstruct(&adj);

    // sanity: every wire must join two grid neighbours, and every cell filled
    for (id, neighbours) in &adj {
        let (r, c) = pos[id];
        for n in neighbours {
            let (nr, nc) = pos[n];
            assert_eq!(
                r.abs_diff(nr) + c.abs_diff(nc),
                1,
                "light {} and {} are wired but not adjacent",
                id,
                n
            );
        }
    }
    assert_eq!(pos.len(), pos.values().collect::<std::collections::HashSet<_>>().len(),
        "two lights share a cell");

    // coordinates can be negative, so size is (max - min + 1) on each axis
    let rows = pos.values().map(|p| p.0).max().unwrap() - pos.values().map(|p| p.0).min().unwrap() + 1;
    let cols = pos.values().map(|p| p.1).max().unwrap() - pos.values().map(|p| p.1).min().unwrap() + 1;
    assert_eq!(rows, cols, "grid is not square ({}x{})", rows, cols);
    println!("grid: {}x{}", rows, cols);

    // shift everything so the top-left corner is (0, 0)
    let r0 = pos.values().map(|p| p.0).min().unwrap();
    let c0 = pos.values().map(|p| p.1).min().unwrap();
    let pos: HashMap<u64, (i64, i64)> =
        pos.into_iter().map(|(id, (r, c))| (id, (r - r0, c - c0))).collect();

    let mid = (rows / 2, cols / 2);
    let middle = *pos
        .iter()
        .find(|(_, p)| **p == mid)
        .expect("no light at the middle")
        .0;

    println!("middle light id: {}", middle);

    // draw it, so the answer can be checked by eye
    for r in 0..rows {
        let mut line = String::new();
        for c in 0..cols {
            let id = *pos
                .iter()
                .find(|(_, p)| **p == (r, c))
                .expect("hole in grid")
                .0;
            line.push_str(&format!("{:>3}", id));
        }
        println!("{}", line);
    }

    // ---- Part Two: orient the grid with three known lights ----
    // anchors come from argv if given, so the small example can be checked
    let args: Vec<String> = std::env::args().skip(2).collect();
    let anchors: Vec<(u64, (i64, i64))> = if args.is_empty() {
        ANCHORS.to_vec()
    } else {
        args.chunks(3)
            .map(|c| {
                (
                    c[0].parse().expect("anchor id"),
                    (c[1].parse().expect("anchor x"), c[2].parse().expect("anchor y")),
                )
            })
            .collect()
    };
    part_two(&pos, &adj, &anchors);
}

/// Coordinates for lights 1, 2 and 3, per the puzzle text.
const ANCHORS: [(u64, (i64, i64)); 3] = [(1, (47, 30)), (2, (29, 59)), (3, (56, 35))];

/// The 8 orientations of the plane: 4 rotations, each mirrored or not.
const ORIENTATIONS: [(i64, i64, i64, i64); 8] = [
    (1, 0, 0, 1),    // identity
    (0, 1, 1, 0),    // rotate 90
    (-1, 0, 0, 1),   // rotate 180
    (0, -1, 1, 0),   // rotate 270
    (-1, 0, 0, -1),  // mirror + rotate 180
    (0, -1, -1, 0),  // mirror + rotate 270
    (1, 0, 0, -1),   // mirror across x
    (0, 1, -1, 0),   // mirror across y
];

fn part_two(
    pos: &HashMap<u64, (i64, i64)>,
    adj: &HashMap<u64, Vec<u64>>,
    anchors: &[(u64, (i64, i64))],
) {
    for &(id, _) in anchors {
        assert!(pos.contains_key(&id), "anchor light {} is missing", id);
    }

    let p = |id: u64| *pos.get(&id).unwrap();
    let (p1, p2, p3) = (p(anchors[0].0), p(anchors[1].0), p(anchors[2].0));
    let (t1, t2, t3) = (anchors[0].1, anchors[1].1, anchors[2].1);

    // Find the one orientation that puts all three anchors where they belong.
    // (a, b, c, d) is the linear part: (x, y) -> (a*x + b*y, c*x + d*y).
    let mut chosen: Option<(i64, i64, i64, i64, i64, i64)> = None;
    for &(a, b, c, d) in &ORIENTATIONS {
        let m = |q: (i64, i64)| (a * q.0 + b * q.1, c * q.0 + d * q.1);
        // shift so light 1 lands on its target
        let (x1, y1) = m(p1);
        let (ox, oy) = (t1.0 - x1, t1.1 - y1);

        let ok = [m(p2), m(p3)]
            .iter()
            .zip([t2, t3].iter())
            .all(|(q, t)| q.0 + ox == t.0 && q.1 + oy == t.1);

        if ok {
            assert!(chosen.is_none(), "more than one orientation fits");
            chosen = Some((a, b, c, d, ox, oy));
        }
    }

    let (a, b, c, d, ox, oy) = chosen.expect("no orientation lines the three lights up");
    let place = |id: u64| {
        let p = p(id);
        (a * p.0 + b * p.1 + ox, c * p.0 + d * p.1 + oy)
    };

    let wanted: u64 = 2026;
    if !pos.contains_key(&wanted) {
        println!("\npart two: light {} is not in this grid, skipping", wanted);
        return;
    }

    // the transform must be an isometry: every wire still joins neighbours
    for (id, neighbours) in adj.iter() {
        let (ar, ac) = place(*id);
        for n in neighbours {
            let (br, bc) = place(*n);
            assert_eq!(ar.abs_diff(br) + ac.abs_diff(bc), 1, "wire {}-{} broke", id, n);
        }
    }

    let (x, y) = place(wanted);
    println!("\npart two: light {} is at {},{}", wanted, x, y);
}
