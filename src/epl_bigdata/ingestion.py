"""Tahap 1: Ingesti multi-sumber & harmonisasi skema lintas Top-5 Liga Eropa (2021/22–2025/26)."""

from __future__ import annotations

import csv
import io
import time
from dataclasses import dataclass
from typing import Any

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from epl_bigdata.config import (
    HARMONIZED_STAT_COLS,
    LEAGUES,
    PipelineConfig,
    ProjectPaths,
)

NUMERIC_STAT_COLS: tuple[str, ...] = (
    "FTHG",
    "FTAG",
    "HTHG",
    "HTAG",
    "HS",
    "AS",
    "HST",
    "AST",
    "HF",
    "AF",
    "HC",
    "AC",
    "HY",
    "AY",
    "HR",
    "AR",
)


@dataclass(frozen=True, slots=True)
class IngestionAudit:
    """Verified multi-source ingestion & schema drift audit summary."""

    source_mode: str
    total_rows: int
    total_leagues: int
    total_seasons: int
    total_source_files: int
    raw_col_width_min: int
    raw_col_width_max: int
    harmonized_col_count: int
    null_core_cells: int
    season_span: str
    league_row_counts: dict[str, int]
    schema_drift_files: list[dict[str, Any]]
    columns: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_mode": self.source_mode,
            "total_rows": self.total_rows,
            "total_leagues": self.total_leagues,
            "total_seasons": self.total_seasons,
            "total_source_files": self.total_source_files,
            "raw_col_width_min": self.raw_col_width_min,
            "raw_col_width_max": self.raw_col_width_max,
            "harmonized_col_count": self.harmonized_col_count,
            "null_core_cells": self.null_core_cells,
            "season_span": self.season_span,
            "league_row_counts": self.league_row_counts,
            "schema_drift_files": self.schema_drift_files,
            "columns": self.columns,
        }


def _build_http_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (Academic Big Data Pipeline)"})
    retry = Retry(
        total=4,
        backoff_factor=1.0,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def ingest_euro5_dataset(
    paths: ProjectPaths,
    config: PipelineConfig,
) -> tuple[pd.DataFrame, IngestionAudit]:
    """Load cached harmonized Top-5 Leagues CSV or download all 25 post-COVID season files."""
    core_cols = list(config.core_columns)

    if paths.raw_csv.exists() and paths.schema_audit_csv.exists():
        raw = pd.read_csv(paths.raw_csv, encoding="utf-8")
        audit_df = pd.read_csv(paths.schema_audit_csv, encoding="utf-8")
        source_mode = "cached_local_csv"
    else:
        session = _build_http_session()
        frames: list[pd.DataFrame] = []
        audit_rows: list[dict[str, Any]] = []

        for lg_code, lg_name in LEAGUES.items():
            for year in range(config.start_year, config.end_year):
                sc_code = f"{year % 100:02d}{(year + 1) % 100:02d}"
                season_label = f"{year}/{(year + 1) % 100:02d}"
                url = f"https://www.football-data.co.uk/mmz4281/{sc_code}/{lg_code}.csv"
                response = session.get(url, timeout=30)
                response.raise_for_status()

                rows = list(csv.reader(io.StringIO(response.content.decode("latin1"))))
                header = rows[0]
                col_idx = {col: header.index(col) for col in HARMONIZED_STAT_COLS if col in header}
                has_referee = "Referee" in header

                records: list[dict[str, Any]] = []
                for row in rows[1:]:
                    if not row or len(row) <= 6 or not row[1].strip():
                        continue
                    rec: dict[str, Any] = {
                        "League": lg_name,
                        "LeagueCode": lg_code,
                        "Season": season_label,
                    }
                    for col in HARMONIZED_STAT_COLS:
                        idx = col_idx.get(col)
                        rec[col] = row[idx] if (idx is not None and idx < len(row)) else None
                    records.append(rec)

                frames.append(pd.DataFrame(records))
                audit_rows.append(
                    {
                        "League": lg_name,
                        "LeagueCode": lg_code,
                        "Season": season_label,
                        "rows": len(records),
                        "raw_columns": len(header),
                        "has_referee": has_referee,
                    }
                )
                time.sleep(0.2)

        raw = pd.concat(frames, ignore_index=True)
        audit_df = pd.DataFrame(audit_rows)
        audit_df.to_csv(paths.schema_audit_csv, index=False)
        source_mode = "downloaded_football_data_co_uk"

    # Harmonize blanks and enforce numeric stat types
    raw = (
        raw[core_cols]
        .replace(r"^\s*$", pd.NA, regex=True)
        .dropna(subset=["League", "Season", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"])
        .copy()
    )
    for num_col in NUMERIC_STAT_COLS:
        raw[num_col] = pd.to_numeric(raw[num_col], errors="coerce")
    raw = raw.dropna(subset=list(NUMERIC_STAT_COLS)).reset_index(drop=True)
    for num_col in NUMERIC_STAT_COLS:
        raw[num_col] = raw[num_col].astype(int)

    raw.to_csv(paths.raw_csv, index=False)

    seasons_sorted = sorted(raw["Season"].unique().tolist())
    league_counts = {str(k): int(v) for k, v in raw.groupby("League").size().items()}

    audit = IngestionAudit(
        source_mode=source_mode,
        total_rows=int(len(raw)),
        total_leagues=int(raw["League"].nunique()),
        total_seasons=int(len(seasons_sorted)),
        total_source_files=int(len(audit_df)),
        raw_col_width_min=int(audit_df["raw_columns"].min()),
        raw_col_width_max=int(audit_df["raw_columns"].max()),
        harmonized_col_count=len(core_cols),
        null_core_cells=int(raw[core_cols].isna().sum().sum()),
        season_span=f"{seasons_sorted[0]}–{seasons_sorted[-1]}",
        league_row_counts=league_counts,
        schema_drift_files=audit_df.to_dict(orient="records"),
        columns=core_cols,
    )
    return raw, audit
