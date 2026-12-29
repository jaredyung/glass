import time
from pathlib import Path

import pandas as pd

from src.ingestion.nba_data import (
    fetch_player_game_logs,
    clean_player_game_logs
)

from src.database import (
    get_connection,
    initialize_database,
    insert_player_game_logs
)

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

SEASONS = [
    "2021-22",
    "2022-23",
    "2023-24",
    "2024-25",
    "2025-26",
    "2026-27"
]

CURRENT_SEASON = "2026-27"

def load_season_data(
        season:str,
        refresh: bool = False
) -> pd.DataFrame:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    season_label = season.replace("-", "_")

    file_path = DATA_DIR / f"player_game_log_{season_label}.csv"

    if file_path.exists() and not refresh:
        print(f"Loading cached data for {season}...")

        df = pd.read_csv(
            file_path,
            dtype={"GAME_ID": str, "SEASON_ID": str}
        )

    else:
        print(f"Fetching NBA data for {season}...")

        df = fetch_player_game_logs(season)

        if df.empty:
            raise ValueError(f"No data returned for {season}.")

        df.to_csv(file_path, index=False)

        time.sleep(2)

    return df

def run_pipeline(seasons: list[str]) -> None:

    with get_connection() as conn:
        initialize_database(conn)

        for season in seasons:

            print(f"\nProcessing {season} season...")

            raw_df = load_season_data(
                season,
                refresh=(season == CURRENT_SEASON)
            )

            clean_df = clean_player_game_logs(raw_df)

            insert_player_game_logs(conn, clean_df)

            print(
                f"Successfully processed "
                f"{len(clean_df):,} records for {season}."
            )

        print("\nPipeline completed successfully.")

        print("\nDatabase summary by season:")

        summary = conn.execute("""
            SELECT
                season_id,
                COUNT(*) AS total_records,
                COUNT(DISTINCT player_id) AS unique_players,
                COUNT(DISTINCT game_id) AS unique_games,
                MIN(game_date) AS first_game,
                MAX(game_date) AS last_game
            FROM player_game_logs
            GROUP BY season_id
            ORDER BY season_id
        """).fetch_df()

        print(summary.to_string(index=False))

        total = conn.execute("""
            SELECT COUNT(*)
            FROM player_game_logs
        """).fetchone()[0]

        print(f"\nTotal database records: {total:,}")


if __name__ == "__main__":
    run_pipeline(SEASONS)