use seedmoment_rust::core::{draw_all, run_bench};
use serde_json::Value;
use std::fs;
use std::path::PathBuf;

fn load_golden() -> Value {
    let mut path = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
    path.pop();
    path.pop();
    path.push("spec");
    path.push("golden.json");
    let raw = fs::read_to_string(&path).expect("failed to read spec/golden.json");
    serde_json::from_str(&raw).expect("invalid golden.json")
}

#[test]
fn draw_all_matches_golden_oracle() {
    let golden = load_golden();
    let draws = golden["draws"].as_array().expect("draws array");
    assert_eq!(draws.len(), 46);

    for item in draws {
        let seed = item["seed"].as_u64().expect("seed u64");
        let actual = draw_all(seed);

        let exp_mega: Vec<u8> = item["mega_sena"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| v.as_u64().unwrap() as u8)
            .collect();
        let exp_dupla: Vec<u8> = item["dupla_sena"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| v.as_u64().unwrap() as u8)
            .collect();
        let exp_dds: Vec<u8> = item["dia_de_sorte"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| v.as_u64().unwrap() as u8)
            .collect();
        let exp_lf: Vec<u8> = item["loto_facil"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| v.as_u64().unwrap() as u8)
            .collect();
        let exp_month = item["lucky_month"].as_str().unwrap();

        assert_eq!(actual.seed, seed);
        assert_eq!(actual.mega_sena.as_slice(), exp_mega.as_slice());
        assert_eq!(actual.dupla_sena.as_slice(), exp_dupla.as_slice());
        assert_eq!(actual.dia_de_sorte.as_slice(), exp_dds.as_slice());
        assert_eq!(actual.lucky_month, exp_month);
        assert_eq!(actual.loto_facil.as_slice(), exp_lf.as_slice());
    }
}

#[test]
fn bench_matches_golden_oracle() {
    let golden = load_golden();
    let cases = golden["bench_cases"].as_array().expect("bench_cases array");
    for case in cases {
        let start_seed = case["start_seed"].as_u64().unwrap();
        let count = case["count"].as_u64().unwrap();
        let target_vec: Vec<u8> = case["target"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| v.as_u64().unwrap() as u8)
            .collect();
        let target: [u8; 6] = target_vec.try_into().unwrap();

        let actual = run_bench(start_seed, count, target);
        assert_eq!(actual.hits_4, case["hits_4"].as_u64().unwrap());
        assert_eq!(actual.hits_5, case["hits_5"].as_u64().unwrap());
        assert_eq!(actual.hits_6, case["hits_6"].as_u64().unwrap());
        assert_eq!(actual.best_hits, case["best_hits"].as_u64().unwrap() as u8);
        assert_eq!(actual.best_seed, case["best_seed"].as_u64().unwrap());

        let exp_best: Vec<u8> = case["best_draw"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| v.as_u64().unwrap() as u8)
            .collect();
        assert_eq!(actual.best_draw.as_slice(), exp_best.as_slice());
        assert_eq!(format!("{:016x}", actual.checksum), case["checksum"].as_str().unwrap());
    }
}
