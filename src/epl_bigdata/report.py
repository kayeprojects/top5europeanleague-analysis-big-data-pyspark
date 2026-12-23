"""Tahap 8: Sinkronisasi laporan lengkap, ringkasan, dan README Top-5 Liga Eropa."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from epl_bigdata.config import ProjectPaths


def _fmt_id(val: float, digits: int = 2) -> str:
    return f"{val:.{digits}f}".replace(".", ",")


def generate_reports(metrics: dict[str, Any], paths: ProjectPaths) -> list[Path]:
    """Generate synced academic report, concise summary, and README from executive_metrics.json."""
    paths.ensure_directories()

    ing = metrics["ingestion"]
    cln = metrics["cleaning"]
    bmk = metrics["benchmark"]
    k = metrics["analytics"]["kpis"]
    leagues = metrics["analytics"]["leagues"]
    clubs_5yr = [c for c in metrics["analytics"]["clubs"] if c["seasons"] == 5][:10]
    scores = metrics["analytics"]["scorelines"][:6]

    rl_csv = next(r for r in bmk["real"] if r["format"] == "CSV")
    rl_pq = next(r for r in bmk["real"] if r["format"] == "Parquet")
    rl_part = next(r for r in bmk["real"] if "League/Season" in r["format"])

    sc_csv = next(r for r in bmk["scaled"] if r["format"] == "CSV")
    sc_pq = next(r for r in bmk["scaled"] if r["format"] == "Parquet")
    sc_part = next(r for r in bmk["scaled"] if "League/Season" in r["format"])

    league_rows = "\n".join(
        f"| {l['League']} | {int(l['matches']):,} | {_fmt_id(l['avg_goals'])} | "
        f"{_fmt_id(l['home_win_share']*100, 1)}% | {_fmt_id(l['draw_share']*100, 1)}% | "
        f"{_fmt_id(l['away_win_share']*100, 1)}% | {_fmt_id(l['avg_shots'], 1)} | "
        f"{_fmt_id(l['shot_conversion']*100, 1)}% | {_fmt_id(l['avg_yellows'])} | {_fmt_id(l['btts_share']*100, 1)}% |"
        for l in leagues
    )

    club_rows = "\n".join(
        f"| {i+1} | {c['club']} | {c['League']} | {int(c['points'])} | {_fmt_id(c['ppg'])} | "
        f"{'+' if c['goal_diff'] >= 0 else ''}{int(c['goal_diff'])} | {_fmt_id(c['shot_conversion']*100, 1)}% | "
        f"{_fmt_id(c['home_ppg'])} | {_fmt_id(c['away_ppg'])} | +{_fmt_id(c['home_advantage_ppg_delta'])} |"
        for i, c in enumerate(clubs_5yr)
    )

    score_rows = "\n".join(
        f"| {s['scoreline']} | {int(s['matches']):,} | {_fmt_id(s['share']*100, 1)}% |"
        for s in scores
    )

    full_report = f"""# Laporan Akhir Proyek Analisis Big Data

## Analisis Deskriptif Top-5 Liga Eropa Era Pasca-COVID ({ing['season_span']}) dengan PySpark & Partitioned Parquet

> **Single Source of Truth** — Seluruh angka pada laporan ini dihasilkan otomatis dari `data/executive_metrics.json` menggunakan PySpark {metrics['metadata']['spark_version']} pada `{metrics['metadata']['generated_at']}`.

---

## 1. Ringkasan Eksekutif

Proyek ini membangun pipeline **Big Data Descriptive Analytics** end-to-end berbasis **Apache Spark (PySpark)** untuk menganalisis **{k['total_matches']:,} pertandingan historis** lintas **Top-5 Liga Eropa** (**Premier League, La Liga, Serie A, Bundesliga, Ligue 1**) selama **5 musim penuh pasca-COVID ({ing['season_span']})** yang mencakup **{k['total_clubs']} klub** dan **{k['total_goals']:,} gol**.

