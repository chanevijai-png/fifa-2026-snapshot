import pandas as pd
import plotly.express as px
import streamlit as st

import charts
import filters
import ui
from data_loader import load_events, load_matches, load_player_match_stats, load_shots, load_teams

matches = load_matches()
teams = load_teams()
events = load_events()
shots = load_shots()
pms = load_player_match_stats()

ui.page_header("The tournament", "Overview", "The whole tournament at a glance: the key numbers, where the goals came from, and how the knockout rounds played out.")

# Sidebar filters first: everything below works on these matches.
flt = filters.current()
filters.banner(flt, "On this page a team filter keeps the matches that team played, counting both sides.")
all_matches = matches
matches = filters.filter_matches(matches, flt)
if matches.empty:
    st.warning("No matches fit the sidebar filters. Try widening the dates or clearing a filter.")
    st.stop()

# ---------------------------------------------------------------------------
# Cross-filtering: clicking a bar in "Goals per stage" or a day in "Goals per
# match day" filters the KPI tiles, the other chart and the match table.
# ---------------------------------------------------------------------------
stage_pts = ui.selected_points("ov_stage")
day_pts = ui.selected_points("ov_day")
sel_stage = stage_pts[0]["x"] if stage_pts else None
sel_day = str(day_pts[0]["x"])[:10] if day_pts else None

fm = matches if sel_stage is None else matches[matches["stage"] == sel_stage]
if sel_day:
    fm = fm[fm["date"].astype(str) == sel_day]
ids = set(fm["match_id"])
f_events = events[events["match_id"].isin(ids)]
f_shots = shots[shots["match_id"].isin(ids)]
f_pms = pms[pms["match_id"].isin(ids)]

if sel_stage or sel_day:
    chips = " ".join(f"<span class='filter-chip'>{ui.esc(t)}</span>" for t in [sel_stage, sel_day] if t)
    f1, f2 = st.columns([5, 1])
    f1.markdown(f"Filtered to {chips}", unsafe_allow_html=True)
    f2.button("Clear filters", on_click=ui.clear_selection, args=("ov_stage", "ov_day"), width="stretch")

# ---------------------------------------------------------------------------
# 1. KPI tiles
# ---------------------------------------------------------------------------
n_matches = len(fm)
# Goals come from events.csv: normal goals plus own goals (penalty-shootout kicks are not goals).
total_goals = int(f_events["event_type"].isin(["goal", "own_goal"]).sum())
own_goals = int((f_events["event_type"] == "own_goal").sum())
on_target = int(f_shots["on_target"].sum())
pass_acc = ui.pct(f_pms["passes_completed"].sum(), f_pms["passes_attempted"].sum())
shot_acc = ui.pct(on_target, len(f_shots))
champ = teams.loc[teams["finish"] == "Champion"].iloc[0]

ui.kpi_strip([
    ui.kpi("Matches", n_matches, f"{fm['date'].min():%d %b} – {fm['date'].max():%d %b}" if n_matches else ""),
    ui.kpi("Goals", total_goals, f"incl. {own_goals} own goals"),
    ui.kpi("Goals per match", f"{total_goals / n_matches:.2f}" if n_matches else "–", "average"),
    ui.kpi("Shots", f"{len(f_shots):,}", f"{len(f_shots) / n_matches:.1f} per match" if n_matches else ""),
    ui.kpi("Shot accuracy", ui.fmt_pct(shot_acc), f"{on_target:,} on target", shot_acc),
    ui.kpi("Pass accuracy", ui.fmt_pct(pass_acc), f"{int(f_pms['passes_completed'].sum()):,} passes completed", pass_acc),
    ui.kpi("Penalty shootouts", int(fm["went_to_penalties"].sum()), "knockout games"),
    ui.kpi("Champion", f"{ui.flag_img(champ['team_id'])}{ui.esc(champ['team'])}", "World champions 2026"),
])
st.caption("💡 These tiles react to the charts below: click a bar or a day to filter, like in Power BI.")

