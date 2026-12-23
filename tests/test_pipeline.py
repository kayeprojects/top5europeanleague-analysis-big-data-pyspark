"""Pengujian integritas data, kontrak analitik, dan validasi keluaran (Top-5 Liga Eropa)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from pptx import Presentation

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUTPUTS = ROOT / "outputs"


def test_raw_euro5_dataset_integrity() -> None:
    df = pd.read_csv(DATA / "euro5_original.csv")
    assert len(df) == 8907
    assert df["League"].nunique() == 5
    assert sorted(df["Season"].unique().tolist()) == [
        "2021/22",
        "2022/23",
        "2023/24",
        "2024/25",
        "2025/26",
    ]
    assert int(df.isna().sum().sum()) == 0
    assert "2020/21" not in df["Season"].values


def test_executive_metrics_single_source_of_truth() -> None:
    metrics = json.loads((DATA / "executive_metrics.json").read_text(encoding="utf-8"))
    assert metrics["ingestion"]["total_rows"] == 8907
    assert metrics["ingestion"]["total_leagues"] == 5
    assert metrics["ingestion"]["total_seasons"] == 5
    assert metrics["ingestion"]["raw_col_width_min"] == 105
    assert metrics["ingestion"]["raw_col_width_max"] == 132

    assert sum(metrics["cleaning"]["nulls_after"].values()) == 0
    assert metrics["cleaning"]["negative_outliers_after"] == 0
    assert metrics["cleaning"]["final_clean_rows"] < metrics["cleaning"]["dirty_rows"]

    for mode in ("real", "scaled"):
        rows = {r["format"]: r for r in metrics["benchmark"][mode]}
        assert rows["Parquet"]["size_MB"] < rows["CSV"]["size_MB"]
        assert rows["Parquet (League/Season)"]["size_MB"] < rows["CSV"]["size_MB"]

    # League outcome shares sum to 1.0
    for lg in metrics["analytics"]["leagues"]:
        s = lg["home_win_share"] + lg["draw_share"] + lg["away_win_share"]
        assert abs(s - 1.0) < 1e-3

    # 5 leagues x 5 seasons = 25 on-pitch champions
    assert len(metrics["analytics"]["champions"]) == 25


def test_all_presentation_deliverables_exist_and_valid() -> None:
    expected_charts = [
        "01_league_goals_and_home_advantage.png",
        "02_post_covid_5yr_trends.png",
        "03_tactical_and_discipline_profile.png",
        "04_cleaning_audit_and_schema_drift.png",
        "05_storage_benchmark_league_season.png",
        "06_top_european_clubs_and_fortresses.png",
    ]
    for chart in expected_charts:
        p = OUTPUTS / "charts" / chart
        assert p.exists() and p.stat().st_size > 20_000

    dash = OUTPUTS / "EPL_Analytics_Dashboard.html"
    assert dash.exists()
    html = dash.read_text(encoding="utf-8")
    assert "Top-5 European Leagues" in html
    assert "__METRICS_JSON__" not in html

    full_report = OUTPUTS / "Laporan_Proyek_ABD_EPL.md"
    summary_report = ROOT / "laporan_ringkas.md"
    assert full_report.exists() and "8,907" in full_report.read_text(encoding="utf-8")
    assert summary_report.exists() and "8,907" in summary_report.read_text(encoding="utf-8")

    deck_path = OUTPUTS / "EPL_Big_Data_Presentation_Final.pptx"
    assert deck_path.exists()
    prs = Presentation(str(deck_path))
    assert len(prs.slides) == 10
    for idx, slide in enumerate(prs.slides, start=1):
        notes = slide.notes_slide.notes_text_frame.text.strip()
        assert len(notes) > 40, f"Slide {idx} is missing substantial speaker notes"
