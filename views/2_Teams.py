import pandas as pd
import plotly.express as px
import streamlit as st

import charts
import ui
from data_loader import load_matches, load_player_match_stats, load_shots, load_teams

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
pms = load_player_match_stats()

# Shot totals per team, counted from shots.csv.
shot_totals = shots.groupby("team_id").agg(
    shots_taken=("event_id", "size"), shots_on_tgt=("on_target", "sum")
)
teams = teams.join(shot_totals, on="team_id")
# Passing and running totals per team, added up from every player in every match.
team_pms = pms.groupby("team_id").agg(
    passes_done=("passes_completed", "sum"), passes_tried=("passes_attempted", "sum"),
    distance_m=("total_distance_m", "sum"), regains=("possession_regains", "sum"),
)
teams = teams.join(team_pms, on="team_id")
teams["pass_acc"] = teams["passes_done"] / teams["passes_tried"] * 100
teams["finish_rank"] = teams["finish"].map({f: i for i, f in enumerate(FINISH_ORDER)})
teams = teams.sort_values(["finish_rank", "goal_difference", "goals_for"], ascending=[True, False, False])
team_names = sorted(teams["team"])

# ---------------------------------------------------------------------------
# Cross-filtering: clicking a row in the standings or a flag in "Shots vs goals"
# picks that team for the rest of the page.
# ---------------------------------------------------------------------------
_rows = ui.selected_rows("tm_standings")
_pts = ui.selected_points("tm_scatter")
for clicked in (
    ui.new_value("tm_standings", teams.iloc[_rows[0]]["team"] if _rows else None),
    ui.new_value("tm_scatter", teams.iloc[_pts[0]["point_index"]]["team"]
                 if _pts and _pts[0].get("curve_number", 0) == 0 else None),
):
    if clicked in team_names:
        st.session_state["team_pick"] = clicked
st.session_state.setdefault("team_pick", "Spain")

ui.page_header("48 nations", "Teams", "How every team finished, each team's road through the tournament, and head-to-head comparisons.")

# ---------------------------------------------------------------------------
# 1. Standings
# ---------------------------------------------------------------------------
tot_shots = int(teams["shots_taken"].sum())
ui.kpi_strip([
    ui.kpi("Teams", len(teams), f"{len(matches)} matches played"),
    ui.kpi("Goals scored", int(teams["goals_for"].sum()), f"{teams['goals_for'].mean():.1f} per team"),
    ui.kpi("Shots", f"{tot_shots:,}", f"{tot_shots / len(teams):.0f} per team"),
    ui.kpi("Shot accuracy", ui.fmt_pct(ui.pct(teams["shots_on_tgt"].sum(), tot_shots)), "shots on target",
           ui.pct(teams["shots_on_tgt"].sum(), tot_shots)),
    ui.kpi("Pass accuracy", ui.fmt_pct(ui.pct(teams["passes_done"].sum(), teams["passes_tried"].sum())), "all teams",
           ui.pct(teams["passes_done"].sum(), teams["passes_tried"].sum())),
    ui.kpi("Avg pressures", f"{teams['avg_total_pressures'].mean():.0f}", "per team per match"),
])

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
    on_select="rerun", selection_mode="single-row", key=ui.chart_key("tm_standings"),
    column_config={
        "Flag": st.column_config.ImageColumn("", width="small"),
        "GD": st.column_config.NumberColumn("GD", format="%+d"),
    },
)
st.caption(
    "All 48 teams, best finish first, then by goal difference within each finish. "
    "Matches settled on penalties count as draws in W/D/L. Click a row to focus the page on that team."
)

st.divider()

# ---------------------------------------------------------------------------
# 2. Team path through the tournament
# ---------------------------------------------------------------------------
st.subheader("Road through the tournament")
team = st.selectbox("Pick a team (or click one in the standings or the flag chart)", team_names, key="team_pick")
row = teams[teams["team"] == team].iloc[0]

