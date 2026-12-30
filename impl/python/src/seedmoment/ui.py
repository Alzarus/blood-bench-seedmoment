"""Native desktop UI for SeedMoment using Python stdlib tkinter."""

from __future__ import annotations

import threading
import time
import tkinter as tk
from tkinter import ttk

from seedmoment.core import draw_all, run_bench

DEFAULT_TARGET = [7, 14, 23, 31, 42, 58]
UI_SEARCH_COUNT = 100_000


class SeedMomentApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("SeedMoment - Python (tkinter)")
        self.root.geometry("900x640")
        self.root.configure(bg="#111418")

        self.seed_var = tk.StringVar(value=str(int(time.time())))
        self.status_var = tk.StringVar(value="Pronto")
        self.bench_var = tk.StringVar(value="Nenhuma busca executada ainda.")
        self.searching = False

        self._build_layout()
        self.generate_from_input()

    def _build_layout(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#111418")
        style.configure("Card.TFrame", background="#1B212A", relief="flat")
        style.configure("Title.TLabel", background="#111418", foreground="#F2F5F8", font=("Segoe UI", 18, "bold"))
        style.configure("Sub.TLabel", background="#111418", foreground="#9AA7B8", font=("Segoe UI", 10))
        style.configure("CardTitle.TLabel", background="#1B212A", foreground="#7CC6FE", font=("Segoe UI", 11, "bold"))
        style.configure("CardBody.TLabel", background="#1B212A", foreground="#F2F5F8", font=("Consolas", 13, "bold"))
        style.configure("Bench.TLabel", background="#1B212A", foreground="#D6E2F0", font=("Consolas", 10))

        outer = ttk.Frame(self.root, padding=20)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="SeedMoment", style="Title.TLabel").pack(anchor="w")
        ttk.Label(outer, text="Linguagem: Python 3 | Toolkit: tkinter (stdlib)", style="Sub.TLabel").pack(anchor="w", pady=(0, 14))

        controls = ttk.Frame(outer)
        controls.pack(fill="x", pady=(0, 16))

        ttk.Label(controls, text="Seed (u64):", style="Sub.TLabel").pack(side="left", padx=(0, 8))
        seed_entry = ttk.Entry(controls, textvariable=self.seed_var, width=24, font=("Consolas", 11))
        seed_entry.pack(side="left", padx=(0, 8))
        ttk.Button(controls, text="Gerar", command=self.generate_from_input).pack(side="left", padx=(0, 8))
        ttk.Button(controls, text="Gerar com Agora (now)", command=self.generate_now).pack(side="left", padx=(0, 12))
        ttk.Label(controls, textvariable=self.status_var, style="Sub.TLabel").pack(side="left")

        grid = ttk.Frame(outer)
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        self.game_vars: dict[str, tk.StringVar] = {}
        titles = [
            ("mega_sena", "Mega-Sena (6 / 60)"),
            ("dupla_sena", "Dupla-Sena (6 / 50)"),
            ("dia_de_sorte", "Dia de Sorte (7 / 30 + Mes)"),
            ("loto_facil", "Lotofacil (15 / 25)"),
        ]
        for idx, (key, title) in enumerate(titles):
            card = ttk.Frame(grid, style="Card.TFrame", padding=14)
            card.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=6, pady=6)
            ttk.Label(card, text=title, style="CardTitle.TLabel").pack(anchor="w", pady=(0, 8))
            var = tk.StringVar(value="-")
            self.game_vars[key] = var
            ttk.Label(card, textvariable=var, style="CardBody.TLabel", wraplength=380, justify="left").pack(anchor="w")

        bench_card = ttk.Frame(outer, style="Card.TFrame", padding=14)
        bench_card.pack(fill="x", pady=(14, 0))
        top_row = ttk.Frame(bench_card, style="Card.TFrame")
        top_row.pack(fill="x", pady=(0, 8))
        ttk.Label(top_row, text="Busca Reversa (100.000 seeds | alvo: 7,14,23,31,42,58)", style="CardTitle.TLabel").pack(side="left")
        self.bench_btn = ttk.Button(top_row, text="Buscar 100.000 seeds", command=self.start_reverse_search)
        self.bench_btn.pack(side="right")
        ttk.Label(bench_card, textvariable=self.bench_var, style="Bench.TLabel", justify="left").pack(anchor="w")

    def _parse_seed(self) -> int:
        raw = self.seed_var.get().strip()
        try:
            val = int(raw)
            if val < 0:
                raise ValueError
            return val
        except ValueError:
            now_val = int(time.time())
            self.seed_var.set(str(now_val))
            return now_val

    def generate_now(self) -> None:
        self.seed_var.set(str(int(time.time())))
        self.generate_from_input()

    def generate_from_input(self) -> None:
        seed_val = self._parse_seed()
        res = draw_all(seed_val)
        self.game_vars["mega_sena"].set("  ".join(f"{n:02d}" for n in res["mega_sena"]))
        self.game_vars["dupla_sena"].set("  ".join(f"{n:02d}" for n in res["dupla_sena"]))
        dds = "  ".join(f"{n:02d}" for n in res["dia_de_sorte"])
        self.game_vars["dia_de_sorte"].set(f"{dds}\nMes da sorte: {res['lucky_month']}")
        lf = "  ".join(f"{n:02d}" for n in res["loto_facil"])
        self.game_vars["loto_facil"].set(lf)
        self.status_var.set(f"Seed ativa: {res['seed']}")

    def start_reverse_search(self) -> None:
        if self.searching:
            return
        self.searching = True
        self.bench_btn.configure(state="disabled")
        start_seed = self._parse_seed()
        self.bench_var.set("Executando busca reversa em thread separada...")

        def worker() -> None:
            result = run_bench(start_seed, UI_SEARCH_COUNT, DEFAULT_TARGET)
            self.root.after(0, lambda: self._on_bench_done(result))

        threading.Thread(target=worker, daemon=True).start()

    def _on_bench_done(self, result: dict) -> None:
        self.searching = False
        self.bench_btn.configure(state="normal")
        text = (
            f"Tempo: {result['elapsed_ms']:.2f} ms | Taxa: {result['seeds_per_sec']:,.1f} seeds/s\n"
            f"Quadras (>=4): {result['hits_4']} | Quinas (>=5): {result['hits_5']} | Senas (6): {result['hits_6']}\n"
            f"Melhor seed: {result['best_seed']} ({result['best_hits']} acertos) -> {result['best_draw']} | Checksum: {result['checksum']}"
        )
        self.bench_var.set(text)


def launch_ui() -> None:
    root = tk.Tk()
    SeedMomentApp(root)
    root.mainloop()
