"""Konfigurasi bertipe, jalur direktori, dan palet visual untuk proyek Big Data Top-5 Liga Eropa."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

type PaletteMap = dict[str, str]

EDITORIAL_PALETTE: PaletteMap = {
    "navy": "#0F172A",
    "navy_soft": "#1E293B",
    "emerald": "#0D9488",
    "emerald_light": "#14B8A6",
    "amber": "#D97706",
    "crimson": "#E11D48",
    "cyan": "#0284C7",
    "violet": "#6D28D9",
    "slate": "#64748B",
    "slate_light": "#CBD5E1",
    "canvas": "#F8FAFC",
    "surface": "#FFFFFF",
    "border": "#E2E8F0",
}

LEAGUE_COLORS: PaletteMap = {
    "Premier League": "#0D9488",
    "La Liga": "#D97706",
    "Serie A": "#0284C7",
    "Bundesliga": "#E11D48",
    "Ligue 1": "#475569",
}

LEAGUES: dict[str, str] = {
    "E0": "Premier League",
    "SP1": "La Liga",
    "I1": "Serie A",
    "D1": "Bundesliga",
    "F1": "Ligue 1",
}

HARMONIZED_STAT_COLS: tuple[str, ...] = (
    "Date",
    "HomeTeam",
    "AwayTeam",
    "FTHG",
    "FTAG",
    "FTR",
    "HTHG",
    "HTAG",
    "HTR",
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

CORE_COLUMNS: tuple[str, ...] = ("League", "LeagueCode", "Season", *HARMONIZED_STAT_COLS)


@dataclass(frozen=True, slots=True)
class ProjectPaths:
    """Resolved project directory layout."""

    root: Path

    @property
    def data_dir(self) -> Path:
        return self.root / "data"

    @property
    def outputs_dir(self) -> Path:
        return self.root / "outputs"

    @property
    def charts_dir(self) -> Path:
        return self.outputs_dir / "charts"

    @property
    def runtime_dir(self) -> Path:
        return self.root / "runtime"

    @property
    def presentation_dir(self) -> Path:
        return self.root / "presentation"

    @property
    def raw_csv(self) -> Path:
        return self.data_dir / "euro5_original.csv"

    @property
    def schema_audit_csv(self) -> Path:
        return self.data_dir / "ingestion_schema_audit.csv"

    @property
    def dirty_csv(self) -> Path:
        return self.data_dir / "euro5_dirty.csv"

    @property
    def metrics_json(self) -> Path:
        return self.data_dir / "executive_metrics.json"

    def ensure_directories(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.outputs_dir.mkdir(parents=True, exist_ok=True)
        self.charts_dir.mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True, slots=True)
class PipelineConfig:
    """Reproducible pipeline execution parameters for Top-5 Leagues (2021/22–2025/26)."""

    start_year: int = 2021
    end_year: int = 2026  # exclusive -> 2021/22 through 2025/26 (5 post-COVID seasons)
    scale_factor: int = 20  # 20x synthetic scale (~176K rows x 24 cols) for storage benchmark only
    benchmark_repeats: int = 3
    duplicate_sample_size: int = 250
    random_seed: int = 42
    shuffle_partitions: int = 8
    core_columns: tuple[str, ...] = field(default=CORE_COLUMNS)
    target_filter_league: str = "Premier League"
    target_filter_season: str = "2025/26"
