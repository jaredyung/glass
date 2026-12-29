from pathlib import Path

import duckdb
import pandas as pd

from src.ingestion.nba_data import clean_player_game_logs


DB_PATH = Path(__file__).resolve().parents[1] / "glass.duckdb"


def get_connection() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(DB_PATH))


def initialize_database(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS player_game_logs (
            season_id VARCHAR NOT NULL,
            player_id INTEGER NOT NULL,
            player_name VARCHAR NOT NULL,
            team_id BIGINT NOT NULL,
            team_abbreviation VARCHAR NOT NULL,
            game_id VARCHAR NOT NULL,
            game_date DATE NOT NULL,
            matchup VARCHAR NOT NULL,
            wl VARCHAR,
            min DOUBLE,
            fgm INTEGER,
            fga INTEGER,
            fg3m INTEGER,
            fg3a INTEGER,
            ftm INTEGER,
            fta INTEGER,
            oreb INTEGER,
            dreb INTEGER,
            reb INTEGER,
            ast INTEGER,
            stl INTEGER,
            blk INTEGER,
            tov INTEGER,
            pf INTEGER,
            pts INTEGER,
            plus_minus INTEGER,

            PRIMARY KEY (player_id, game_id)
        )
    """)

    # Ensure existing databases include the fta column
    conn.execute("""
        ALTER TABLE player_game_logs
        ADD COLUMN IF NOT EXISTS fta INTEGER
    """)


def insert_player_game_logs(
    conn: duckdb.DuckDBPyConnection,
    df: pd.DataFrame
) -> None:

    if df.empty:
        raise ValueError("No player game logs to insert.")

    if df.duplicated(subset=["player_id", "game_id"]).any():
        raise ValueError("Duplicate player-game records detected.")

    conn.register("incoming_logs", df)

    try:
        conn.execute("""
            INSERT OR REPLACE INTO player_game_logs BY NAME
            SELECT * FROM incoming_logs
        """)
    finally:
        conn.unregister("incoming_logs")


if __name__ == "__main__":

    # Locate raw NBA data
    file_path = (
        DB_PATH.parent
        / "data"
        / "raw"
        / "player_game_log_2025_26.csv"
    )

    # Load raw data
    raw_df = pd.read_csv(
        file_path,
        dtype={"GAME_ID": str, "SEASON_ID": str}
    )

    # Clean and standardize data
    clean_df = clean_player_game_logs(raw_df)

    # Initialize database and insert records
    with get_connection() as conn:

        initialize_database(conn)

        insert_player_game_logs(conn, clean_df)

        print("Player game logs loaded successfully.")

        # Display database summary
        print("\nDatabase summary:")

        print(conn.execute("""
            SELECT
                COUNT(*) AS total_records,
                COUNT(DISTINCT player_id) AS unique_players,
                COUNT(DISTINCT game_id) AS unique_games,
                MIN(game_date) AS first_game,
                MAX(game_date) AS last_game
            FROM player_game_logs
        """).fetchdf().to_string(index=False))