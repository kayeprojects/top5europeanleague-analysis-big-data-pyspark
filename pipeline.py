"""Pipeline end-to-end Analitik Big Data Top-5 Liga Eropa pasca-COVID (2021/22–2025/26)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from epl_bigdata.analytics import compute_descriptive_analytics
from epl_bigdata.benchmark import run_storage_benchmarks
from epl_bigdata.charts import generate_all_charts
from epl_bigdata.config import PipelineConfig, ProjectPaths
from epl_bigdata.dashboard import build_interactive_dashboard
from epl_bigdata.ingestion import ingest_euro5_dataset
from epl_bigdata.quality import clean_with_pyspark, simulate_dirty_dataset
from epl_bigdata.report import generate_reports
from epl_bigdata.runtime import configure_local_runtime, create_spark_session


def _banner(step: str, title: str) -> None:
    print(f"\n[{step}] {title}", flush=True)
    print("-" * 74, flush=True)


def run_pipeline(scale_factor: int = 20, build_deck: bool = True) -> dict:
    """Menjalankan seluruh tahapan Big Data dan membangun seluruh keluaran proyek."""
    t0 = time.perf_counter()
    paths = ProjectPaths(root=ROOT)
    paths.ensure_directories()
    config = PipelineConfig(scale_factor=scale_factor)

    _banner("0/8", "Bootstrapping Spark Runtime (Java 17 + Hadoop + PySpark)")
    env_info = configure_local_runtime(ROOT)
    for k, v in env_info.items():
        print(f"  {k:12s}: {v}", flush=True)

    spark = create_spark_session(
        ROOT, app_name="Euro5-BigData-PostCOVID", shuffle_partitions=config.shuffle_partitions
    )
    print(f"  Spark       : v{spark.version} (ready)", flush=True)

    try:
        _banner("1/8", "Bronze Stage — Top-5 European Leagues Ingestion & Schema Harmonization")
        raw_df, ingestion_audit = ingest_euro5_dataset(paths, config)
        print(
            f"  Loaded {ingestion_audit.total_rows:,} matches across {ingestion_audit.total_leagues} leagues "
            f"x {ingestion_audit.total_seasons} seasons ({ingestion_audit.season_span}) | "
            f"Raw schema drift: {ingestion_audit.raw_col_width_min}–{ingestion_audit.raw_col_width_max} cols "
            f"-> {ingestion_audit.harmonized_col_count} harmonized cols | Core NULLs: {ingestion_audit.null_core_cells}",
            flush=True,
        )

        _banner("2/8", "Silver Stage — 5-Class Dirty Simulation & PySpark Cleaning Audit")
        _, injection_stats = simulate_dirty_dataset(raw_df, paths, config)
        clean_df, cleaning_audit = clean_with_pyspark(
            spark, paths, config, ingestion_audit.total_rows, injection_stats
        )
        print(
            f"  Dirty: {cleaning_audit.dirty_rows:,} -> Dedup: {cleaning_audit.after_trim_and_dedup_rows:,} "
            f"-> Valid Date: {cleaning_audit.after_date_validation_rows:,} "
            f"-> Non-Null: {cleaning_audit.after_null_filter_rows:,} "
            f"-> Clean Silver: {cleaning_audit.final_clean_rows:,} "
            f"(NULLs after: {sum(cleaning_audit.nulls_after.values())}, Neg outliers: {cleaning_audit.negative_outliers_after})",
            flush=True,
        )

        _banner("3/8", f"Gold Stage — Storage Benchmark (1x & {config.scale_factor}x Synthetic · 24 Cols)")
        benchmark_results = run_storage_benchmarks(spark, clean_df, paths, config)
        for label, key in (("Real Clean", "real"), (f"Scaled {config.scale_factor}x", "scaled")):
            print(f"  {label}:", flush=True)
            for row in benchmark_results[key]:
                print(
                    f"    {row['format']:25s} | {row['size_MB']:7.3f} MB "
                    f"({row['size_reduction_vs_csv_pct']:+6.1f}%) | "
                    f"Agg: {row['median_query_seconds']:.3f}s | Prune: {row['filtered_query_seconds']:.3f}s",
                    flush=True,
                )
        clean_df.unpersist()

        _banner("4/8", f"Descriptive Analytics on Verified Real Matches ({ingestion_audit.total_rows:,} rows · 0% COVID)")
        analytics_results = compute_descriptive_analytics(spark, paths)
        kpi = analytics_results["kpis"]
        print(
            f"  Top Goal League: {kpi['top_goal_league']} ({kpi['top_goal_league_avg']:.2f}) | "
            f"Lowest: {kpi['lowest_goal_league']} ({kpi['lowest_goal_league_avg']:.2f}) | "
            f"EPL: {kpi['epl_avg_goals']:.2f}",
            flush=True,
        )
        print(
            f"  Europe Outcome Shares: Home {kpi['overall_home_win_pct']:.1f}% | "
            f"Draw {kpi['overall_draw_pct']:.1f}% | Away {kpi['overall_away_win_pct']:.1f}%",
            flush=True,
        )
        print(
            f"  Top 5-Yr PPG Club: {kpi['top_ppg_club']} ({kpi['top_ppg_league']}, {kpi['top_ppg_value']:.2f} PPG) | "
            f"Fortress: {kpi['strongest_fortress_club']} (+{kpi['strongest_fortress_delta']:.2f})",
            flush=True,
        )

        metrics = {
            "metadata": {
                "project": "Top-5 European Leagues Post-COVID Big Data Analytics",
                "spark_version": spark.version,
                "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            },
            "ingestion": ingestion_audit.to_dict(),
            "cleaning": cleaning_audit.to_dict(),
            "benchmark": benchmark_results,
            "analytics": analytics_results,
        }
        paths.metrics_json.write_text(
            json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    finally:
        spark.stop()

    # Remove stale old-naming charts so outputs/charts stays 100% clean
    for old_png in paths.charts_dir.glob("*.png"):
        old_png.unlink(missing_ok=True)

    _banner("5/8", "Generating 6 High-DPI Editorial Charts (300 DPI)")
    chart_files = generate_all_charts(metrics, paths)
    for cf in chart_files:
        print(f"  Saved: {cf.relative_to(ROOT)}", flush=True)

    _banner("6/8", "Building Interactive Executive Dashboard (Offline HTML5)")
    dash_path = build_interactive_dashboard(metrics, paths)
    print(f"  Saved: {dash_path.relative_to(ROOT)}", flush=True)

    _banner("7/8", "Generating Synced Academic Report & Executive Summary")
    report_files = generate_reports(metrics, paths)
    for rf in report_files:
        print(f"  Saved: {rf.relative_to(ROOT)}", flush=True)

    if build_deck:
        deck_script = paths.presentation_dir / "build_deck.mjs"
        if deck_script.exists():
            _banner("8/8", "Building Structured 10-Slide Presentation Deck (.pptx)")
            proc = subprocess.run(
                ["node", str(deck_script)],
                cwd=str(paths.presentation_dir),
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.stdout.strip():
                print(proc.stdout.strip(), flush=True)
            if proc.returncode != 0:
                print(f"  [WARN] Deck build exited with code {proc.returncode}:\n{proc.stderr}", flush=True)

    elapsed = time.perf_counter() - t0
    print("\n" + "=" * 74, flush=True)
    print(f"COMPLETED TOP-5 EUROPEAN LEAGUES DELIVERABLE BUILD IN {elapsed:.1f}s", flush=True)
    print(f"  Dashboard : {paths.outputs_dir / 'EPL_Analytics_Dashboard.html'}", flush=True)
    print(f"  Deck      : {paths.outputs_dir / 'EPL_Big_Data_Presentation_Final.pptx'}", flush=True)
    print(f"  Report    : {paths.outputs_dir / 'Laporan_Proyek_ABD_EPL.md'}", flush=True)
    print(f"  Charts    : {paths.charts_dir}", flush=True)
    print("=" * 74, flush=True)
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Jalankan pipeline Big Data Top-5 Liga Eropa.")
    parser.add_argument("--scale", type=int, default=20, help="Faktor skala benchmark sintetis (default: 20)")
    parser.add_argument("--skip-deck", action="store_true", help="Lewati pembuatan ulang slide PowerPoint")
    args = parser.parse_args()
    run_pipeline(scale_factor=args.scale, build_deck=not args.skip_deck)


if __name__ == "__main__":
    main()
