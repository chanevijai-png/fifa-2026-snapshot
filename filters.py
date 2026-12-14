"""Sidebar filters shared by every page.

The filter widgets are drawn in app.py, which runs on every page, so the
choices stay put when you switch pages. Pages call current() to read them and
the helpers below to cut the data down.
"""
from dataclasses import dataclass
from datetime import date

import pandas as pd
import streamlit as st

import ui
from data_loader import load_matches, load_player_match_stats, load_players, load_teams

STAGES = ["All stages", "Group stage", "Knockout rounds"]
POSITIONS = {"GK": "Goalkeeper", "DF": "Defender", "MF": "Midfielder", "FW": "Forward"}
PLAYERS_PAGE = "views/3_Players.py"
TEAMS_PAGE = "views/2_Teams.py"


@dataclass
class Filters:
    stage: str
    groups: list[str]
    teams: list[str]          # team names
    positions: list[str]      # GK / DF / MF / FW
    start: date
    end: date
    full_range: bool          # True when the date range is the whole tournament

    @property
    def active(self) -> bool:
        return bool(self.stage != STAGES[0] or self.groups or self.teams or self.positions or not self.full_range)


@st.cache_data
def team_groups() -> dict[str, str]:
    """Team name -> its group letter label, from the group-stage matches."""
    m = load_matches()
    g = m[m["stage"] == "Group stage"]
    pairs = pd.concat([g[["home_team", "group_name"]].set_axis(["team", "group"], axis=1),
                       g[["away_team", "group_name"]].set_axis(["team", "group"], axis=1)])
    return dict(zip(pairs["team"], pairs["group"]))


@st.cache_data
def player_labels() -> list[str]:
    p = load_players()
    return sorted(p["player_name"] + " (" + p["team"] + ")")


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
def _go_to_player() -> None:
    choice = st.session_state.get("flt_player_search")
    if choice:
        st.session_state["profile_pick"] = choice
        st.session_state["__goto"] = PLAYERS_PAGE
    st.session_state["flt_player_search"] = None


def _reset() -> None:
    m = load_matches()
    st.session_state["flt_stage"] = STAGES[0]
    st.session_state["flt_groups"] = []
    st.session_state["flt_teams"] = []
    st.session_state["flt_positions"] = []
    st.session_state["flt_dates"] = (m["date"].min(), m["date"].max())


def _go(page: str) -> None:
    st.session_state["__goto"] = page


def render_sidebar() -> None:
    """Draw the filter panel. Called once per run from app.py."""
    matches = load_matches()
    first, last = matches["date"].min(), matches["date"].max()
    team_names = sorted(load_teams()["team"])
    groups = sorted(set(team_groups().values()))
    labels = player_labels()

    with st.sidebar:
        st.selectbox(
            "🔎 Find a player", labels, index=None, key="flt_player_search",
            placeholder="Type a name…", on_change=_go_to_player,
            help="Pick a player to open their profile on the Players page.",
        )

        st.markdown("<div style='font-weight:700; margin:10px 0 2px;'>Filters</div>", unsafe_allow_html=True)
        st.radio("Stage", STAGES, key="flt_stage", horizontal=False)
        st.multiselect("Group", groups, key="flt_groups", placeholder="All groups",
                       help="Shows the teams drawn in these groups, in every round they played.")
        st.multiselect("Team", team_names, key="flt_teams", placeholder="All teams")
        st.multiselect("Position", list(POSITIONS), format_func=lambda p: POSITIONS[p], key="flt_positions",
                       placeholder="All positions", help="Applies to player stats.")
        st.session_state.setdefault("flt_dates", (first, last))
        st.slider("Dates", min_value=first, max_value=last, key="flt_dates", format="D MMM")
        st.button("Reset filters", on_click=_reset, width="stretch")

        st.markdown("<div style='font-weight:700; margin:14px 0 2px;'>Compare</div>", unsafe_allow_html=True)
        with st.expander("Two players"):
            p = load_players()
            top = (p.sort_values(["goals", "shots"], ascending=[False, True]).iloc[0])
            top_label = f"{top['player_name']} ({top['team']})"
            messi = next((l for l in labels if l.startswith("Lionel Messi")), labels[0])
            st.selectbox("Player A", labels, index=labels.index(messi), key="cmp_pa")
            st.selectbox("Player B", labels, index=labels.index(top_label), key="cmp_pb")
            st.button("Compare players", on_click=_go, args=(PLAYERS_PAGE,), width="stretch")
        with st.expander("Two teams"):
            st.selectbox("Team A", team_names, index=team_names.index("Spain"), key="cmp_ta")
            st.selectbox("Team B", team_names, index=team_names.index("Argentina"), key="cmp_tb")
            st.button("Compare teams", on_click=_go, args=(TEAMS_PAGE,), width="stretch")

    goto = st.session_state.pop("__goto", None)
    if goto:
        st.switch_page(goto)