st.divider()

# ---------------------------------------------------------------------------
# 2. Goals per stage (click to filter)
# ---------------------------------------------------------------------------
st.subheader("Goals per stage")
by_stage = (
    matches.groupby(["stage_order", "stage"], as_index=False)
    .agg(goals=("total_goals", "sum"), matches=("match_id", "size"))
    .sort_values("stage_order")
)
fig_stage = px.bar(
    by_stage,
    x="stage",
    y="goals",
    text="goals",
    hover_data={"matches": True, "stage_order": False},
    labels={"stage": "Stage", "goals": "Goals scored", "matches": "Matches"},
    color="goals",
    color_continuous_scale=[ui.BLUE, ui.RED],
)
fig_stage.update_traces(textposition="outside", marker_line_width=0,
                        unselected=dict(marker=dict(opacity=0.3)))
ui.style_chart(fig_stage, xaxis_title="Stage", yaxis_title="Goals scored", coloraxis_showscale=False,
               clickmode="event+select", dragmode=False)
st.plotly_chart(fig_stage, width="stretch", on_select="rerun", selection_mode="points", config={"displayModeBar": False}, key=ui.chart_key("ov_stage"))
st.caption("Total goals scored in each stage. Click a bar to filter the rest of the page to that stage.")

st.divider()

# ---------------------------------------------------------------------------
# 3. Knockout bracket (tree)
# ---------------------------------------------------------------------------
st.subheader("Knockout bracket")
team_names = ["Nobody"] + sorted(teams["team"])
_default_follow = flt.teams[0] if flt.teams else champ["team"]
follow = st.selectbox("Trace a team's path", team_names, index=team_names.index(_default_follow))
st.plotly_chart(
    charts.bracket_figure(all_matches, None if follow == "Nobody" else follow),
    width="stretch", config={"displayModeBar": False},
)
st.caption(
    "Round of 32 on the outside, the Final in the middle. The winner of each match is in bold; "
    "ᴾ means they won on penalties. The red path follows the team you pick. Hover a box for the full result."
)


def match_card(row: pd.Series) -> None:
    note = ""
    if row["went_to_penalties"]:
        note = f"<div style='font-size:0.75rem; color:{ui.MUTED};'>{ui.esc(row['penalty_result'])}</div>"
    elif row["stage"] == "Final":
        # The source has no extra-time flag; the README notes the final went to extra time.
        note = f"<div style='font-size:0.75rem; color:{ui.MUTED};'>After extra time</div>"

    def line(team, tid, score):
        won = team == row["winner"]
        weight = "700" if won else "400"
        opacity = "1" if won else "0.6"
        return (f"<div style='display:flex; justify-content:space-between; font-weight:{weight}; opacity:{opacity};'>"
                f"<span>{ui.team_label(team, tid)}</span><span>{score}</span></div>")

    st.markdown(
        f"""<div class="glass" style="padding:10px 12px; margin-bottom:10px; border-left:3px solid {ui.RED};">
<div style="font-size:0.7rem; color:{ui.MUTED}; text-transform:uppercase; letter-spacing:0.06em;">Match {row['match_number']} · {row['date']:%d %b}</div>
{line(row['home_team'], row['home_team_id'], row['home_score'])}
{line(row['away_team'], row['away_team_id'], row['away_score'])}
{note}
</div>""",
        unsafe_allow_html=True,
    )


with st.expander("Show knockout matches as cards"):
    bracket_stages = ["Round of 32", "Round of 16", "Quarter-final", "Semi-final", "Final"]
    cols = st.columns(len(bracket_stages))
    for col, stage in zip(cols, bracket_stages):
        with col:
            st.markdown(f"<span class='pill red'>{stage}</span>", unsafe_allow_html=True)
            for _, row in all_matches[all_matches["stage"] == stage].sort_values("match_number").iterrows():
                match_card(row)
            if stage == "Final":
                st.markdown("<span class='pill blue'>Bronze final</span>", unsafe_allow_html=True)
                for _, row in all_matches[all_matches["stage"] == "Bronze final"].iterrows():
                    match_card(row)

