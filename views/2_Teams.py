import pandas as pd
import plotly.express as px
import streamlit as st

import ui
from data_loader import load_matches, load_shots, load_teams

# Best finish first. Used to sort the standings.
FINISH_ORDER = [
    "Champion",
    "Runner-up",
    "Third place",
    "Fourth place",
    "Eliminated: Quarter-final",
    "Eliminated: Round of 16",
    "Eliminated: Round of 32",
    "Eliminated: Group stage",
]

teams = load_teams()
matches = load_matches()
shots = load_shots()

# Shot totals per team, counted from shots.csv.
shot_totals = shots.groupby("team_id").agg(
    shots_taken=("event_id", "size"), shots_on_tgt=("on_target", "sum")
)
teams = teams.join(shot_totals, on="team_id")
teams["finish_rank"] = teams["finish"].map({f: i for i, f in enumerate(FINISH_ORDER)})
teams = teams.sort_values(["finish_rank", "goal_difference", "goals_for"], ascending=[True, False, False])
team_names = sorted(teams["team"])

ui.page_header("48 nations", "Teams", "How every team finished, each team's road through the tournament, and head-to-head comparisons.")

# ---------------------------------------------------------------------------
# 1. Standings
# ---------------------------------------------------------------------------
st.subheader("Final standings")
standings = teams[
    ["finish", "team", "matches", "wins", "draws", "losses", "goals_for", "goals_against", "goal_difference"]
].rename(
    columns={
        "finish": "Finish", "team": "Team", "matches": "Played", "wins": "W", "draws": "D",
        "losses": "L", "goals_for": "GF", "goals_against": "GA", "goal_difference": "GD",
    }
)
standings.insert(0, "#", range(1, len(standings) + 1))
standings.insert(2, "Flag", teams["team_id"].map(ui.flag_data_uri).values)
st.dataframe(
    standings, hide_index=True, width="stretch", height=460,
    column_config={
        "Flag": st.column_config.ImageColumn("", width="small"),
        "GD": st.column_config.NumberColumn("GD", format="%+d"),
    },
)
st.caption(
    "All 48 teams, best finish first, then by goal difference within each finish. "
    "Matches settled on penalties count as draws in W/D/L."
)

st.divider()

# ---------------------------------------------------------------------------
# 2. Team path through the tournament
# ---------------------------------------------------------------------------
st.subheader("Road through the tournament")
team = st.selectbox("Pick a team", team_names, index=team_names.index("Spain"))
row = teams[teams["team"] == team].iloc[0]

st.markdown(
    f"<h2 style='margin:4px 0 12px;'>{ui.team_label(row['team'], row['team_id'], '1.1em')}</h2>",
    unsafe_allow_html=True,
)
ui.metric_row([
    ui.metric_card("🏁", "Finish", ui.esc(row["finish"].replace("Eliminated: ", "Out in ")), f"{row['matches']} matches played"),
    ui.metric_card("📋", "Record", f"{row['wins']}-{row['draws']}-{row['losses']}", "won – drawn – lost"),
    ui.metric_card("⚽", "Goals", f"{row['goals_for']}-{row['goals_against']}", f"goal difference {row['goal_difference']:+d}"),
    ui.metric_card("🎯", "Shots", row["shots_taken"], f"{row['shots_on_tgt']} on target"),
])
st.write("")


def team_view(m: pd.Series, team_id: str) -> dict:
    """Turn a match row into this team's point of view: opponent, score, outcome."""
    home = m["home_team_id"] == team_id
    gf, ga = (m["home_score"], m["away_score"]) if home else (m["away_score"], m["home_score"])
    opponent = m["away_team"] if home else m["home_team"]
    opponent_id = m["away_team_id"] if home else m["home_team_id"]
    if m["winner"] == m["home_team" if home else "away_team"]:
        outcome = "Won on penalties" if m["went_to_penalties"] else "Won"
    elif pd.isna(m["winner"]) or m["winner"] == "" or m["winner"] == "Draw":
        outcome = "Draw"
    else:
        outcome = "Lost on penalties" if m["went_to_penalties"] else "Lost"
    return {
        "Date": m["date"], "Stage": m["stage"] if m["stage"] != "Group stage" else m["group_name"],
        "Flag": ui.flag_data_uri(opponent_id), "Opponent": opponent, "Score": f"{gf}-{ga}", "Outcome": outcome, "Venue": m["venue"],
    }