# ---------------------------------------------------------------------------
# Reading and applying the filters
# ---------------------------------------------------------------------------
def current() -> Filters:
    m = load_matches()
    first, last = m["date"].min(), m["date"].max()
    start, end = st.session_state.get("flt_dates", (first, last))
    return Filters(
        stage=st.session_state.get("flt_stage", STAGES[0]),
        groups=list(st.session_state.get("flt_groups", [])),
        teams=list(st.session_state.get("flt_teams", [])),
        positions=list(st.session_state.get("flt_positions", [])),
        start=start, end=end, full_range=(start == first and end == last),
    )


def focus_teams(f: Filters) -> set[str] | None:
    """The teams picked by the Team and Group filters, or None when neither is set."""
    chosen: set[str] = set(f.teams)
    if f.groups:
        in_groups = {t for t, g in team_groups().items() if g in f.groups}
        chosen = (chosen & in_groups) if f.teams else in_groups
    return chosen if (f.teams or f.groups) else None


def filter_matches(matches: pd.DataFrame, f: Filters) -> pd.DataFrame:
    """Matches in the chosen stage and dates that involve a chosen team (if any)."""
    out = matches[(matches["date"] >= f.start) & (matches["date"] <= f.end)]
    if f.stage == "Group stage":
        out = out[out["stage"] == "Group stage"]
    elif f.stage == "Knockout rounds":
        out = out[out["stage"] != "Group stage"]
    teams = focus_teams(f)
    if teams is not None:
        out = out[out["home_team"].isin(teams) | out["away_team"].isin(teams)]
    return out


def filter_team_rows(df: pd.DataFrame, f: Filters, team_col: str = "team") -> pd.DataFrame:
    """Keep rows (shots, player stats…) that belong to a chosen team, if any team filter is set."""
    teams = focus_teams(f)
    return df if teams is None else df[df[team_col].isin(teams)]


def filtered_players(f: Filters) -> pd.DataFrame:
    """Player tournament totals rebuilt from match-by-match stats, so they follow every filter."""
    pms = load_player_match_stats()
    ids = set(filter_matches(load_matches(), f)["match_id"])
    pm = filter_team_rows(pms[pms["match_id"].isin(ids)], f)
    base = load_players()[["player_id", "player_name", "team", "team_id", "position"]]
    if f.positions:
        base = base[base["position"].isin(f.positions)]
    agg = pm.groupby("player_id").agg(
        appearances=("match_id", "nunique"), starts=("is_starter", "sum"),
        goals=("goals", "sum"), shots=("shots", "sum"), shots_on_target=("shots_on_target", "sum"),
        yellow_cards=("yellow_cards", "sum"), red_cards=("red_cards", "sum"),
        passes_attempted=("passes_attempted", "sum"), passes_completed=("passes_completed", "sum"),
        line_breaks_completed=("line_breaks_completed", "sum"), take_ons=("take_ons", "sum"),
        ball_progressions=("ball_progressions", "sum"), interceptions=("interceptions", "sum"),
        possession_regains=("possession_regains", "sum"), sprints_zone4_5=("sprints_zone4_5", "sum"),
        top_speed_kmh=("top_speed_kmh", "max"), total_distance_m=("total_distance_m", "sum"),
        tackles_made=("tackles_made", "sum"), tackles_won=("tackles_won", "sum"),
    )
    out = base.join(agg, on="player_id", how="inner").reset_index(drop=True)
    out["total_distance_km"] = out.pop("total_distance_m") / 1000
    out["distance_per_match_km"] = out["total_distance_km"] / out["appearances"]
    out["pass_completion_pct"] = (out["passes_completed"] / out["passes_attempted"] * 100).where(
        out["passes_attempted"] > 0)
    return out


def banner(f: Filters, note: str = "") -> None:
    """A line under the page title saying which filters are on."""
    if not f.active:
        return
    chips = []
    if f.stage != STAGES[0]:
        chips.append(f.stage)
    chips += f.groups + f.teams + [POSITIONS[p] + "s" for p in f.positions]
    if not f.full_range:
        chips.append(f"{f.start:%d %b} – {f.end:%d %b}")
    html_chips = " ".join(f"<span class='filter-chip'>{ui.esc(c)}</span>" for c in chips)
    c1, c2 = st.columns([5, 1])
    c1.markdown(f"🎛️ Sidebar filters: {html_chips}"
                + (f"<div style='color:{ui.MUTED}; font-size:0.8rem; margin-top:4px;'>{ui.esc(note)}</div>" if note else ""),
                unsafe_allow_html=True)
    c2.button("Reset filters", on_click=_reset, key="reset_banner", width="stretch")
