"""Loads the FIFA 2026 Snapshot CSV files.

Each function reads one CSV from the data/ folder. @st.cache_data makes
Streamlit read each file only once and reuse it, so pages stay fast.
"""
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).parent / "data"


def _read(name: str, date_cols: list[str] | None = None) -> pd.DataFrame:
    df = pd.read_csv(DATA_DIR / name)
    for col in date_cols or []:
        df[col] = pd.to_datetime(df[col]).dt.date
    return df


@st.cache_data
def load_matches() -> pd.DataFrame:
    """104 rows, one per match: results, stage, venue, date."""
    return _read("matches.csv", date_cols=["date"])


@st.cache_data
def load_teams() -> pd.DataFrame:
    """48 rows, one per team: tournament record and final placing."""
    return _read("teams.csv")


def _split_tackles(df: pd.DataFrame) -> pd.DataFrame:
    """The source stores tackles as text like "3 / 1" (tackles made / tackles won).
    Split it into two number columns."""
    parts = df["tackles_made_won"].str.split(" / ", expand=True).astype(int)
    df["tackles_made"] = parts[0]
    df["tackles_won"] = parts[1]
    return df.drop(columns="tackles_made_won")


@st.cache_data
def load_players() -> pd.DataFrame:
    """One row per player who appeared: tournament totals.

    players.csv has a broken tackles column (the per-match "made / won" texts
    were glued together), so tackle totals are rebuilt from player_match_stats.csv.
    """
    players = _read("players.csv").drop(columns="tackles_made_won")
    tackles = load_player_match_stats().groupby("player_id")[["tackles_made", "tackles_won"]].sum()
    return players.join(tackles, on="player_id")


@st.cache_data
def load_player_match_stats() -> pd.DataFrame:
    """One row per player per match. Tackles split into tackles_made and tackles_won."""
    return _split_tackles(_read("player_match_stats.csv", date_cols=["date"]))


@st.cache_data
def load_events() -> pd.DataFrame:
    """Goals, cards and substitutions."""
    return _read("events.csv", date_cols=["date"])


@st.cache_data
def load_shots() -> pd.DataFrame:
    """One row per shot."""
    return _read("shots.csv")


@st.cache_data
def load_passing_network() -> pd.DataFrame:
    """Passes from one player to a team-mate in a match."""
    return _read("passing_network.csv")