team_matches = matches[(matches["home_team_id"] == row["team_id"]) | (matches["away_team_id"] == row["team_id"])]
path = pd.DataFrame([team_view(m, row["team_id"]) for _, m in team_matches.sort_values("date").iterrows()])
st.dataframe(
    path, hide_index=True, width="stretch",
    column_config={"Flag": st.column_config.ImageColumn("", width="small")},
)
st.caption(f"Every match {team} played, in date order. The score shows {team}'s goals first.")

st.divider()

# ---------------------------------------------------------------------------
# 3. Compare two teams
# ---------------------------------------------------------------------------
st.subheader("Compare two teams")
c1, c2 = st.columns(2)
team_a = c1.selectbox("Team A", team_names, index=team_names.index("Spain"))
team_b = c2.selectbox("Team B", team_names, index=team_names.index("Argentina"))
_ida = teams.loc[teams["team"] == team_a, "team_id"].iloc[0]
_idb = teams.loc[teams["team"] == team_b, "team_id"].iloc[0]
st.markdown(
    f"<div style='text-align:center; font-family:Space Grotesk,sans-serif; font-size:1.6rem; font-weight:700; margin:8px 0;'>"
    f"<span style='color:{ui.RED};'>{ui.team_label(team_a, _ida)}</span>"
    f"<span style='color:{ui.MUTED}; margin:0 14px;'>vs</span>"
    f"<span style='color:{ui.BLUE};'>{ui.team_label(team_b, _idb)}</span></div>",
    unsafe_allow_html=True,
)

STATS = {
    "goals_for": "Goals for",
    "goals_against": "Goals against",
    "shots_taken": "Shots",
    "shots_on_tgt": "Shots on target",
    "avg_total_pressures": "Avg pressures per match",
    "avg_forced_turnovers": "Avg forced turnovers per match",
}
compare = (
    teams[teams["team"].isin([team_a, team_b])]
    .melt(id_vars="team", value_vars=list(STATS), var_name="stat", value_name="value")
)
compare["stat"] = compare["stat"].map(STATS)
fig_cmp = px.bar(
    compare,
    x="stat",
    y="value",
    color="team",
    barmode="group",
    text="value",
    category_orders={"stat": list(STATS.values()), "team": [team_a, team_b]},
    color_discrete_sequence=[ui.RED, ui.BLUE],
    labels={"stat": "Statistic", "value": "Value", "team": "Team"},
)
fig_cmp.update_traces(texttemplate="%{text:.4~g}", textposition="outside")
ui.style_chart(fig_cmp, xaxis_title="Statistic", yaxis_title="Value", bargap=0.25)
st.plotly_chart(fig_cmp, width="stretch")
st.caption(
    f"{team_a} and {team_b} side by side. Goals and shots are tournament totals, so teams that played more "
    "matches have higher numbers. Pressures and forced turnovers are averages per match."
)

st.divider()

# ---------------------------------------------------------------------------
# 4. Shots vs goals
# ---------------------------------------------------------------------------
st.subheader("Shots vs goals")
fig_sc = px.scatter(
    teams,
    x="shots_taken",
    y="goals_for",
    hover_name="team",
    hover_data={"finish": True, "matches": True},
    labels={"shots_taken": "Shots taken", "goals_for": "Goals scored", "finish": "Finish", "matches": "Matches"},
    color_discrete_sequence=[ui.RED],
)
fig_sc.update_traces(marker=dict(size=26, opacity=0))  # invisible, just for hovering
# Each team is drawn as its flag
x_span = teams["shots_taken"].max() - teams["shots_taken"].min()
y_span = teams["goals_for"].max() - teams["goals_for"].min()
for _, t in teams.iterrows():
    fig_sc.add_layout_image(
        source=ui.flag_data_uri(t["team_id"]), xref="x", yref="y", x=t["shots_taken"], y=t["goals_for"],
        sizex=x_span * 0.045, sizey=y_span * 0.06, xanchor="center", yanchor="middle", sizing="contain", layer="above",
    )
ui.style_chart(fig_sc, height=560, xaxis_title="Shots taken (tournament total)", yaxis_title="Goals scored (tournament total)")
st.plotly_chart(fig_sc, width="stretch")
st.caption(
    "Each flag is a team (hover for the name and finish). "
    "Teams higher up turned more of their shots into goals."
)

ui.footer()