st.markdown(
    f"<h2 style='margin:4px 0 12px;'>{ui.team_label(row['team'], row['team_id'], '1.1em')}</h2>",
    unsafe_allow_html=True,
)
rank = {c: teams[c].rank(ascending=False, method="min").astype(int) for c in ["goals_for", "pass_acc", "shots_taken"]}
_i = row.name
ui.kpi_strip([
    ui.kpi("Finish", ui.esc(row["finish"].replace("Eliminated: ", "Out in ")), f"{row['matches']} matches played"),
    ui.kpi("Record", f"{row['wins']}-{row['draws']}-{row['losses']}", "won – drawn – lost"),
    ui.kpi("Goals", f"{row['goals_for']}-{row['goals_against']}", f"#{rank['goals_for'][_i]} of 48 for goals scored"),
    ui.kpi("Shots", row["shots_taken"], f"{row['shots_taken'] / row['matches']:.1f} per match · #{rank['shots_taken'][_i]} of 48"),
    ui.kpi("Shot accuracy", ui.fmt_pct(ui.pct(row["shots_on_tgt"], row["shots_taken"])), f"{row['shots_on_tgt']} on target",
           ui.pct(row["shots_on_tgt"], row["shots_taken"])),
    ui.kpi("Pass accuracy", f"{row['pass_acc']:.0f}%", f"#{rank['pass_acc'][_i]} of 48", row["pass_acc"] / 100),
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
# 4. Team stats heatmap
# ---------------------------------------------------------------------------
st.subheader("Team stats heatmap")
HEAT = {
    # column label: (values, format, higher is better?)
    "Goals / match": (teams["goals_for"] / teams["matches"], ".2f", True),
    "Conceded / match": (teams["goals_against"] / teams["matches"], ".2f", False),
    "Shots / match": (teams["shots_taken"] / teams["matches"], ".1f", True),
    "Shot accuracy %": (teams["shots_on_tgt"] / teams["shots_taken"] * 100, ".0f", True),
    "Goals per 10 shots": (teams["goals_for"] / teams["shots_taken"] * 10, ".1f", True),
    "Pass accuracy %": (teams["pass_acc"], ".0f", True),
    "Pressures / match": (teams["avg_total_pressures"], ".0f", True),
    "Forced turnovers": (teams["avg_forced_turnovers"], ".0f", True),
    "Win-back time (s)": (teams["avg_ball_recovery_time_s"], ".1f", False),
    "Km run / match": (teams["distance_m"] / 1000 / teams["matches"], ".0f", True),
}
heat_vals = pd.DataFrame({k: v[0].values for k, v in HEAT.items()}, index=teams["team"].values)
heat_pct = pd.DataFrame({k: v[0].rank(pct=True, ascending=v[2]).values * 100 for k, v in HEAT.items()},
                        index=teams["team"].values)
st.plotly_chart(
    charts.percentile_heatmap(heat_vals, heat_pct, {k: v[1] for k, v in HEAT.items()}, height=1150,
                              highlight_row=team),
    width="stretch", config={"displayModeBar": False},
)
st.caption(
    f"Every team (best finish at the top) against ten stats. Red is among the best in the tournament, dark navy among "
    f"the lowest. For goals conceded and win-back time, lower is better, so those are coloured the other way round. "
    f"{team} is outlined in white."
)

st.divider()

# ---------------------------------------------------------------------------
# 5. Shots vs goals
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
fig_sc.update_traces(marker=dict(size=26, opacity=0),  # invisible, just for hovering and clicking
                     selected=dict(marker=dict(opacity=0)), unselected=dict(marker=dict(opacity=0)))
_sel = teams[teams["team"] == team].iloc[0]
fig_sc.add_scatter(x=[_sel["shots_taken"]], y=[_sel["goals_for"]], mode="markers", hoverinfo="skip", showlegend=False,
                   marker=dict(size=44, color="rgba(0,0,0,0)", line=dict(color=ui.WHITE, width=3)))
# Each team is drawn as its flag
x_span = teams["shots_taken"].max() - teams["shots_taken"].min()
y_span = teams["goals_for"].max() - teams["goals_for"].min()
for _, t in teams.iterrows():
    fig_sc.add_layout_image(
        source=ui.flag_data_uri(t["team_id"]), xref="x", yref="y", x=t["shots_taken"], y=t["goals_for"],
        sizex=x_span * 0.045, sizey=y_span * 0.06, xanchor="center", yanchor="middle", sizing="contain", layer="above",
    )
ui.style_chart(fig_sc, height=560, xaxis_title="Shots taken (tournament total)", yaxis_title="Goals scored (tournament total)",
               clickmode="event+select", dragmode=False)
st.plotly_chart(fig_sc, width="stretch", on_select="rerun", selection_mode="points", config={"displayModeBar": False}, key=ui.chart_key("tm_scatter"))
st.caption(
    "Each flag is a team (hover for the name and finish). "
    "Teams higher up turned more of their shots into goals. The white ring marks the team you picked; "
    "click any flag to pick that team instead."
)

ui.footer()
