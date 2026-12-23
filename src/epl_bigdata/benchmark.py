"""Tahap 4: Benchmark penyimpanan & optimasi query Gold layer (CSV vs Parquet vs Partitioned League/Season)."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pandas as pd
from pyspark.sql import DataFrame, SparkSession, functions as F

from epl_bigdata.config import HARMONIZED_STAT_COLS, PipelineConfig, ProjectPaths


def _dir_size_mb(path: Path) -> float:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / (1024 * 1024)


def _time_query(
    spark: SparkSession,
    fmt: str,
    path: Path,
    query_kind: str,
    target_league: str,
    target_season: str,
    repeats: int,
) -> float:
    """Warm up once, then return the median execution time across `repeats` runs."""

    def _run_once() -> float:
        start = time.perf_counter()
        if fmt == "CSV":
            df = spark.read.option("header", True).option("inferSchema", True).csv(str(path))
        else:
            df = spark.read.parquet(str(path))

        if query_kind == "full_agg":
            df.groupBy("League", "Season").agg(
                F.count("*").alias("matches"),
                F.avg("FTHG").alias("avg_hg"),
                F.avg("FTAG").alias("avg_ag"),
                F.avg("HS").alias("avg_hs"),
                F.avg("HY").alias("avg_hy"),
            ).collect()
        else:
            # Selective 1-of-25 partition + 4-of-23 column projection query
            (
                df.filter(
                    (F.col("League") == target_league) & (F.col("Season") == target_season)
                )
                .select("HomeTeam", "AwayTeam", "FTHG", "FTAG")
                .agg(
                    F.count("*").alias("matches"),
                    F.avg(F.col("FTHG") + F.col("FTAG")).alias("avg_goals"),
                )
                .collect()
            )
        return time.perf_counter() - start

    _run_once()
    samples = [_run_once() for _ in range(repeats)]
    return float(pd.Series(samples).median())


def _benchmark_dataset(
    spark: SparkSession,
    df: DataFrame,
    prefix: str,
    paths: ProjectPaths,
    config: PipelineConfig,
) -> pd.DataFrame:
    targets = {
        "CSV": paths.data_dir / f"{prefix}_csv",
        "Parquet": paths.data_dir / f"{prefix}_parquet",
        "Parquet (League/Season)": paths.data_dir / f"{prefix}_parquet_part",
    }

    df.coalesce(1).write.mode("overwrite").option("header", True).csv(str(targets["CSV"]))
    df.coalesce(4).write.mode("overwrite").parquet(str(targets["Parquet"]))
    (
        df.repartition("League", "Season")
        .write.mode("overwrite")
        .partitionBy("League", "Season")
        .parquet(str(targets["Parquet (League/Season)"]))
    )

    records: list[dict[str, Any]] = []
    for fmt, target_path in targets.items():
        size_mb = _dir_size_mb(target_path)
        full_agg_s = _time_query(
            spark,
            fmt,
            target_path,
            "full_agg",
            config.target_filter_league,
            config.target_filter_season,
            config.benchmark_repeats,
        )
        filter_s = _time_query(
            spark,
            fmt,
            target_path,
            "partition_filter",
            config.target_filter_league,
            config.target_filter_season,
            config.benchmark_repeats,
        )
        records.append(
            {
                "format": fmt,
                "size_MB": round(size_mb, 4),
                "median_query_seconds": round(full_agg_s, 4),
                "filtered_query_seconds": round(filter_s, 4),
            }
        )

    result = pd.DataFrame(records)
    csv_size = float(result.loc[result["format"] == "CSV", "size_MB"].iloc[0])
    csv_agg = float(result.loc[result["format"] == "CSV", "median_query_seconds"].iloc[0])
    csv_flt = float(result.loc[result["format"] == "CSV", "filtered_query_seconds"].iloc[0])

    result["size_reduction_vs_csv_pct"] = ((1.0 - result["size_MB"] / csv_size) * 100.0).round(2)
    result["agg_speedup_vs_csv_pct"] = (
        (1.0 - result["median_query_seconds"] / csv_agg) * 100.0
    ).round(2)
    result["filter_speedup_vs_csv_pct"] = (
        (1.0 - result["filtered_query_seconds"] / csv_flt) * 100.0
    ).round(2)
    return result


def run_storage_benchmarks(
    spark: SparkSession,
    clean_df: DataFrame,
    paths: ProjectPaths,
    config: PipelineConfig,
) -> dict[str, Any]:
    """Execute 1x clean & 20x scaled synthetic storage optimization benchmarks (23 columns)."""
    bench_cols = ["League", "LeagueCode", "Season", "match_date", *[c for c in HARMONIZED_STAT_COLS if c != "Date"]]
    bench_base = clean_df.select(*bench_cols)
    real_rows = int(bench_base.count())

    real_df = _benchmark_dataset(spark, bench_base, "bench", paths, config)
    real_df.to_csv(paths.data_dir / "storage_benchmark_real.csv", index=False)

    # 20x synthetic scale ONLY for storage/query pruning benchmark; NEVER used for football findings
    scaled_base = bench_base.crossJoin(
        spark.range(config.scale_factor).withColumnRenamed("id", "synthetic_copy_id")
    ).cache()
    scaled_rows = int(scaled_base.count())

    scaled_df = _benchmark_dataset(spark, scaled_base, "scaled", paths, config)
    scaled_df.to_csv(paths.data_dir / "storage_benchmark_scaled.csv", index=False)
    scaled_base.unpersist()

    return {
        "real_rows": real_rows,
        "scale_factor": config.scale_factor,
        "scaled_rows": scaled_rows,
        "columns_benchmarked": len(bench_cols),
        "benchmark_repeats": config.benchmark_repeats,
        "filter_target": f"{config.target_filter_league} {config.target_filter_season}",
        "real": real_df.to_dict(orient="records"),
        "scaled": scaled_df.to_dict(orient="records"),
    }
