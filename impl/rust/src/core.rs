use std::time::Instant;

pub const MONTHS: [&str; 12] = [
    "Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez",
];

#[derive(Debug, Clone, Copy)]
pub struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    #[inline]
    pub const fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    #[inline]
    pub fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    #[inline]
    pub fn next_bound(&mut self, bound: u64) -> u64 {
        let threshold = bound.wrapping_neg() % bound;
        loop {
            let r = self.next_u64();
            if r >= threshold {
                return r % bound;
            }
        }
    }
}

#[inline]
fn draw_unique<const N: usize>(rng: &mut SplitMix64, min_val: u64, max_val: u64) -> [u8; N] {
    let span = max_val - min_val + 1;
    let mut used: u64 = 0;
    let mut out = [0u8; N];
    let mut count = 0usize;
    while count < N {
        let v = min_val + rng.next_bound(span);
        let bit = 1u64 << v;
        if (used & bit) == 0 {
            used |= bit;
            out[count] = v as u8;
            count += 1;
        }
    }
    out.sort_unstable();
    out
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DrawResult {
    pub seed: u64,
    pub mega_sena: [u8; 6],
    pub dupla_sena: [u8; 6],
    pub dia_de_sorte: [u8; 7],
    pub lucky_month: &'static str,
    pub loto_facil: [u8; 15],
}

#[derive(Debug, Clone, PartialEq)]
pub struct BenchResult {
    pub start_seed: u64,
    pub count: u64,
    pub target: [u8; 6],
    pub hits_4: u64,
    pub hits_5: u64,
    pub hits_6: u64,
    pub best_hits: u8,
    pub best_seed: u64,
    pub best_draw: [u8; 6],
    pub checksum: u64,
    pub elapsed_ms: f64,
    pub seeds_per_sec: f64,
}

pub fn draw_all(seed: u64) -> DrawResult {
    let mut rng = SplitMix64::new(seed);
    let mega_sena = draw_unique::<6>(&mut rng, 1, 60);
    let dupla_sena = draw_unique::<6>(&mut rng, 1, 50);
    let lucky_month = MONTHS[rng.next_bound(12) as usize];
    let dia_de_sorte = draw_unique::<7>(&mut rng, 1, 30);
    let loto_facil = draw_unique::<15>(&mut rng, 1, 25);
    DrawResult {
        seed,
        mega_sena,
        dupla_sena,
        dia_de_sorte,
        lucky_month,
        loto_facil,
    }
}

pub fn run_bench(start_seed: u64, count: u64, target: [u8; 6]) -> BenchResult {
    let t0 = Instant::now();
    let mut target_mask: u64 = 0;
    for &n in &target {
        target_mask |= 1u64 << n;
    }

    let mut checksum: u64 = 0xCBF2_9CE4_8422_2325;
    let mut hits_4: u64 = 0;
    let mut hits_5: u64 = 0;
    let mut hits_6: u64 = 0;
    let mut best_hits: u8 = 0;
    let mut best_seed: u64 = start_seed;
    let mut best_draw: [u8; 6] = [0; 6];
    let threshold60: u64 = 60u64.wrapping_neg() % 60;

    for i in 0..count {
        let s = start_seed.wrapping_add(i);
        let mut rng = SplitMix64::new(s);
        let mut used: u64 = 0;
        let mut draw = [0u8; 6];
        let mut idx = 0usize;
        while idx < 6 {
            let v = loop {
                let r = rng.next_u64();
                if r >= threshold60 {
                    break 1 + (r % 60);
                }
            };
            let bit = 1u64 << v;
            if (used & bit) == 0 {
                used |= bit;
                draw[idx] = v as u8;
                idx += 1;
            }
        }
        // Insertion sort for 6 elements (branch-light, fast)
        for a in 1..6 {
            let key = draw[a];
            let mut b = a;
            while b > 0 && draw[b - 1] > key {
                draw[b] = draw[b - 1];
                b -= 1;
            }
            draw[b] = key;
        }

        let m = (used & target_mask).count_ones() as u8;
        if m >= 4 {
            hits_4 += 1;
            if m >= 5 {
                hits_5 += 1;
                if m == 6 {
                    hits_6 += 1;
                }
            }
        }
        if i == 0 || m > best_hits {
            best_hits = m;
            best_seed = s;
            best_draw = draw;
        }
        for &n in &draw {
            checksum ^= n as u64;
            checksum = checksum.wrapping_mul(0x0100_0000_01B3);
        }
    }

    let elapsed_ms = t0.elapsed().as_secs_f64() * 1000.0;
    let seeds_per_sec = if elapsed_ms > 0.0 {
        (count as f64) / (elapsed_ms / 1000.0)
    } else {
        0.0
    };

    BenchResult {
        start_seed,
        count,
        target,
        hits_4,
        hits_5,
        hits_6,
        best_hits,
        best_seed,
        best_draw,
        checksum,
        elapsed_ms,
        seeds_per_sec,
    }
}

pub fn format_slice(nums: &[u8]) -> String {
    let mut out = String::with_capacity(nums.len() * 3 + 2);
    out.push('[');
    for (i, n) in nums.iter().enumerate() {
        if i > 0 {
            out.push(',');
        }
        out.push_str(&n.to_string());
    }
    out.push(']');
    out
}

pub fn draw_to_json(d: &DrawResult) -> String {
    format!(
        "{{\"seed\":{},\"mega_sena\":{},\"dupla_sena\":{},\"dia_de_sorte\":{},\"lucky_month\":\"{}\",\"loto_facil\":{}}}",
        d.seed,
        format_slice(&d.mega_sena),
        format_slice(&d.dupla_sena),
        format_slice(&d.dia_de_sorte),
        d.lucky_month,
        format_slice(&d.loto_facil)
    )
}

pub fn bench_to_json(b: &BenchResult) -> String {
    format!(
        "{{\"start_seed\":{},\"count\":{},\"target\":{},\"hits_4\":{},\"hits_5\":{},\"hits_6\":{},\"best_hits\":{},\"best_seed\":{},\"best_draw\":{},\"checksum\":\"{:016x}\",\"elapsed_ms\":{:.3},\"seeds_per_sec\":{:.1}}}",
        b.start_seed,
        b.count,
        format_slice(&b.target),
        b.hits_4,
        b.hits_5,
        b.hits_6,
        b.best_hits,
        b.best_seed,
        format_slice(&b.best_draw),
        b.checksum,
        b.elapsed_ms,
        b.seeds_per_sec
    )
}

pub fn bench_nonce() -> u64 {
    420001
}

