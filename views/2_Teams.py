import pandas as pd
import plotly.express as px
import streamlit as st

import dataclasses

import charts
import filters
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

base_teams = load_teams()
matches = load_matches()
shots = load_shots()
pms = load_player_match_stats()

# ---------------------------------------------------------------------------
# Sidebar filters. Stage and dates decide which matches count; team and group
# decide which teams are listed. Stats are rebuilt from the matches that count.
# ---------------------------------------------------------------------------
flt = filters.current()
fm_all = filters.filter_matches(matches, dataclasses.replace(flt, teams=[], groups=[]))
fm = filters.filter_matches(matches, flt)


def team_stats(fmatches: pd.DataFrame) -> pd.DataFrame:
    """Played, W/D/L, goals, shots, passing and running for each team, over the given matches."""
    sides = pd.concat([
        fmatches.assign(team=fmatches["home_team"], team_id=fmatches["home_team_id"],
                        gf=fmatches["home_score"], ga=fmatches["away_score"]),
        fmatches.assign(team=fmatches["away_team"], team_id=fmatches["away_team_id"],
                        gf=fmatches["away_score"], ga=fmatches["home_score"]),
    ])
    # Same rule as teams.csv: a penalty shootout counts as a win for the winner and a loss for the loser.
    sides["w"] = (sides["winner"] == sides["team"]).astype(int)
    sides["d"] = (sides["winner"] == "Draw").astype(int)
    sides["l"] = 1 - sides["w"] - sides["d"]
    rec = sides.groupby(["team", "team_id"], as_index=False).agg(
        matches=("match_id", "size"), wins=("w", "sum"), draws=("d", "sum"), losses=("l", "sum"),
        goals_for=("gf", "sum"), goals_against=("ga", "sum"),
    )
    rec["goal_difference"] = rec["goals_for"] - rec["goals_against"]
    ids = set(fmatches["match_id"])
    sh = shots[shots["match_id"].isin(ids)].groupby("team_id").agg(
        shots_taken=("event_id", "size"), shots_on_tgt=("on_target", "sum"))
    pm = pms[pms["match_id"].isin(ids)].groupby("team_id").agg(
        passes_done=("passes_completed", "sum"), passes_tried=("passes_attempted", "sum"),
        distance_m=("total_distance_m", "sum"), regains=("possession_regains", "sum"))
    out = rec.join(sh, on="team_id").join(pm, on="team_id").fillna({"shots_taken": 0, "shots_on_tgt": 0})
    out[["shots_taken", "shots_on_tgt"]] = out[["shots_taken", "shots_on_tgt"]].astype(int)
    out["pass_acc"] = out["passes_done"] / out["passes_tried"] * 100
    # Final placing and the pressing numbers only exist for the whole tournament.
    keep = ["team_id", "finish", "furthest_stage", "avg_total_pressures", "avg_forced_turnovers", "avg_ball_recovery_time_s"]
    out = out.merge(base_teams[keep], on="team_id", how="left")
    out["finish_rank"] = out["finish"].map({f: i for i, f in enumerate(FINISH_ORDER)})
    return out.sort_values(["finish_rank", "goal_difference", "goals_for"], ascending=[True, False, False]).reset_index(drop=True)


all_teams = team_stats(fm_all)
focus = filters.focus_teams(flt)
teams = all_teams if focus is None else all_teams[all_teams["team"].isin(focus)].reset_index(drop=True)
matches = fm
if teams.empty:
    ui.page_header("48 nations", "Teams", "")
    filters.banner(flt)
    st.warning("No teams fit the sidebar filters. Try widening the dates or clearing a filter.")
    st.stop()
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
if st.session_state.get("team_pick") not in team_names:
    st.session_state["team_pick"] = "Spain" if "Spain" in team_names else teams.iloc[0]["team"]

ui.page_header("48 nations", "Teams", "How every team finished, each team's road through the tournament, and head-to-head comparisons.")
filters.banner(flt, "Goals, shots, passing and running cover only the matches in your filters. "
                    "Final placing and pressing numbers are for the whole tournament.")

