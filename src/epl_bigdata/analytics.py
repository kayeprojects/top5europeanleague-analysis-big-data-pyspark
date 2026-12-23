"""Tahap 5: Analitik deskriptif PySpark lintas Top-5 Liga Eropa (2021/22–2025/26)."""

from __future__ import annotations

from typing import Any

import pandas as pd
from pyspark.sql import DataFrame, SparkSession, Window, functions as F

from epl_bigdata.config import ProjectPaths
from epl_bigdata.ingestion import NUMERIC_STAT_COLS


def _load_verified_matches(spark: SparkSession, paths: ProjectPaths) -> DataFrame:
    df = spark.read.option("header", True).option("inferSchema", True).csv(str(paths.raw_csv))
    for num_col in NUMERIC_STAT_COLS:
        df = df.withColumn(num_col, F.col(num_col).cast("int"))

    return (
        df.withColumn("League", F.trim(F.col("League")))
        .withColumn("HomeTeam", F.trim(F.col("HomeTeam")))
        .withColumn("AwayTeam", F.trim(F.col("AwayTeam")))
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
        .withColumn(
            "result",
            F.when(F.col("FTHG") > F.col("FTAG"), F.lit("H"))
            .when(F.col("FTHG") < F.col("FTAG"), F.lit("A"))
            .otherwise(F.lit("D")),
        )
        .withColumn(
            "ht_result",
            F.when(F.col("HTHG") > F.col("HTAG"), F.lit("H"))
            .when(F.col("HTHG") < F.col("HTAG"), F.lit("A"))
            .otherwise(F.lit("D")),
        )
        .withColumn("total_goals", F.col("FTHG") + F.col("FTAG"))
        .withColumn("ht_goals", F.col("HTHG") + F.col("HTAG"))
        .withColumn("second_half_goals", F.col("total_goals") - F.col("ht_goals"))
        .withColumn("home_goal_diff", F.col("FTHG") - F.col("FTAG"))
        .withColumn("total_shots", F.col("HS") + F.col("AS"))
        .withColumn("total_sot", F.col("HST") + F.col("AST"))
        .withColumn("total_corners", F.col("HC") + F.col("AC"))
        .withColumn("total_fouls", F.col("HF") + F.col("AF"))
        .withColumn("total_yellows", F.col("HY") + F.col("AY"))
        .withColumn("total_reds", F.col("HR") + F.col("AR"))
        .withColumn(
            "home_points",
            F.when(F.col("result") == "H", 3).when(F.col("result") == "D", 1).otherwise(0),
        )
        .withColumn(
            "away_points",
            F.when(F.col("result") == "A", 3).when(F.col("result") == "D", 1).otherwise(0),
        )
        .withColumn("btts", F.when((F.col("FTHG") > 0) & (F.col("FTAG") > 0), 1).otherwise(0))
        .withColumn("high_scoring_4plus", F.when(F.col("total_goals") >= 4, 1).otherwise(0))
        .withColumn("goalless_draw", F.when(F.col("total_goals") == 0, 1).otherwise(0))
        .withColumn(
            "ht_trailing_match",
            F.when(F.col("ht_result").isin("H", "A"), 1).otherwise(0),
        )
        .withColumn(
            "ht_comeback_win",
            F.when(
                ((F.col("ht_result") == "H") & (F.col("result") == "A"))
                | ((F.col("ht_result") == "A") & (F.col("result") == "H")),
                1,
            ).otherwise(0),
        )
        .withColumn(
            "ht_salvage_points",
            F.when(
                ((F.col("ht_result") == "H") & (F.col("result").isin("D", "A")))
                | ((F.col("ht_result") == "A") & (F.col("result").isin("D", "H"))),
                1,
            ).otherwise(0),
        )
        .cache()
    )


