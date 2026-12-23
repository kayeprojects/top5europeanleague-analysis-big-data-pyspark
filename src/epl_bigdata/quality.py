"""Tahap 2 & 3: Simulasi data kotor yang dapat direproduksi (5 kelas anomali) dan pembersihan Silver layer dengan PySpark."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd
from pyspark.sql import DataFrame, SparkSession, functions as F

from epl_bigdata.config import PipelineConfig, ProjectPaths
from epl_bigdata.ingestion import NUMERIC_STAT_COLS


@dataclass(frozen=True, slots=True)
class CleaningAudit:
    """Step-by-step data quality audit funnel from dirty input to clean Silver layer."""

    original_rows: int
    dirty_rows: int
    injected_duplicates: int
    injected_whitespace_rows: int
    injected_invalid_dates: int
    injected_null_rows: int
    injected_negative_outliers: int
    after_trim_and_dedup_rows: int
    after_date_validation_rows: int
    after_null_filter_rows: int
    final_clean_rows: int
    total_removed_rows: int
    retention_vs_dirty_pct: float
    nulls_before: dict[str, int]
    nulls_after: dict[str, int]
    negative_outliers_after: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "original_rows": self.original_rows,
            "dirty_rows": self.dirty_rows,
            "injected_duplicates": self.injected_duplicates,
            "injected_whitespace_rows": self.injected_whitespace_rows,
            "injected_invalid_dates": self.injected_invalid_dates,
            "injected_null_rows": self.injected_null_rows,
            "injected_negative_outliers": self.injected_negative_outliers,
            "after_trim_and_dedup_rows": self.after_trim_and_dedup_rows,
            "after_date_validation_rows": self.after_date_validation_rows,
            "after_null_filter_rows": self.after_null_filter_rows,
            "final_clean_rows": self.final_clean_rows,
            "total_removed_rows": self.total_removed_rows,
            "retention_vs_dirty_pct": round(self.retention_vs_dirty_pct, 2),
            "nulls_before": self.nulls_before,
            "nulls_after": self.nulls_after,
            "negative_outliers_after": self.negative_outliers_after,
        }


def simulate_dirty_dataset(
    raw: pd.DataFrame,
    paths: ProjectPaths,
    config: PipelineConfig,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Create a reproducible corrupted copy (`euro5_dirty.csv`) without touching original data."""
    dirty = raw.copy().reset_index(drop=True)

    # 1. Mixed date formats (ISO YYYY-MM-DD on every 3rd row) + 25 deterministic INVALID_DATE rows
    idx_iso = dirty.index[::3]
    parsed_iso = pd.to_datetime(
        dirty.loc[idx_iso, "Date"], format="mixed", dayfirst=True, errors="coerce"
    )
    dirty.loc[idx_iso, "Date"] = parsed_iso.dt.strftime("%Y-%m-%d").fillna("INVALID_DATE")

    idx_invalid = dirty.index[17::356][:25]
    dirty.loc[idx_invalid, "Date"] = "INVALID_DATE"

    # 2. Trailing / leading whitespace anomalies on club names
    idx_home_ws = dirty.index[::113]
    idx_away_ws = dirty.index[41::149]
    dirty.loc[idx_home_ws, "HomeTeam"] = dirty.loc[idx_home_ws, "HomeTeam"].astype(str) + " "
    dirty.loc[idx_away_ws, "AwayTeam"] = " " + dirty.loc[idx_away_ws, "AwayTeam"].astype(str)

    # 3. Controlled NULL injections in score & shot columns
    idx_null = dirty.index[5::199]
    for col in ("FTHG", "FTAG", "FTR", "HS", "HST"):
        dirty.loc[idx_null, col] = None

    # 4. Impossible negative numeric outliers (shots / yellow cards < 0)
    idx_neg = dirty.index[29::277]
    # Keep disjoint from idx_null so each funnel drop is cleanly observable
    idx_neg = idx_neg.difference(idx_null).difference(idx_invalid)
    dirty.loc[idx_neg, "HS"] = -5
    dirty.loc[idx_neg, "HY"] = -1

    # 5. Exact duplicate rows
    dup_n = min(config.duplicate_sample_size, len(dirty))
    duplicates = dirty.sample(n=dup_n, random_state=config.random_seed)
    dirty = pd.concat([dirty, duplicates], ignore_index=True)

    dirty.to_csv(paths.dirty_csv, index=False)

    injection_stats = {
        "injected_duplicates": int(dup_n),
        "injected_whitespace_rows": int(len(set(idx_home_ws).union(set(idx_away_ws)))),
        "injected_invalid_dates": int(len(idx_invalid)),
        "injected_null_rows": int(len(idx_null)),
        "injected_negative_outliers": int(len(idx_neg)),
    }
    return dirty, injection_stats


