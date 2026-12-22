import pandas as pd
from nba_api.stats.endpoints import leaguegamelog
from pathlib import Path

def fetch_player_game_logs(season: str) -> pd.DataFrame:
    response = leaguegamelog.LeagueGameLog(
        season=season,
        season_type_all_star="Regular Season",
        player_or_team_abbreviation="P",
        timeout=30
    )

    df = response.get_data_frames()[0]

    return df

def clean_player_game_logs(df: pd.DataFrame) -> pd.DataFrame:

    columns = [
        "SEASON_ID",
        "PLAYER_ID",
        "PLAYER_NAME",
        "TEAM_ID",
        "TEAM_ABBREVIATION",
        "GAME_ID",
        "GAME_DATE",
        "MATCHUP",
        "WL",
        "MIN",
        "FGM",
        "FGA",
        "FG3M",
        "FG3A",
        "FTM",
        "FTA",
        "OREB",
        "DREB",
        "REB",
        "AST",
        "STL",
        "BLK",
        "TOV",
        "PF",
        "PTS",
        "PLUS_MINUS"
    ]

    df = df[columns].copy()

    df.columns = df.columns.str.lower()

    df["game_date"] = pd.to_datetime(df["game_date"])

    df = df.sort_values(
        by=["player_id", "game_date", "game_id"]
    ).reset_index(drop=True)

    return df



if __name__ == "__main__":
    file_path = Path("data/raw/player_game_log_2025_26.csv")

    if file_path.exists():
        print("Loading existing NBA data...")

        raw_df = pd.read_csv(
            file_path,
            dtype={"GAME_ID": str, "SEASON_ID": str}
        )

    else:
        print("Fetching NBA data from API...")

        raw_df = fetch_player_game_logs("2025-26")

        file_path.parent.mkdir(parents=True, exist_ok=True)

        raw_df.to_csv(file_path, index=False)

    clean_df = clean_player_game_logs(raw_df)

    clean_df = clean_player_game_logs(raw_df)

    print(clean_df.head().to_string(index=False))
    print(clean_df.shape)
    print(clean_df.columns.tolist())
    clean_df.info()

    print(clean_df.isna().sum())
    print(clean_df.duplicated(subset=["player_id", "game_id"]).sum())

    print(clean_df["player_id"].nunique())
    print(clean_df["game_id"].nunique())

    jokic = clean_df[clean_df["player_id"] == 203999]

    print(jokic[["game_date", "matchup", "min", "reb"]].to_string(index=False))

    print(
        clean_df.nlargest(10, "reb")[
            ["player_name", "game_date", "matchup", "min", "reb"]
        ]
    )

    # Top 10 players by avg rebounds (min 20 games)
    averages = clean_df.groupby("player_id").agg(
        player_name=("player_name", "first"),
        games=("game_id", "nunique"),
        avg_rebounds=("reb", "mean")
    )

    print(
        averages[averages["games"] >= 20].nlargest(10, "avg_rebounds")
    )