def compute_descriptive_analytics(
    spark: SparkSession,
    paths: ProjectPaths,
) -> dict[str, Any]:
    """Compute cross-league, seasonal, tactical, club, Window champion, and scoreline analytics."""
    matches = _load_verified_matches(spark, paths)
    total_matches = int(matches.count())

    # 1. Cross-League Comparative Profile (5 Leagues)
    league_sdf = (
        matches.groupBy("League", "LeagueCode")
        .agg(
            F.count("*").alias("matches"),
            F.sum("total_goals").alias("total_goals"),
            F.avg("total_goals").alias("avg_goals"),
            F.avg("FTHG").alias("avg_home_goals"),
            F.avg("FTAG").alias("avg_away_goals"),
            F.avg("home_goal_diff").alias("avg_home_goal_diff"),
            F.avg(F.when(F.col("result") == "H", 1.0).otherwise(0.0)).alias("home_win_share"),
            F.avg(F.when(F.col("result") == "D", 1.0).otherwise(0.0)).alias("draw_share"),
            F.avg(F.when(F.col("result") == "A", 1.0).otherwise(0.0)).alias("away_win_share"),
            F.avg("total_shots").alias("avg_shots"),
            F.avg("total_sot").alias("avg_sot"),
            (F.sum("total_sot") / F.sum("total_shots")).alias("shot_accuracy"),
            (F.sum("total_goals") / F.sum("total_shots")).alias("shot_conversion"),
            (F.sum("total_goals") / F.sum("total_sot")).alias("sot_conversion"),
            F.avg("total_corners").alias("avg_corners"),
            F.avg("total_fouls").alias("avg_fouls"),
            F.avg("total_yellows").alias("avg_yellows"),
            F.avg("total_reds").alias("avg_reds"),
            F.avg("btts").alias("btts_share"),
            F.avg("high_scoring_4plus").alias("high_scoring_4plus_share"),
            F.avg("goalless_draw").alias("goalless_draw_share"),
            (F.sum("second_half_goals") / F.sum("total_goals")).alias("second_half_goal_share"),
            (F.sum("ht_comeback_win") / F.sum("ht_trailing_match")).alias("ht_comeback_win_rate"),
            (F.sum("ht_salvage_points") / F.sum("ht_trailing_match")).alias("ht_salvage_rate"),
        )
        .orderBy(F.col("avg_goals").desc())
    )
    league_df = pd.DataFrame([r.asDict() for r in league_sdf.collect()])
    league_df.to_csv(paths.data_dir / "league_summary.csv", index=False)

    # 2. Post-COVID 5-Season Macro Summary (All 5 Leagues Combined)
    season_sdf = (
        matches.groupBy("Season")
        .agg(
            F.count("*").alias("matches"),
            F.sum("total_goals").alias("total_goals"),
            F.avg("total_goals").alias("avg_goals"),
            F.avg("FTHG").alias("avg_home_goals"),
            F.avg("FTAG").alias("avg_away_goals"),
            F.avg("home_goal_diff").alias("avg_home_goal_diff"),
            F.avg(F.when(F.col("result") == "H", 1.0).otherwise(0.0)).alias("home_win_share"),
            F.avg(F.when(F.col("result") == "D", 1.0).otherwise(0.0)).alias("draw_share"),
            F.avg(F.when(F.col("result") == "A", 1.0).otherwise(0.0)).alias("away_win_share"),
            F.avg("total_shots").alias("avg_shots"),
            (F.sum("total_goals") / F.sum("total_shots")).alias("shot_conversion"),
            F.avg("total_fouls").alias("avg_fouls"),
            F.avg("total_yellows").alias("avg_yellows"),
            F.avg("total_reds").alias("avg_reds"),
            F.avg("btts").alias("btts_share"),
            F.avg("high_scoring_4plus").alias("high_scoring_4plus_share"),
        )
        .orderBy("Season")
    )
    season_df = pd.DataFrame([r.asDict() for r in season_sdf.collect()])
    season_df.to_csv(paths.data_dir / "season_summary.csv", index=False)

    # 3. League x Season Matrix (25 Cells)
    ls_sdf = (
        matches.groupBy("League", "Season")
        .agg(
            F.count("*").alias("matches"),
            F.avg("total_goals").alias("avg_goals"),
            F.avg("home_goal_diff").alias("avg_home_goal_diff"),
            F.avg(F.when(F.col("result") == "H", 1.0).otherwise(0.0)).alias("home_win_share"),
            F.avg(F.when(F.col("result") == "D", 1.0).otherwise(0.0)).alias("draw_share"),
            F.avg(F.when(F.col("result") == "A", 1.0).otherwise(0.0)).alias("away_win_share"),
            F.avg("total_shots").alias("avg_shots"),
            (F.sum("total_goals") / F.sum("total_shots")).alias("shot_conversion"),
            F.avg("total_yellows").alias("avg_yellows"),
            F.avg("btts").alias("btts_share"),
            F.avg("high_scoring_4plus").alias("high_scoring_4plus_share"),
        )
        .orderBy("League", "Season")
    )
    ls_df = pd.DataFrame([r.asDict() for r in ls_sdf.collect()])
    ls_df.to_csv(paths.data_dir / "league_season_summary.csv", index=False)

    # 4. Unified Club-Perspective Table (All 5 Leagues, 2021/22–2025/26)
    home_view = matches.select(
        F.col("League"),
        F.col("Season"),
        F.col("HomeTeam").alias("club"),
        F.lit("H").alias("venue"),
        F.col("FTHG").alias("gf"),
        F.col("FTAG").alias("ga"),
        F.col("HS").alias("shots"),
        F.col("HST").alias("sot"),
        F.col("HY").alias("yellows"),
        F.col("HR").alias("reds"),
        F.col("home_points").alias("pts"),
        F.when(F.col("result") == "H", 1).otherwise(0).alias("win"),
        F.when(F.col("result") == "D", 1).otherwise(0).alias("draw"),
        F.when(F.col("result") == "A", 1).otherwise(0).alias("loss"),
    )
    away_view = matches.select(
        F.col("League"),
        F.col("Season"),
        F.col("AwayTeam").alias("club"),
        F.lit("A").alias("venue"),
        F.col("FTAG").alias("gf"),
        F.col("FTHG").alias("ga"),
        F.col("AS").alias("shots"),
        F.col("AST").alias("sot"),
        F.col("AY").alias("yellows"),
        F.col("AR").alias("reds"),
        F.col("away_points").alias("pts"),
        F.when(F.col("result") == "A", 1).otherwise(0).alias("win"),
        F.when(F.col("result") == "D", 1).otherwise(0).alias("draw"),
        F.when(F.col("result") == "H", 1).otherwise(0).alias("loss"),
    )
    team_matches = home_view.unionByName(away_view).cache()

    club_sdf = (
        team_matches.groupBy("League", "club")
        .agg(
            F.countDistinct("Season").alias("seasons"),
            F.count("*").alias("matches"),
            F.sum("win").alias("wins"),
            F.sum("draw").alias("draws"),
            F.sum("loss").alias("losses"),
            F.sum("pts").alias("points"),
            F.avg("pts").alias("ppg"),
            F.sum("gf").alias("goals_for"),
            F.sum("ga").alias("goals_against"),
            (F.sum("gf") - F.sum("ga")).alias("goal_diff"),
            F.avg("shots").alias("avg_shots"),
            (F.sum("gf") / F.sum("shots")).alias("shot_conversion"),
            F.avg("yellows").alias("avg_yellows"),
            F.avg(F.when(F.col("venue") == "H", F.col("pts"))).alias("home_ppg"),
            F.avg(F.when(F.col("venue") == "A", F.col("pts"))).alias("away_ppg"),
            F.avg(F.when(F.col("venue") == "H", F.col("win"))).alias("home_win_share"),
            F.avg(F.when(F.col("venue") == "A", F.col("win"))).alias("away_win_share"),
        )
        .withColumn("home_advantage_ppg_delta", F.col("home_ppg") - F.col("away_ppg"))
        .orderBy(F.col("ppg").desc(), F.col("goal_diff").desc())
    )
    club_df = pd.DataFrame([r.asDict() for r in club_sdf.collect()])
    club_df.to_csv(paths.data_dir / "club_summary.csv", index=False)

    # 5. Season On-Pitch Leaders Across All 5 Leagues via PySpark Window Functions (25 Titles)
    season_table = team_matches.groupBy("League", "Season", "club").agg(
        F.count("*").alias("matches"),
        F.sum("pts").alias("points"),
        F.avg("pts").alias("ppg"),
        F.sum("gf").alias("gf"),
        (F.sum("gf") - F.sum("ga")).alias("gd"),
    )
    rank_window = Window.partitionBy("League", "Season").orderBy(
        F.col("points").desc(), F.col("gd").desc(), F.col("gf").desc()
    )
    ranked = season_table.withColumn("rank", F.row_number().over(rank_window))

    champions_sdf = (
        ranked.groupBy("League", "Season")
        .agg(
            F.max(F.when(F.col("rank") == 1, F.col("club"))).alias("leader_on_pitch"),
            F.max(F.when(F.col("rank") == 1, F.col("points"))).alias("leader_points"),
            F.max(F.when(F.col("rank") == 1, F.col("ppg"))).alias("leader_ppg"),
            F.max(F.when(F.col("rank") == 1, F.col("gd"))).alias("leader_gd"),
            F.max(F.when(F.col("rank") == 2, F.col("club"))).alias("runner_up"),
            F.max(F.when(F.col("rank") == 2, F.col("points"))).alias("runner_up_points"),
        )
        .withColumn("title_margin", F.col("leader_points") - F.col("runner_up_points"))
        .orderBy("Season", "League")
    )
    champions_df = pd.DataFrame([r.asDict() for r in champions_sdf.collect()])
    champions_df.to_csv(paths.data_dir / "season_champions.csv", index=False)
    team_matches.unpersist()

    # 6. Exact Scoreline Distribution
    score_sdf = (
        matches.withColumn("scoreline", F.concat_ws("-", F.col("FTHG"), F.col("FTAG")))
        .groupBy("scoreline")
        .agg(F.count("*").alias("matches"))
        .withColumn("share", F.col("matches") / F.lit(float(total_matches)))
        .orderBy(F.col("matches").desc())
        .limit(12)
    )
    score_df = pd.DataFrame([r.asDict() for r in score_sdf.collect()])
    score_df.to_csv(paths.data_dir / "scoreline_distribution.csv", index=False)

    # Derive headline executive KPIs directly from verified DataFrames
    top_goal_league = league_df.loc[league_df["avg_goals"].idxmax()]
    lowest_goal_league = league_df.loc[league_df["avg_goals"].idxmin()]
    top_home_league = league_df.loc[league_df["home_win_share"].idxmax()]
    most_cards_league = league_df.loc[league_df["avg_yellows"].idxmax()]
    cleanest_league = league_df.loc[league_df["avg_yellows"].idxmin()]
    top_conv_league = league_df.loc[league_df["shot_conversion"].idxmax()]
    epl_row = league_df.loc[league_df["League"] == "Premier League"].iloc[0]

    ever_present = club_df[club_df["seasons"] == 5].copy()
    top_ppg_club = ever_present.loc[ever_present["ppg"].idxmax()]
    strongest_fortress = ever_present.loc[ever_present["home_advantage_ppg_delta"].idxmax()]
    best_away = ever_present.loc[ever_present["away_ppg"].idxmax()]
    peak_season_row = season_df.loc[season_df["avg_goals"].idxmax()]
    latest_season_row = season_df.iloc[-1]

    kpis: dict[str, Any] = {
        "total_matches": total_matches,
        "total_goals": int(season_df["total_goals"].sum()),
        "total_leagues": int(len(league_df)),
        "total_seasons": int(len(season_df)),
        "total_clubs": int(len(club_df)),
        "ever_present_clubs": int(len(ever_present)),
        "overall_avg_goals": round(float(matches.agg(F.avg("total_goals")).collect()[0][0]), 2),
        "overall_home_win_pct": round(
            float(matches.agg(F.avg(F.when(F.col("result") == "H", 1.0).otherwise(0.0))).collect()[0][0]) * 100, 1
        ),
        "overall_draw_pct": round(
            float(matches.agg(F.avg(F.when(F.col("result") == "D", 1.0).otherwise(0.0))).collect()[0][0]) * 100, 1
        ),
        "overall_away_win_pct": round(
            float(matches.agg(F.avg(F.when(F.col("result") == "A", 1.0).otherwise(0.0))).collect()[0][0]) * 100, 1
        ),
        "overall_home_gd": round(float(matches.agg(F.avg("home_goal_diff")).collect()[0][0]), 2),
        "overall_avg_shots": round(float(matches.agg(F.avg("total_shots")).collect()[0][0]), 1),
        "overall_shot_conversion_pct": round(
            float(matches.agg(F.sum("total_goals") / F.sum("total_shots")).collect()[0][0]) * 100, 1
        ),
        "overall_avg_yellows": round(float(matches.agg(F.avg("total_yellows")).collect()[0][0]), 2),
        "overall_btts_pct": round(float(matches.agg(F.avg("btts")).collect()[0][0]) * 100, 1),
        "top_goal_league": str(top_goal_league["League"]),
        "top_goal_league_avg": round(float(top_goal_league["avg_goals"]), 2),
        "lowest_goal_league": str(lowest_goal_league["League"]),
        "lowest_goal_league_avg": round(float(lowest_goal_league["avg_goals"]), 2),
        "top_home_league": str(top_home_league["League"]),
        "top_home_league_pct": round(float(top_home_league["home_win_share"]) * 100, 1),
        "most_cards_league": str(most_cards_league["League"]),
        "most_cards_league_avg": round(float(most_cards_league["avg_yellows"]), 2),
        "cleanest_league": str(cleanest_league["League"]),
        "cleanest_league_avg": round(float(cleanest_league["avg_yellows"]), 2),
        "top_conv_league": str(top_conv_league["League"]),
        "top_conv_league_pct": round(float(top_conv_league["shot_conversion"]) * 100, 1),
        "epl_avg_goals": round(float(epl_row["avg_goals"]), 2),
        "epl_home_win_pct": round(float(epl_row["home_win_share"]) * 100, 1),
        "epl_avg_shots": round(float(epl_row["avg_shots"]), 1),
        "peak_season": str(peak_season_row["Season"]),
        "peak_season_avg_goals": round(float(peak_season_row["avg_goals"]), 2),
        "latest_season": str(latest_season_row["Season"]),
        "latest_season_avg_goals": round(float(latest_season_row["avg_goals"]), 2),
        "latest_season_home_win_pct": round(float(latest_season_row["home_win_share"]) * 100, 1),
        "top_ppg_club": str(top_ppg_club["club"]),
        "top_ppg_league": str(top_ppg_club["League"]),
        "top_ppg_value": round(float(top_ppg_club["ppg"]), 2),
        "top_ppg_points": int(top_ppg_club["points"]),
        "strongest_fortress_club": str(strongest_fortress["club"]),
        "strongest_fortress_league": str(strongest_fortress["League"]),
        "strongest_fortress_delta": round(float(strongest_fortress["home_advantage_ppg_delta"]), 2),
        "strongest_fortress_home_ppg": round(float(strongest_fortress["home_ppg"]), 2),
        "strongest_fortress_away_ppg": round(float(strongest_fortress["away_ppg"]), 2),
        "best_away_club": str(best_away["club"]),
        "best_away_league": str(best_away["League"]),
        "best_away_ppg": round(float(best_away["away_ppg"]), 2),
        "most_common_scoreline": str(score_df.iloc[0]["scoreline"]),
        "most_common_scoreline_pct": round(float(score_df.iloc[0]["share"]) * 100, 1),
        "most_common_scoreline_matches": int(score_df.iloc[0]["matches"]),
    }

    matches.unpersist()

    return {
        "kpis": kpis,
        "leagues": league_df.round(4).to_dict(orient="records"),
        "seasons": season_df.round(4).to_dict(orient="records"),
        "league_seasons": ls_df.round(4).to_dict(orient="records"),
        "clubs": club_df.round(4).to_dict(orient="records"),
        "champions": champions_df.round(4).to_dict(orient="records"),
        "scorelines": score_df.round(4).to_dict(orient="records"),
    }