Keputusan desain utama:
1. **Bebas Distorsi COVID-19 (0% laga tanpa penonton):** Seluruh data dimulai dari `2021/22` hingga `2025/26` agar seluruh pertandingan berada pada kondisi stadion normal dan era VAR modern.
2. **Multi-Source Schema Harmonization:** Menggabungkan **{ing['total_source_files']} file CSV** dengan lebar skema yang berubah (`{ing['raw_col_width_min']} → {ing['raw_col_width_max']}` kolom, kolom `Referee` hanya ada di EPL, serta restrukturisasi Ligue 1 dari 20 ke 18 klub sejak `2023/24`) menjadi **{ing['harmonized_col_count']} kolom statistik seragam** dengan `0 NULL`.
3. **Storage & Query Optimization (Gold):** Benchmark **CSV vs Parquet (Snappy) vs Parquet Partitioned (`League/Season`)** pada `{bmk['columns_benchmarked']}` kolom di skala riil (`{bmk['real_rows']:,}` baris) dan simulasi `{bmk['scale_factor']}×` (`{bmk['scaled_rows']:,}` baris). Parquet memangkas ukuran penyimpanan hingga **{_fmt_id(sc_pq['size_reduction_vs_csv_pct'], 1)}%** dan partisi hierarkis `League/Season` mempercepat query filter selektif (`{bmk['filter_target']}`) hingga **{_fmt_id(sc_part['filter_speedup_vs_csv_pct'], 1)}%**.

---

## 2. Arsitektur Medallion & Audit Schema Drift

