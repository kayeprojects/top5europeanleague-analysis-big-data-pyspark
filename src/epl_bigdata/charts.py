"""Tahap 6: Pembuatan grafik 300 DPI untuk Top-5 Liga Eropa (2021/22–2025/26)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

from epl_bigdata.config import EDITORIAL_PALETTE as P, LEAGUE_COLORS, ProjectPaths


def _apply_editorial_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": P["surface"],
            "axes.facecolor": P["surface"],
            "axes.edgecolor": P["border"],
            "axes.linewidth": 0.9,
            "axes.grid": True,
            "grid.color": "#E2E8F0",
            "grid.linestyle": "-",
            "grid.linewidth": 0.65,
            "grid.alpha": 0.85,
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
            "text.color": P["navy"],
            "axes.labelcolor": P["navy_soft"],
            "xtick.color": P["slate"],
            "ytick.color": P["slate"],
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )


def generate_all_charts(metrics: dict[str, Any], paths: ProjectPaths) -> list[Path]:
    """Generate 6 high-DPI editorial charts in outputs/charts/."""
    _apply_editorial_style()
    paths.ensure_directories()

    leagues = pd.DataFrame(metrics["analytics"]["leagues"])
    ls = pd.DataFrame(metrics["analytics"]["league_seasons"])
    clubs = pd.DataFrame(metrics["analytics"]["clubs"])
    cleaning = metrics["cleaning"]
    bench_scaled = pd.DataFrame(metrics["benchmark"]["scaled"])
    scale_factor = metrics["benchmark"]["scale_factor"]
    scaled_rows = metrics["benchmark"]["scaled_rows"]

    created: list[Path] = []

    # ------------------------------------------------------------------
    # Chart 1: Cross-League Goal Productivity & Home/Draw/Away Profile
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.0), dpi=300, gridspec_kw={"width_ratios": [1, 1.15]})
    y = np.arange(len(leagues))
    bar_cols = [LEAGUE_COLORS.get(lg, P["navy"]) for lg in leagues["League"]]
    bars = ax1.barh(y, leagues["avg_goals"], color=bar_cols, height=0.58, zorder=3)
    ax1.set_yticks(y)
    ax1.set_yticklabels(leagues["League"], fontsize=10, fontweight="semibold")
    ax1.invert_yaxis()
    ax1.set_xlim(0, float(leagues["avg_goals"].max()) * 1.24)
    ax1.set_xlabel("Rata-rata Gol per Pertandingan", fontsize=9.5, fontweight="semibold")
    ax1.set_title("Produktivitas Gol Top-5 Liga (2021/22–2025/26)", fontsize=11.5, fontweight="bold", loc="left", pad=10)
    for bar, (_, row) in zip(bars, leagues.iterrows(), strict=True):
        ax1.text(
            row["avg_goals"] + 0.05,
            bar.get_y() + bar.get_height() / 2,
            f"{row['avg_goals']:.2f} ({int(row['matches']):,} laga)",
            va="center",
            fontsize=8.8,
            fontweight="bold",
        )

    # Stacked horizontal outcome share
    h_pct = leagues["home_win_share"] * 100
    d_pct = leagues["draw_share"] * 100
    a_pct = leagues["away_win_share"] * 100
    ax2.barh(y, h_pct, color=P["emerald"], height=0.58, label="Menang Kandang", zorder=3)
    ax2.barh(y, d_pct, left=h_pct, color=P["slate_light"], height=0.58, label="Seri", zorder=3)
    ax2.barh(y, a_pct, left=h_pct + d_pct, color=P["crimson"], height=0.58, label="Menang Tandang", zorder=3)
    for i in range(len(leagues)):
        ax2.text(h_pct.iloc[i] / 2, i, f"{h_pct.iloc[i]:.1f}%", ha="center", va="center", color="#FFF", fontsize=8.8, fontweight="bold")
        ax2.text(h_pct.iloc[i] + d_pct.iloc[i] / 2, i, f"{d_pct.iloc[i]:.1f}%", ha="center", va="center", color=P["navy"], fontsize=8.5, fontweight="semibold")
        ax2.text(h_pct.iloc[i] + d_pct.iloc[i] + a_pct.iloc[i] / 2, i, f"{a_pct.iloc[i]:.1f}%", ha="center", va="center", color="#FFF", fontsize=8.8, fontweight="bold")
    ax2.set_yticks(y)
    ax2.set_yticklabels(["" for _ in y])
    ax2.invert_yaxis()
    ax2.set_xlim(0, 100)
    ax2.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax2.set_xlabel("Proporsi Hasil Pertandingan (%)", fontsize=9.5, fontweight="semibold")
    ax2.set_title("Keunggulan Kandang Lintas Liga (Era Pasca-COVID)", fontsize=11.5, fontweight="bold", loc="left", pad=10)
    ax2.legend(frameon=True, facecolor=P["surface"], edgecolor=P["border"], loc="lower center", bbox_to_anchor=(0.5, -0.24), ncol=3, fontsize=8.8)

    fig.tight_layout()
    c1 = paths.charts_dir / "01_league_goals_and_home_advantage.png"
    fig.savefig(c1, dpi=300, bbox_inches="tight")
    plt.close(fig)
    created.append(c1)

    # ------------------------------------------------------------------
    # Chart 2: 5-Season Post-COVID Trends across Top-5 Leagues
    # ------------------------------------------------------------------
    season_list = sorted(ls["Season"].unique().tolist())
    x = np.arange(len(season_list))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.0), dpi=300)

    for lg in leagues["League"].tolist():
        sub = ls[ls["League"] == lg].set_index("Season").reindex(season_list)
        col = LEAGUE_COLORS.get(lg, P["navy"])
        lw = 2.8 if lg == "Premier League" else 2.0
        ax1.plot(x, sub["avg_goals"], marker="o", ms=5.5, lw=lw, color=col, label=lg)
        ax2.plot(x, sub["home_win_share"] * 100, marker="s", ms=5.0, lw=lw, color=col, label=lg)

    ax1.set_xticks(x)
    ax1.set_xticklabels(season_list, fontsize=9)
    ax1.set_ylabel("Rata-rata Gol / Laga", fontsize=9.5, fontweight="semibold")
    ax1.set_title("Dinamika Gol 5 Musim Pasca-COVID", fontsize=11.5, fontweight="bold", loc="left", pad=10)
    ax1.set_ylim(2.3, 3.45)

    ax2.set_xticks(x)
    ax2.set_xticklabels(season_list, fontsize=9)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax2.set_ylabel("Menang Kandang (%)", fontsize=9.5, fontweight="semibold")
    ax2.set_title("Dinamika Kemenangan Kandang (2021/22–2025/26)", fontsize=11.5, fontweight="bold", loc="left", pad=10)
    ax2.set_ylim(36, 52)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, frameon=True, facecolor=P["surface"], edgecolor=P["border"], fontsize=9, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    c2 = paths.charts_dir / "02_post_covid_5yr_trends.png"
    fig.savefig(c2, dpi=300, bbox_inches="tight")
    plt.close(fig)
    created.append(c2)

    # ------------------------------------------------------------------
    # Chart 3: Tactical Efficiency (Shots vs Conversion) & Discipline
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.0), dpi=300)
    for _, row in leagues.iterrows():
        col = LEAGUE_COLORS.get(row["League"], P["navy"])
        ax1.scatter(
            row["avg_shots"],
            row["shot_conversion"] * 100,
            s=row["avg_goals"] * 110,
            color=col,
            alpha=0.9,
            edgecolors="#FFFFFF",
            linewidth=1.5,
            zorder=4,
        )
        offset_y = 0.22 if row["League"] != "Ligue 1" else -0.34
        ax1.text(
            row["avg_shots"],
            row["shot_conversion"] * 100 + offset_y,
            f"{row['League']}\n({row['avg_goals']:.2f} gol)",
            ha="center",
            fontsize=8.8,
            fontweight="bold",
            color=P["navy"],
        )
    ax1.set_xlabel("Rata-rata Total Tembakan / Laga (HS + AS)", fontsize=9.5, fontweight="semibold")
    ax1.set_ylabel("Konversi Gol per Tembakan (%)", fontsize=9.5, fontweight="semibold")
    ax1.set_title("Volume Tembakan vs Efisiensi Penyelesaian", fontsize=11.5, fontweight="bold", loc="left", pad=10)
    ax1.set_xlim(float(leagues["avg_shots"].min()) - 1.2, float(leagues["avg_shots"].max()) + 1.2)
    ax1.set_ylim(float(leagues["shot_conversion"].min()) * 100 - 0.7, float(leagues["shot_conversion"].max()) * 100 + 0.85)

    # Right: Yellow cards & Fouls
    lg_disc = leagues.sort_values("avg_yellows", ascending=False).reset_index(drop=True)
    yd = np.arange(len(lg_disc))
    dbars = ax2.barh(yd, lg_disc["avg_yellows"], color=[LEAGUE_COLORS.get(l, P["navy"]) for l in lg_disc["League"]], height=0.55, zorder=3)
    ax2.set_yticks(yd)
    ax2.set_yticklabels(lg_disc["League"], fontsize=9.5, fontweight="semibold")
    ax2.invert_yaxis()
    ax2.set_xlim(0, float(lg_disc["avg_yellows"].max()) * 1.32)
    ax2.set_xlabel("Rata-rata Kartu Kuning per Pertandingan", fontsize=9.5, fontweight="semibold")
    ax2.set_title("Intensitas Disiplin: Kartu Kuning & Pelanggaran", fontsize=11.5, fontweight="bold", loc="left", pad=10)
    for bar, (_, row) in zip(dbars, lg_disc.iterrows(), strict=True):
        ax2.text(
            row["avg_yellows"] + 0.08,
            bar.get_y() + bar.get_height() / 2,
            f"{row['avg_yellows']:.2f} KK · {row['avg_fouls']:.1f} foul",
            va="center",
            fontsize=8.6,
            fontweight="bold",
        )

    fig.tight_layout()
    c3 = paths.charts_dir / "03_tactical_and_discipline_profile.png"
    fig.savefig(c3, dpi=300, bbox_inches="tight")
    plt.close(fig)
    created.append(c3)

    # ------------------------------------------------------------------
    # Chart 4: PySpark Data Cleaning Audit Funnel (5 Anomaly Classes)
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.9), dpi=300, gridspec_kw={"width_ratios": [1.3, 1]})
    stages = ["Input Kotor", "Trim &\nDedup", "Valid\nTanggal", "Filter\nNULL", "Silver\nBersih"]
    counts = [
        cleaning["dirty_rows"],
        cleaning["after_trim_and_dedup_rows"],
        cleaning["after_date_validation_rows"],
        cleaning["after_null_filter_rows"],
        cleaning["final_clean_rows"],
    ]
    fcols = [P["crimson"], P["amber"], P["cyan"], P["navy_soft"], P["emerald"]]
    fbars = ax1.bar(stages, counts, color=fcols, width=0.58, zorder=3)
    ax1.set_ylim(min(counts) - 350, max(counts) + 180)
    ax1.set_ylabel("Jumlah Baris", fontsize=9.5, fontweight="semibold")
    ax1.set_title("Funnel Pembersihan Data PySpark (5 Tahap)", fontsize=11.5, fontweight="bold", loc="left", pad=10)
    for bar, val in zip(fbars, counts, strict=True):
        ax1.text(bar.get_x() + bar.get_width() / 2, val + 18, f"{val:,}", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    anom_labels = ["Duplikat Persis", "Spasi Nama Klub", "NULL Skor/Shot", "Outlier Negatif", "Tanggal Invalid"]
    anom_vals = [
        cleaning["injected_duplicates"],
        cleaning["injected_whitespace_rows"],
        cleaning["injected_null_rows"],
        cleaning["injected_negative_outliers"],
        cleaning["injected_invalid_dates"],
    ]
    ya = np.arange(len(anom_labels))
    abars = ax2.barh(ya, anom_vals, color=P["navy"], height=0.56, zorder=3)
    ax2.set_yticks(ya)
    ax2.set_yticklabels(anom_labels, fontsize=9.5)
    ax2.invert_yaxis()
    ax2.set_xlim(0, max(anom_vals) * 1.24)
    ax2.set_xlabel("Jumlah Anomali Terdeteksi & Ditangani", fontsize=9.5, fontweight="semibold")
    ax2.set_title("Breakdown 5 Kelas Anomali Simulasi", fontsize=11.5, fontweight="bold", loc="left", pad=10)
    for bar, val in zip(abars, anom_vals, strict=True):
        ax2.text(val + 4, bar.get_y() + bar.get_height() / 2, f"{val:,}", va="center", fontsize=9.2, fontweight="bold")

    fig.tight_layout()
    c4 = paths.charts_dir / "04_cleaning_audit_and_schema_drift.png"
    fig.savefig(c4, dpi=300, bbox_inches="tight")
    plt.close(fig)
    created.append(c4)

    # ------------------------------------------------------------------
    # Chart 5: Storage Benchmark (CSV vs Parquet vs Partitioned League/Season)
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.0), dpi=300)
    short_fmts = ["CSV", "Parquet\n(Snappy)", "Parquet\n(League/Season)"]
    bx = np.arange(len(bench_scaled))
    b1 = ax1.bar(bx, bench_scaled["size_MB"], color=[P["crimson"], P["emerald"], P["navy"]], width=0.55, zorder=3)
    ax1.set_xticks(bx)
    ax1.set_xticklabels(short_fmts, fontsize=9.5)
    ax1.set_ylabel("Ukuran Penyimpanan (MB)", fontsize=9.5, fontweight="semibold")
    ax1.set_title(
        f"Ukuran Storage — Skala {scale_factor}× ({scaled_rows:,} baris × {metrics['benchmark']['columns_benchmarked']} kolom)",
        fontsize=11.2,
        fontweight="bold",
        loc="left",
        pad=10,
    )
    ax1.set_ylim(0, float(bench_scaled["size_MB"].max()) * 1.22)
    for bar, (_, row) in zip(b1, bench_scaled.iterrows(), strict=True):
        sav = row["size_reduction_vs_csv_pct"]
        lbl = f"{row['size_MB']:.2f} MB" if sav == 0 else f"{row['size_MB']:.2f} MB\n(-{sav:.1f}%)"
        ax1.text(bar.get_x() + bar.get_width() / 2, row["size_MB"] + 0.35, lbl, ha="center", va="bottom", fontsize=9, fontweight="bold")

    w = 0.34
    q1 = ax2.bar(bx - w / 2, bench_scaled["median_query_seconds"], width=w, color=P["navy"], label="Full Multi-League Agg", zorder=3)
    q2 = ax2.bar(bx + w / 2, bench_scaled["filtered_query_seconds"], width=w, color=P["emerald"], label="EPL 25/26 Partition Pruning", zorder=3)
    ax2.set_xticks(bx)
    ax2.set_xticklabels(short_fmts, fontsize=9.5)
    ax2.set_ylabel("Median Waktu Query (detik)", fontsize=9.5, fontweight="semibold")
    ax2.set_title(
        f"Latensi Query PySpark (Median {metrics['benchmark']['benchmark_repeats']}× Run)",
        fontsize=11.2,
        fontweight="bold",
        loc="left",
        pad=10,
    )
    max_q = max(float(bench_scaled["median_query_seconds"].max()), float(bench_scaled["filtered_query_seconds"].max()))
    ax2.set_ylim(0, max_q * 1.26)
    for bar in list(q1) + list(q2):
        val = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, val + 0.02, f"{val:.2f}s", ha="center", va="bottom", fontsize=8.6, fontweight="bold")
    ax2.legend(frameon=True, facecolor=P["surface"], edgecolor=P["border"], loc="upper right", fontsize=8.8)

    fig.tight_layout()
    c5 = paths.charts_dir / "05_storage_benchmark_league_season.png"
    fig.savefig(c5, dpi=300, bbox_inches="tight")
    plt.close(fig)
    created.append(c5)

    # ------------------------------------------------------------------
    # Chart 6: Top 12 European Clubs (5-Season PPG) & Home Fortresses
    # ------------------------------------------------------------------
    ever5 = clubs[clubs["seasons"] == 5].copy()
    top12 = ever5.sort_values(["ppg", "goal_diff"], ascending=False).head(12)
    fort12 = ever5.sort_values("home_advantage_ppg_delta", ascending=False).head(12)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.6), dpi=300, gridspec_kw={"width_ratios": [1.08, 1.12]})
    y12 = np.arange(len(top12))
    c_bars = [LEAGUE_COLORS.get(lg, P["navy"]) for lg in top12["League"]]
    bars_ppg = ax1.barh(y12, top12["ppg"], color=c_bars, height=0.62, zorder=3)
    ax1.set_yticks(y12)
    ax1.set_yticklabels([f"{r['club']}" for _, r in top12.iterrows()], fontsize=9.2, fontweight="semibold")
    ax1.invert_yaxis()
    ax1.set_xlim(0, float(top12["ppg"].max()) * 1.28)
    ax1.set_xlabel("Rata-rata Poin per Pertandingan (PPG · 5 Musim)", fontsize=9.5, fontweight="semibold")
    ax1.set_title("Top 12 Klub Top-5 Liga Eropa (2021/22–2025/26)", fontsize=11.3, fontweight="bold", loc="left", pad=10)
    lg_short = {
        "Premier League": "EPL",
        "La Liga": "LAL",
        "Serie A": "SER",
        "Bundesliga": "BUN",
        "Ligue 1": "LIG",
    }
    for bar, (_, row) in zip(bars_ppg, top12.iterrows(), strict=True):
        code = lg_short.get(row["League"], row["League"][:3].upper())
        ax1.text(row["ppg"] + 0.03, bar.get_y() + bar.get_height() / 2, f"{row['ppg']:.2f} ({code})", va="center", fontsize=8.4, fontweight="bold")

    yf = np.arange(len(fort12))
    ax2.hlines(yf, fort12["away_ppg"], fort12["home_ppg"], color=P["slate_light"], linewidth=2.6, zorder=2)
    ax2.scatter(fort12["away_ppg"], yf, color=P["crimson"], s=62, label="Away PPG", zorder=4)
    ax2.scatter(fort12["home_ppg"], yf, color=P["emerald"], s=62, label="Home PPG", zorder=4)
    for idx_row, (_, row) in enumerate(fort12.iterrows()):
        ax2.text(row["home_ppg"] + 0.04, idx_row, f"+{row['home_advantage_ppg_delta']:.2f}", va="center", fontsize=8.3, fontweight="bold", color=P["navy"])
    ax2.set_yticks(yf)
    ax2.set_yticklabels([f"{r['club']}" for _, r in fort12.iterrows()], fontsize=9.2, fontweight="semibold")
    ax2.invert_yaxis()
    ax2.set_xlim(0.4, 2.75)
    ax2.set_xlabel("Poin per Pertandingan (PPG)", fontsize=9.5, fontweight="semibold")
    ax2.set_title("Home Fortress Terkuat Eropa (5 Musim Penuh, Δ PPG)", fontsize=11.3, fontweight="bold", loc="left", pad=10)
    ax2.legend(frameon=True, facecolor=P["surface"], edgecolor=P["border"], loc="lower right", fontsize=8.8)

    fig.tight_layout()
    c6 = paths.charts_dir / "06_top_european_clubs_and_fortresses.png"
    fig.savefig(c6, dpi=300, bbox_inches="tight")
    plt.close(fig)
    created.append(c6)

    return created
