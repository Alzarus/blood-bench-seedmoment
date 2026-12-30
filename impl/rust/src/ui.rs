use iced::widget::{button, column, container, row, text, text_input};
use iced::{Color, Element, Length, Size, Task, Theme};
use seedmoment_rust::core::{BenchResult, DrawResult, draw_all, run_bench};
use std::time::{SystemTime, UNIX_EPOCH};

const DEFAULT_TARGET: [u8; 6] = [7, 14, 23, 31, 42, 58];
const UI_SEARCH_COUNT: u64 = 100_000;

fn now_unix_secs() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
}

#[derive(Debug, Clone)]
enum Message {
    SeedChanged(String),
    GenerateManual,
    GenerateNow,
    StartBench,
    BenchDone(BenchResult),
}

struct SeedMomentUi {
    seed_input: String,
    draw: DrawResult,
    searching: bool,
    bench_summary: String,
}

impl Default for SeedMomentUi {
    fn default() -> Self {
        let now = now_unix_secs();
        Self {
            seed_input: now.to_string(),
            draw: draw_all(now),
            searching: false,
            bench_summary: String::from("Nenhuma busca executada ainda."),
        }
    }
}

fn fmt_nums(nums: &[u8]) -> String {
    nums.iter()
        .map(|n| format!("{n:02}"))
        .collect::<Vec<_>>()
        .join("  ")
}

impl SeedMomentUi {
    fn parse_seed(&mut self) -> u64 {
        match self.seed_input.trim().parse::<u64>() {
            Ok(v) => v,
            Err(_) => {
                let now = now_unix_secs();
                self.seed_input = now.to_string();
                now
            }
        }
    }

    fn update(&mut self, message: Message) -> Task<Message> {
        match message {
            Message::SeedChanged(val) => {
                self.seed_input = val;
                Task::none()
            }
            Message::GenerateManual => {
                let seed = self.parse_seed();
                self.draw = draw_all(seed);
                Task::none()
            }
            Message::GenerateNow => {
                let now = now_unix_secs();
                self.seed_input = now.to_string();
                self.draw = draw_all(now);
                Task::none()
            }
            Message::StartBench => {
                if self.searching {
                    return Task::none();
                }
                self.searching = true;
                let start_seed = self.parse_seed();
                self.bench_summary = String::from("Executando busca reversa em thread separada...");
                Task::perform(
                    async move {
                        std::thread::spawn(move || {
                            run_bench(start_seed, UI_SEARCH_COUNT, DEFAULT_TARGET)
                        })
                        .join()
                        .expect("bench worker panicked")
                    },
                    Message::BenchDone,
                )
            }
            Message::BenchDone(res) => {
                self.searching = false;
                self.bench_summary = format!(
                    "Tempo: {:.2} ms | Taxa: {:.0} seeds/s\nQuadras (>=4): {} | Quinas (>=5): {} | Senas (6): {}\nMelhor seed: {} ({} acertos) -> {} | Checksum: {:016x}",
                    res.elapsed_ms,
                    res.seeds_per_sec,
                    res.hits_4,
                    res.hits_5,
                    res.hits_6,
                    res.best_seed,
                    res.best_hits,
                    fmt_nums(&res.best_draw),
                    res.checksum,
                );
                Task::none()
            }
        }
    }

    fn card<'a>(title: &'a str, body: String) -> Element<'a, Message> {
        container(
            column![
                text(title).size(15).color(Color::from_rgb(0.48, 0.78, 1.0)),
                text(body).size(18),
            ]
            .spacing(8),
        )
        .padding(14)
        .width(Length::Fill)
        .style(container::rounded_box)
        .into()
    }

    fn view(&self) -> Element<'_, Message> {
        let header = column![
            text("SeedMoment").size(28),
            text("Linguagem: Rust | Toolkit: iced 0.14 (GPU wgpu, arquitetura Elm)").size(13),
        ]
        .spacing(4);

        let controls = row![
            text("Seed (u64):").size(14),
            text_input("Seed numerica", &self.seed_input)
                .on_input(Message::SeedChanged)
                .width(220),
            button("Gerar").on_press(Message::GenerateManual),
            button("Gerar com Agora (now)").on_press(Message::GenerateNow),
            text(format!("Seed ativa: {}", self.draw.seed)).size(13),
        ]
        .spacing(10)
        .align_y(iced::Alignment::Center);

        let row1 = row![
            Self::card("Mega-Sena (6 / 60)", fmt_nums(&self.draw.mega_sena)),
            Self::card("Dupla-Sena (6 / 50)", fmt_nums(&self.draw.dupla_sena)),
        ]
        .spacing(12);

        let dds_body = format!(
            "{}\nMes da sorte: {}",
            fmt_nums(&self.draw.dia_de_sorte),
            self.draw.lucky_month
        );
        let row2 = row![
            Self::card("Dia de Sorte (7 / 30 + Mes)", dds_body),
            Self::card("Lotofacil (15 / 25)", fmt_nums(&self.draw.loto_facil)),
        ]
        .spacing(12);

        let bench_btn = button(if self.searching {
            "Buscando..."
        } else {
            "Buscar 100.000 seeds"
        })
        .on_press_maybe(if self.searching {
            None
        } else {
            Some(Message::StartBench)
        });

        let bench_card = container(
            column![
                row![
                    text("Busca Reversa (100.000 seeds | alvo: 7,14,23,31,42,58)")
                        .size(15)
                        .color(Color::from_rgb(0.48, 0.78, 1.0))
                        .width(Length::Fill),
                    bench_btn,
                ]
                .align_y(iced::Alignment::Center),
                text(&self.bench_summary).size(14),
            ]
            .spacing(10),
        )
        .padding(14)
        .width(Length::Fill)
        .style(container::rounded_box);

        container(
            column![header, controls, row1, row2, bench_card]
                .spacing(16)
                .padding(20),
        )
        .width(Length::Fill)
        .height(Length::Fill)
        .into()
    }
}

pub fn launch_ui() -> iced::Result {
    iced::application(SeedMomentUi::default, SeedMomentUi::update, SeedMomentUi::view)
        .title("SeedMoment - Rust (iced 0.14)")
        .theme(Theme::Dark)
        .window_size(Size::new(920.0, 640.0))
        .run()
}