# ---------------------------------------------------------------------------
# 1. Standings
# ---------------------------------------------------------------------------
tot_shots = int(teams["shots_taken"].sum())
ui.kpi_strip([
    ui.kpi("Teams", len(teams), f"{len(fm)} matches in your filters"),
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
    standings, hide_index=True, width="stretch", height=min(460, 40 + 35 * len(standings)),
    on_select="rerun", selection_mode="single-row", key=ui.chart_key("tm_standings"),
    column_config={
        "Flag": st.column_config.ImageColumn("", width="small"),
        "GD": st.column_config.NumberColumn("GD", format="%+d"),
    },
)
st.caption(
    f"{len(teams)} team{'s' if len(teams) != 1 else ''}, best finish first, then by goal difference within each finish. "
    "A penalty shootout counts as a win or a loss in W/D/L. Click a row to focus the page on that team."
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
# Ranks are against every team that played in the filtered matches.
rank = {c: dict(zip(all_teams["team"], all_teams[c].rank(ascending=False, method="min").fillna(len(all_teams)).astype(int)))
        for c in ["goals_for", "pass_acc", "shots_taken"]}
_i = row["team"]
_n = len(all_teams)
ui.kpi_strip([
    ui.kpi("Finish", ui.esc(row["finish"].replace("Eliminated: ", "Out in ")), f"{row['matches']} matches played"),
    ui.kpi("Record", f"{row['wins']}-{row['draws']}-{row['losses']}", "won – drawn – lost"),
    ui.kpi("Goals", f"{row['goals_for']}-{row['goals_against']}", f"#{rank['goals_for'][_i]} of {_n} for goals scored"),
    ui.kpi("Shots", row["shots_taken"], f"{row['shots_taken'] / row['matches']:.1f} per match · #{rank['shots_taken'][_i]} of {_n}"),
    ui.kpi("Shot accuracy", ui.fmt_pct(ui.pct(row["shots_on_tgt"], row["shots_taken"])), f"{row['shots_on_tgt']} on target",
           ui.pct(row["shots_on_tgt"], row["shots_taken"])),
    ui.kpi("Pass accuracy", f"{row['pass_acc']:.0f}%", f"#{rank['pass_acc'][_i]} of {_n}", row["pass_acc"] / 100),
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
        "Flag": ui.flag_data_uri(opponent_id), "Opponent": opponent, "Score": f"{gf}-{ga}", "Outcome": outcome,
        "Stadium": ui.stadium_thumb_uri(m["venue"]), "Venue": m["venue"],
    }


team_matches = matches[(matches["home_team_id"] == row["team_id"]) | (matches["away_team_id"] == row["team_id"])]
path = pd.DataFrame([team_view(m, row["team_id"]) for _, m in team_matches.sort_values("date").iterrows()])
st.dataframe(
    path, hide_index=True, width="stretch",
    column_config={"Flag": st.column_config.ImageColumn("", width="small"),
                   "Stadium": st.column_config.ImageColumn("Stadium", width="small")},
)
st.caption(f"Every match {team} played within your filters, in date order. The score shows {team}'s goals first.")

st.divider()

# ---------------------------------------------------------------------------
# 3. Compare two teams
# ---------------------------------------------------------------------------
st.subheader("Compare two teams")
team_a = st.session_state.get("cmp_ta", "Spain")
team_b = st.session_state.get("cmp_tb", "Argentina")
st.caption("👈 Pick the two teams in the sidebar under **Compare → Two teams**.")
_ida = base_teams.loc[base_teams["team"] == team_a, "team_id"].iloc[0]
_idb = base_teams.loc[base_teams["team"] == team_b, "team_id"].iloc[0]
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
    all_teams[all_teams["team"].isin([team_a, team_b])]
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
    f"{team_a} and {team_b} side by side. Goals and shots are totals over the matches in your filters, so teams that played more "
    "matches have higher numbers. Pressures and forced turnovers are averages per match."
)

st.divider()

# ---------------------------------------------------------------------------
# 4. Team stats heatmap
# ---------------------------------------------------------------------------
st.subheader("Team stats heatmap")
HEAT = {
    # column label: (values, format, higher is better?)
    "Goals / match": (all_teams["goals_for"] / all_teams["matches"], ".2f", True),
    "Conceded / match": (all_teams["goals_against"] / all_teams["matches"], ".2f", False),
    "Shots / match": (all_teams["shots_taken"] / all_teams["matches"], ".1f", True),
    "Shot accuracy %": (all_teams["shots_on_tgt"] / all_teams["shots_taken"] * 100, ".0f", True),
    "Goals per 10 shots": (all_teams["goals_for"] / all_teams["shots_taken"] * 10, ".1f", True),
    "Pass accuracy %": (all_teams["pass_acc"], ".0f", True),
    "Pressures / match": (all_teams["avg_total_pressures"], ".0f", True),
    "Forced turnovers": (all_teams["avg_forced_turnovers"], ".0f", True),
    "Win-back time (s)": (all_teams["avg_ball_recovery_time_s"], ".1f", False),
    "Km run / match": (all_teams["distance_m"] / 1000 / all_teams["matches"], ".0f", True),
}
heat_vals = pd.DataFrame({k: v[0].values for k, v in HEAT.items()}, index=all_teams["team"].values)
heat_pct = pd.DataFrame({k: v[0].rank(pct=True, ascending=v[2]).values * 100 for k, v in HEAT.items()},
                        index=all_teams["team"].values)
heat_vals, heat_pct = heat_vals.loc[teams["team"]], heat_pct.loc[teams["team"]]
st.plotly_chart(
    charts.add_row_flags(
        charts.percentile_heatmap(heat_vals, heat_pct, {k: v[1] for k, v in HEAT.items()}, height=120 + 23 * len(teams),
                                  highlight_row=team),
        list(zip(teams["team"], teams["team_id"])),
    ),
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
x_span = max(teams["shots_taken"].max() - teams["shots_taken"].min(), 20)
y_span = max(teams["goals_for"].max() - teams["goals_for"].min(), 5)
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