def clean_with_pyspark(
    spark: SparkSession,
    paths: ProjectPaths,
    config: PipelineConfig,
    original_row_count: int,
    injection_stats: dict[str, int],
) -> tuple[DataFrame, CleaningAudit]:
    """Run PySpark Silver-layer cleaning pipeline with full step-by-step audit funnel."""
    audit_cols = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "HS", "HST", "HY"]
    sdf = spark.read.option("header", True).option("inferSchema", True).csv(str(paths.dirty_csv))
    dirty_rows = sdf.count()

    nulls_before_row = (
        sdf.select(
            [F.count(F.when(F.col(f"`{c}`").isNull(), F.lit(1))).alias(c) for c in audit_cols]
        )
        .collect()[0]
        .asDict()
    )
    nulls_before = {k: int(v) for k, v in nulls_before_row.items()}

    # Step A: Trim text + cast all numeric match stats + multi-format date parsing
    standardized = (
        sdf.withColumn("League", F.trim(F.col("League")))
        .withColumn("LeagueCode", F.trim(F.col("LeagueCode")))
        .withColumn("HomeTeam", F.trim(F.col("HomeTeam")))
        .withColumn("AwayTeam", F.trim(F.col("AwayTeam")))
        .withColumn("FTR", F.trim(F.col("FTR")))
        .withColumn("HTR", F.trim(F.col("HTR")))
        .withColumn(
            "match_date",
            F.coalesce(
                F.to_date(F.col("Date"), "dd/MM/yyyy"),
                F.to_date(F.col("Date"), "d/M/yyyy"),
                F.to_date(F.col("Date"), "dd/MM/yy"),
                F.to_date(F.col("Date"), "d/M/yy"),
                F.to_date(F.col("Date"), "yyyy-MM-dd"),
            ),
        )
    )
    for num_col in NUMERIC_STAT_COLS:
        standardized = standardized.withColumn(num_col, F.col(num_col).cast("int"))

    # Step B: Deduplicate exact & composite match keys
    deduped = standardized.dropDuplicates().dropDuplicates(
        ["League", "Season", "Date", "HomeTeam", "AwayTeam"]
    )
    after_dedup_rows = deduped.count()

    # Step C: Filter invalid dates
    valid_dates = deduped.filter(F.col("match_date").isNotNull())
    after_date_rows = valid_dates.count()

    # Step D: Filter NULL core scores & shots
    non_null_cond = (
        F.col("HomeTeam").isNotNull()
        & F.col("AwayTeam").isNotNull()
        & F.col("FTHG").isNotNull()
        & F.col("FTAG").isNotNull()
        & F.col("HS").isNotNull()
        & F.col("AS").isNotNull()
        & F.col("HST").isNotNull()
        & F.col("AST").isNotNull()
    )
    valid_nulls = valid_dates.filter(non_null_cond)
    after_null_rows = valid_nulls.count()

    # Step E: Filter impossible negative numeric stats & recompute canonical FTR/HTR
    non_negative_cond = F.lit(True)
    for num_col in NUMERIC_STAT_COLS:
        non_negative_cond = non_negative_cond & (F.col(num_col) >= 0)

    clean = (
        valid_nulls.filter(non_negative_cond)
        .dropDuplicates(["League", "Season", "match_date", "HomeTeam", "AwayTeam"])
        .withColumn(
            "FTR",
            F.when(F.col("FTHG") > F.col("FTAG"), F.lit("H"))
            .when(F.col("FTHG") < F.col("FTAG"), F.lit("A"))
            .otherwise(F.lit("D")),
        )
        .cache()
    )
    final_clean_rows = clean.count()

    check_cols = ["match_date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "HS", "HST", "HY"]
    nulls_after_row = (
        clean.select(
            [F.count(F.when(F.col(f"`{c}`").isNull(), F.lit(1))).alias(c) for c in check_cols]
        )
        .collect()[0]
        .asDict()
    )
    nulls_after = {k: int(v) for k, v in nulls_after_row.items()}

    neg_after = int(clean.filter((F.col("HS") < 0) | (F.col("HY") < 0) | (F.col("FTHG") < 0)).count())

    audit = CleaningAudit(
        original_rows=original_row_count,
        dirty_rows=int(dirty_rows),
        injected_duplicates=injection_stats["injected_duplicates"],
        injected_whitespace_rows=injection_stats["injected_whitespace_rows"],
        injected_invalid_dates=injection_stats["injected_invalid_dates"],
        injected_null_rows=injection_stats["injected_null_rows"],
        injected_negative_outliers=injection_stats["injected_negative_outliers"],
        after_trim_and_dedup_rows=int(after_dedup_rows),
        after_date_validation_rows=int(after_date_rows),
        after_null_filter_rows=int(after_null_rows),
        final_clean_rows=int(final_clean_rows),
        total_removed_rows=int(dirty_rows - final_clean_rows),
        retention_vs_dirty_pct=(final_clean_rows / dirty_rows) * 100.0 if dirty_rows else 0.0,
        nulls_before=nulls_before,
        nulls_after=nulls_after,
        negative_outliers_after=neg_after,
    )
    return clean, audit