- **Sumber primer:** [Football-Data.co.uk](https://www.football-data.co.uk/) (`E0`, `SP1`, `I1`, `D1`, `F1` · musim `2122`–`2526`).
- **Jumlah pertandingan riil per liga:** Premier League (`{ing['league_row_counts']['Premier League']:,}`), La Liga (`{ing['league_row_counts']['La Liga']:,}`), Serie A (`{ing['league_row_counts']['Serie A']:,}`), Ligue 1 (`{ing['league_row_counts']['Ligue 1']:,}`), Bundesliga (`{ing['league_row_counts']['Bundesliga']:,}`).
- **Kolom terharmonisasi ({ing['harmonized_col_count']}):** `League`, `LeagueCode`, `Season`, `Date`, `HomeTeam`, `AwayTeam`, `FTHG`, `FTAG`, `FTR`, `HTHG`, `HTAG`, `HTR`, `HS`, `AS`, `HST`, `AST`, `HF`, `AF`, `HC`, `AC`, `HY`, `AY`, `HR`, `AR`.

---

## 3. Simulasi Data Kotor & Funnel Cleaning PySpark (Silver Layer)

Pada salinan terpisah (`data/euro5_dirty.csv`, `{cln['dirty_rows']:,}` baris), diinjeksi **5 kelas anomali**: `{cln['injected_duplicates']}` duplikat persis, `{cln['injected_whitespace_rows']}` spasi ekstra nama klub, `{cln['injected_invalid_dates']}` tanggal rusak (`INVALID_DATE`), `{cln['injected_null_rows']}` baris NULL skor/tembakan, dan `{cln['injected_negative_outliers']}` outlier negatif (`HS = -5`, `HY = -1`).

| Tahap Cleaning PySpark | Jumlah Baris | Selisih dari Input Kotor |
|---|---:|---:|
| 1. Input Kotor (`euro5_dirty.csv`) | {cln['dirty_rows']:,} | Baseline |
| 2. Setelah Trim & Deduplikasi | {cln['after_trim_and_dedup_rows']:,} | -{cln['dirty_rows'] - cln['after_trim_and_dedup_rows']:,} |
| 3. Setelah Multi-Format Date Parse | {cln['after_date_validation_rows']:,} | -{cln['dirty_rows'] - cln['after_date_validation_rows']:,} |
| 4. Setelah Filter NULL Skor & Tembakan | {cln['after_null_filter_rows']:,} | -{cln['dirty_rows'] - cln['after_null_filter_rows']:,} |
| 5. Final Silver Layer (Filter Outlier Negatif) | **{cln['final_clean_rows']:,}** | **-{cln['total_removed_rows']:,}** (`0 NULL`, `{cln['negative_outliers_after']}` outlier negatif) |

![Funnel Cleaning PySpark](charts/04_cleaning_audit_and_schema_drift.png)

---

## 4. Benchmark Storage: CSV vs Parquet vs Partitioned (`League/Season`)

Diukur lokal dengan 1× warm-up + median {bmk['benchmark_repeats']} run pada {bmk['columns_benchmarked']} kolom untuk **Full Multi-League Aggregation** dan **Selective Partition Pruning** (`{bmk['filter_target']}`, melewati 24 dari 25 partisi).

| Dataset | Format | Ukuran (MB) | Hemat Size | Full Agg (s) | Partition Pruning (s) | Pruning Speedup |
|---|---|---:|---:|---:|---:|---:|
| Riil ({bmk['real_rows']:,} baris) | CSV | {_fmt_id(rl_csv['size_MB'], 3)} | Baseline | {_fmt_id(rl_csv['median_query_seconds'], 3)} | {_fmt_id(rl_csv['filtered_query_seconds'], 3)} | Baseline |
| Riil ({bmk['real_rows']:,} baris) | Parquet (Snappy) | {_fmt_id(rl_pq['size_MB'], 3)} | **-{_fmt_id(rl_pq['size_reduction_vs_csv_pct'], 1)}%** | {_fmt_id(rl_pq['median_query_seconds'], 3)} | {_fmt_id(rl_pq['filtered_query_seconds'], 3)} | {_fmt_id(rl_pq['filter_speedup_vs_csv_pct'], 1)}% |
| Riil ({bmk['real_rows']:,} baris) | Parquet (League/Season) | {_fmt_id(rl_part['size_MB'], 3)} | -{_fmt_id(rl_part['size_reduction_vs_csv_pct'], 1)}% | {_fmt_id(rl_part['median_query_seconds'], 3)} | {_fmt_id(rl_part['filtered_query_seconds'], 3)} | {_fmt_id(rl_part['filter_speedup_vs_csv_pct'], 1)}% |
| Skala {bmk['scale_factor']}× ({bmk['scaled_rows']:,} baris) | CSV | {_fmt_id(sc_csv['size_MB'], 3)} | Baseline | {_fmt_id(sc_csv['median_query_seconds'], 3)} | {_fmt_id(sc_csv['filtered_query_seconds'], 3)} | Baseline |
| Skala {bmk['scale_factor']}× ({bmk['scaled_rows']:,} baris) | Parquet (Snappy) | {_fmt_id(sc_pq['size_MB'], 3)} | **-{_fmt_id(sc_pq['size_reduction_vs_csv_pct'], 1)}%** | {_fmt_id(sc_pq['median_query_seconds'], 3)} | {_fmt_id(sc_pq['filtered_query_seconds'], 3)} | +{_fmt_id(sc_pq['filter_speedup_vs_csv_pct'], 1)}% |
| Skala {bmk['scale_factor']}× ({bmk['scaled_rows']:,} baris) | Parquet (League/Season) | {_fmt_id(sc_part['size_MB'], 3)} | -{_fmt_id(sc_part['size_reduction_vs_csv_pct'], 1)}% | {_fmt_id(sc_part['median_query_seconds'], 3)} | {_fmt_id(sc_part['filtered_query_seconds'], 3)} | **+{_fmt_id(sc_part['filter_speedup_vs_csv_pct'], 1)}%** |

![Benchmark Storage](charts/05_storage_benchmark_league_season.png)

---

## 5. Temuan Deskriptif Lintas Top-5 Liga Eropa ({k['total_matches']:,} Laga Asli)

### 5.1 Profil Perbandingan 5 Liga Eropa

| Liga | Laga | Avg Gol | Home% | Draw% | Away% | Shots | Conv% | Kartu Kuning | BTTS% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{league_rows}

- **Liga paling produktif:** **{k['top_goal_league']}** ({_fmt_id(k['top_goal_league_avg'])} gol/laga), diikuti Premier League ({_fmt_id(k['epl_avg_goals'])}); paling ketat: **{k['lowest_goal_league']}** ({_fmt_id(k['lowest_goal_league_avg'])}).
- **Keunggulan kandang tertinggi:** **{k['top_home_league']}** ({_fmt_id(k['top_home_league_pct'], 1)}% menang kandang) dibanding rata-rata Eropa **{_fmt_id(k['overall_home_win_pct'], 1)}%**.
- **Efisiensi tembakan & disiplin:** Konversi tertinggi di **{k['top_conv_league']}** ({_fmt_id(k['top_conv_league_pct'], 1)}%); kartu kuning tertinggi di **{k['most_cards_league']}** ({_fmt_id(k['most_cards_league_avg'])}/laga) dan paling bersih di **{k['cleanest_league']}** ({_fmt_id(k['cleanest_league_avg'])}/laga).

![Profil Liga](charts/01_league_goals_and_home_advantage.png)
![Tren 5 Musim](charts/02_post_covid_5yr_trends.png)
![Profil Taktikal dan Disiplin](charts/03_tactical_and_discipline_profile.png)

### 5.2 Top 10 Klub Eropa Era Pasca-COVID (5 Musim Penuh, On-Pitch)

| # | Klub | Liga | Poin | PPG | GD | Conv% | Home PPG | Away PPG | Δ Kandang |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
{club_rows}

- Pemuncak PPG 5 musim penuh: **{k['top_ppg_club']}** ({k['top_ppg_league']}, **{_fmt_id(k['top_ppg_value'])} PPG**).
- *Home Fortress* terbesar (5 musim penuh): **{k['strongest_fortress_club']}** ({k['strongest_fortress_league']}, **+{_fmt_id(k['strongest_fortress_delta'])} PPG**).
- Tim tandang terbaik: **{k['best_away_club']}** ({k['best_away_league']}, **{_fmt_id(k['best_away_ppg'])} Away PPG**).

![Top Klub dan Home Fortress](charts/06_top_european_clubs_and_fortresses.png)

### 5.3 Distribusi Skor Akhir Paling Sering Muncul ({k['total_matches']:,} Laga)

| Skor (Kandang–Tandang) | Jumlah Laga | Proporsi |
|---|---:|---:|
{score_rows}

---

## 6. Batasan Metodologis

1. **Horizon 5 Musim (`2021/22–2025/26`):** Dirancang khusus untuk perbandingan lintas liga pasca-COVID tanpa bias stadion kosong, bukan klaim tren jangka panjang puluhan tahun.
2. **Pemisahan Ketat Real vs Sintetis:** Dataset skala {bmk['scale_factor']}× (`{bmk['scaled_rows']:,}` baris) hanya digunakan untuk uji format storage dan *partition pruning*, tidak pernah digunakan pada temuan sepak bola.
3. **Deskriptif & On-Pitch Only:** Tidak menguji sebab-akibat (xG/taktik) dan menghitung poin murni dari skor lapangan tanpa penalti administratif federasi.
"""

    concise_report = f"""# Laporan Ringkas Proyek Analisis Big Data

## Perbandingan Top-5 Liga Eropa Era Pasca-COVID ({ing['season_span']}) dengan PySpark & Parquet

### Ringkasan
Proyek ini menganalisis **{k['total_matches']:,} pertandingan historis** lintas **5 liga top Eropa** (`Premier League`, `La Liga`, `Serie A`, `Bundesliga`, `Ligue 1`) selama **5 musim pasca-COVID ({ing['season_span']})** — bebas bias stadion kosong 2020/21 — menggunakan **{ing['harmonized_col_count']} kolom statistik terharmonisasi** dari 25 file CSV dengan *schema drift* nyata (`{ing['raw_col_width_min']} → {ing['raw_col_width_max']}` kolom).

### Temuan Utama ({k['total_matches']:,} Laga Asli)
- **Produktivitas gol:** Tertinggi **{k['top_goal_league']}** ({_fmt_id(k['top_goal_league_avg'])} gol/laga) & Premier League ({_fmt_id(k['epl_avg_goals'])}); terendah **{k['lowest_goal_league']}** ({_fmt_id(k['lowest_goal_league_avg'])}). Rata-rata Eropa: **{_fmt_id(k['overall_avg_goals'])} gol/laga**.
- **Keunggulan kandang:** Rata-rata Eropa **{_fmt_id(k['overall_home_win_pct'], 1)}%** Menang Kandang · **{_fmt_id(k['overall_draw_pct'], 1)}%** Seri · **{_fmt_id(k['overall_away_win_pct'], 1)}%** Menang Tandang. Tertinggi: **{k['top_home_league']}** ({_fmt_id(k['top_home_league_pct'], 1)}%).
- **Taktikal & Disiplin:** Konversi gol tertinggi di **{k['top_conv_league']}** ({_fmt_id(k['top_conv_league_pct'], 1)}%); kartu kuning terbanyak di **{k['most_cards_league']}** ({_fmt_id(k['most_cards_league_avg'])}/laga) vs terbersih **{k['cleanest_league']}** ({_fmt_id(k['cleanest_league_avg'])}/laga).
- **Klub & Home Fortress:** Pemuncak PPG 5 musim: **{k['top_ppg_club']}** ({k['top_ppg_league']}, {_fmt_id(k['top_ppg_value'])} PPG); *Home Fortress* terbesar: **{k['strongest_fortress_club']}** (+{_fmt_id(k['strongest_fortress_delta'])} PPG).

### Data Cleaning & Storage Benchmark (PySpark {metrics['metadata']['spark_version']})
- **Silver Cleaning:** `{cln['dirty_rows']:,}` baris kotor (5 kelas anomali termasuk outlier negatif) → **`{cln['final_clean_rows']:,}` baris bersih** (`0 NULL`, `0` outlier negatif).
- **Storage Benchmark ({bmk['scale_factor']}× = {bmk['scaled_rows']:,} baris × {bmk['columns_benchmarked']} kolom):**
  - `CSV`: **{_fmt_id(sc_csv['size_MB'], 2)} MB** · Full Agg {_fmt_id(sc_csv['median_query_seconds'], 2)}s · Filter {_fmt_id(sc_csv['filtered_query_seconds'], 2)}s
  - `Parquet (Snappy)`: **{_fmt_id(sc_pq['size_MB'], 2)} MB (-{_fmt_id(sc_pq['size_reduction_vs_csv_pct'], 1)}%)** · Full Agg {_fmt_id(sc_pq['median_query_seconds'], 2)}s
  - `Parquet (League/Season)`: **{_fmt_id(sc_part['size_MB'], 2)} MB (-{_fmt_id(sc_part['size_reduction_vs_csv_pct'], 1)}%)** · Partition Pruning **{_fmt_id(sc_part['filtered_query_seconds'], 2)}s (+{_fmt_id(sc_part['filter_speedup_vs_csv_pct'], 1)}% lebih cepat)**

Lihat deliverable lengkap di `outputs/EPL_Big_Data_Presentation_Final.pptx`, `outputs/EPL_Analytics_Dashboard.html`, dan `outputs/Laporan_Proyek_ABD_EPL.md`.
"""

    readme_md = f"""# Analisis Big Data Top-5 Liga Eropa ({ing['season_span']} · Pasca-COVID)

Pipeline **PySpark Big Data** end-to-end untuk menganalisis **{k['total_matches']:,} pertandingan terverifikasi pasca-COVID** lintas **Top-5 Liga Eropa** (**Premier League, La Liga, Serie A, Bundesliga, Ligue 1**) pada periode **{ing['season_span']}** (bebas distorsi stadion kosong akibat pandemi), dengan harmonisasi **25 file CSV yang mengalami *schema drift* (`{ing['raw_col_width_min']}–{ing['raw_col_width_max']}` kolom)** menjadi **{ing['harmonized_col_count']} atribut statistik bersih**.

## Mulai Cepat (Windows)

Menjalankan bootstrap otomatis untuk Java 17 (`runtime/jdk`), Hadoop 3.3.5 (`runtime/hadoop`), dan PySpark tanpa perlu mengatur *environment variable* secara manual:

```powershell
.\\run.ps1
```

Atau jalankan langsung dengan Python:

```powershell
python -u pipeline.py
```

Verifikasi integritas data dan seluruh kontrak pengujian:

```powershell
python -m pytest tests/ -v
```

## Keluaran & Artefak Proyek

| Komponen | Lokasi | Fungsi |
|---|---|---|
| **Dashboard Interaktif Offline** | `outputs/EPL_Analytics_Dashboard.html` | Dashboard HTML5 offline (filter liga, pencarian klub, tab `1`–`5`, mode presentasi `P`) |
| **Grafik Resolusi Tinggi (300 DPI)** | `outputs/charts/*.png` | 6 grafik visualisasi PNG hasil agregasi analitik |
| **Notebook Interaktif** | `notebooks/EPL_home_advantage_pipeline.ipynb` | Notebook eksekusi bertahap mulai dari ingesti hingga analitik deskriptif |
| **Dataset & Ringkasan Metrik** | `data/euro5_original.csv`, `data/executive_metrics.json`, `data/*.csv` | Dataset terharmonisasi, audit *schema drift*, hasil benchmark storage, dan ringkasan statistik |

> Catatan: Folder `outputs/` diabaikan oleh `.gitignore` dan dibuat secara lokal saat menjalankan `pipeline.py`.

Sumber data: [Football-Data.co.uk](https://www.football-data.co.uk/). Hanya untuk keperluan tugas akademik.
"""

    full_path = paths.outputs_dir / "Laporan_Proyek_ABD_EPL.md"
    concise_path = paths.root / "laporan_ringkas.md"
    readme_path = paths.root / "README.md"

    full_path.write_text(full_report.strip() + "\n", encoding="utf-8")
    concise_path.write_text(concise_report.strip() + "\n", encoding="utf-8")
    readme_path.write_text(readme_md.strip() + "\n", encoding="utf-8")
    return [full_path, concise_path, readme_path]
