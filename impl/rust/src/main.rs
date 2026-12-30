mod ui;

use seedmoment_rust::core::{bench_to_json, draw_all, draw_to_json, run_bench};
use std::env;
use std::process;
use std::time::{SystemTime, UNIX_EPOCH};

fn parse_target(raw: &str) -> Result<[u8; 6], String> {
    let parts: Vec<u8> = raw
        .split(',')
        .filter(|s| !s.trim().is_empty())
        .map(|s| s.trim().parse::<u8>().map_err(|e| e.to_string()))
        .collect::<Result<Vec<_>, _>>()?;
    if parts.len() != 6 {
        return Err("target must have 6 integers".to_string());
    }
    let mut mask = 0u64;
    let mut arr = [0u8; 6];
    for (i, &n) in parts.iter().enumerate() {
        if !(1..=60).contains(&n) || (mask & (1u64 << n)) != 0 {
            return Err("target must have 6 unique integers in 1..60".to_string());
        }
        mask |= 1u64 << n;
        arr[i] = n;
    }
    Ok(arr)
}

fn now_unix_secs() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
}

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    if args.is_empty() {
        eprintln!("Usage: seedmoment <draw|bench|ui> [options]");
        process::exit(2);
    }

    match args[0].as_str() {
        "draw" => {
            let mut seed: Option<u64> = None;
            let mut use_now = false;
            let mut i = 1;
            while i < args.len() {
                match args[i].as_str() {
                    "--seed" => {
                        i += 1;
                        seed = args.get(i).and_then(|s| s.parse::<u64>().ok());
                    }
                    "--now" => use_now = true,
                    other => {
                        eprintln!("Unknown flag: {other}");
                        process::exit(2);
                    }
                }
                i += 1;
            }
            let s = if use_now {
                now_unix_secs()
            } else if let Some(v) = seed {
                v
            } else {
                eprintln!("Expected --seed <u64> or --now");
                process::exit(2);
            };
            println!("{}", draw_to_json(&draw_all(s)));
        }
        "bench" => {
            let mut start_seed: Option<u64> = None;
            let mut count: Option<u64> = None;
            let mut target: [u8; 6] = [7, 14, 23, 31, 42, 58];
            let mut i = 1;
            while i < args.len() {
                match args[i].as_str() {
                    "--start-seed" => {
                        i += 1;
                        start_seed = args.get(i).and_then(|s| s.parse::<u64>().ok());
                    }
                    "--count" => {
                        i += 1;
                        count = args.get(i).and_then(|s| s.parse::<u64>().ok());
                    }
                    "--target" => {
                        i += 1;
                        let raw = args.get(i).map(|s| s.as_str()).unwrap_or("");
                        match parse_target(raw) {
                            Ok(t) => target = t,
                            Err(e) => {
                                eprintln!("{e}");
                                process::exit(2);
                            }
                        }
                    }
                    other => {
                        eprintln!("Unknown flag: {other}");
                        process::exit(2);
                    }
                }
                i += 1;
            }
            let (Some(ss), Some(cnt)) = (start_seed, count) else {
                eprintln!("Expected --start-seed <u64> and --count <u64>");
                process::exit(2);
            };
            let res = run_bench(ss, cnt, target);
            println!("{}", bench_to_json(&res));
        }
        "ui" => {
            if let Err(err) = ui::launch_ui() {
                eprintln!("UI error: {err}");
                process::exit(1);
            }
        }
        other => {
            eprintln!("Unknown subcommand: {other}");
            process::exit(2);
        }
    }
}