st.divider()

# ---------------------------------------------------------------------------
# 4. Goals per match day (filtered by stage, click a day to filter)
# ---------------------------------------------------------------------------
st.subheader("Goals per match day")
day_source = matches if sel_stage is None else matches[matches["stage"] == sel_stage]
by_day = day_source.groupby("date", as_index=False).agg(
    goals=("total_goals", "sum"), matches=("match_id", "size")
)
by_day["date"] = pd.to_datetime(by_day["date"])
fig_day = px.line(
    by_day,
    x="date",
    y="goals",
    markers=True,
    hover_data={"matches": True},
    labels={"date": "Date", "goals": "Goals scored", "matches": "Matches that day"},
    color_discrete_sequence=[ui.RED],
)
fig_day.update_traces(line_width=3, line_shape="spline", fill="tozeroy", fillcolor="rgba(255,59,92,0.15)",
                      marker=dict(size=9, color=ui.BLUE, line=dict(color=ui.WHITE, width=1)))
ui.style_chart(fig_day, xaxis_title="Date", yaxis_title="Goals scored", clickmode="event+select", dragmode=False)
st.plotly_chart(fig_day, width="stretch", on_select="rerun", selection_mode="points", config={"displayModeBar": False}, key=ui.chart_key("ov_day"))
st.caption(
    "Total goals scored on each day" + (f" of the {sel_stage}" if sel_stage else " of the tournament")
    + ". Click a dot to filter the tiles and the table to that day."
)

st.divider()

# ---------------------------------------------------------------------------
# 5. Highest-scoring matches (follows the filters)
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Venues strip (follows the filters)
# ---------------------------------------------------------------------------
st.subheader("Venues")
by_venue = fm.groupby("venue", as_index=False).agg(matches=("match_id", "size"), goals=("total_goals", "sum"))
by_venue = by_venue.sort_values(["matches", "goals"], ascending=False)
cards = "".join(
    f"<div>{ui.stadium_card(v.venue, f'{v.matches} match' + ('es' if v.matches != 1 else '') + f' · {v.goals} goals')}</div>"
    for v in by_venue.itertuples()
)
st.markdown(f'<div class="venue-strip">{cards}</div>', unsafe_allow_html=True)
st.caption("Every stadium used in the matches you've filtered to, busiest first. Scroll sideways to see them all.")

st.divider()

st.subheader("Highest-scoring matches")
top10 = fm.sort_values(["total_goals", "date"], ascending=[False, True]).head(10).copy()
photo_cols = st.columns(4)
for col, (_, mrow) in zip(photo_cols, top10.head(4).iterrows()):
    col.markdown(ui.match_photo_card(mrow, f"{mrow['total_goals']} goals"), unsafe_allow_html=True)
st.write("")
top10["home_flag"] = top10["home_team_id"].map(ui.flag_data_uri)
top10["away_flag"] = top10["away_team_id"].map(ui.flag_data_uri)
top10["stadium"] = top10["venue"].map(ui.stadium_thumb_uri)
st.dataframe(
    top10[["date", "stage", "home_flag", "result", "away_flag", "total_goals", "stadium", "venue"]],
    hide_index=True,
    width="stretch",
    column_config={
        "date": "Date", "stage": "Stage", "result": "Result", "venue": "Venue",
        "home_flag": st.column_config.ImageColumn("", width="small"),
        "away_flag": st.column_config.ImageColumn("", width="small"),
        "stadium": st.column_config.ImageColumn("Stadium", width="small"),
        "total_goals": st.column_config.ProgressColumn("Goals", format="%d", min_value=0, max_value=int(top10["total_goals"].max()) if len(top10) else 1),
    },
)
st.caption("Up to 10 matches with the most goals, within your filters. Ties are listed earliest first.")

ui.footer()
