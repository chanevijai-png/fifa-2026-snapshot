import pandas as pd
import plotly.express as px
import streamlit as st

import ui
from data_loader import load_events, load_matches, load_teams

matches = load_matches()
teams = load_teams()
events = load_events()

ui.page_header("The tournament", "Overview", "The whole tournament at a glance: the key numbers, where the goals came from, and how the knockout rounds played out.")

# ---------------------------------------------------------------------------
# 1. Headline metric cards
# ---------------------------------------------------------------------------
matches_played = len(matches)
# Goals come from events.csv: normal goals plus own goals (penalty-shootout kicks are not goals).
total_goals = int(events["event_type"].isin(["goal", "own_goal"]).sum())
own_goals = int((events["event_type"] == "own_goal").sum())
avg_goals = total_goals / matches_played
penalty_matches = int(matches["went_to_penalties"].sum())
champ = teams.loc[teams["finish"] == "Champion"].iloc[0]

ui.metric_row([
    ui.metric_card("🗓️", "Matches played", matches_played, "11 June – 19 July"),
    ui.metric_card("⚽", "Total goals", total_goals, f"incl. {own_goals} own goals"),
    ui.metric_card("📈", "Goals per match", f"{avg_goals:.2f}", "across all 104 games"),
    ui.metric_card("🎯", "Decided on penalties", penalty_matches, "knockout shootouts"),
    ui.metric_card("🏆", "Champion", f"{ui.flag_img(champ['team_id'])}{ui.esc(champ['team'])}", "World champions 2026"),
])

st.divider()

# ---------------------------------------------------------------------------
# 2. Goals per stage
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
fig_stage.update_traces(textposition="outside", marker_line_width=0)
ui.style_chart(fig_stage, xaxis_title="Stage", yaxis_title="Goals scored", coloraxis_showscale=False)
st.plotly_chart(fig_stage, width="stretch")
st.caption("Total goals scored in each stage, in tournament order. Later stages have fewer matches, so fewer goals.")

st.divider()

# ---------------------------------------------------------------------------
# 3. Knockout bracket
# ---------------------------------------------------------------------------
st.subheader("Knockout bracket")
st.caption("Every knockout match from the Round of 32 to the Final, with the score and who went through.")

bracket_stages = ["Round of 32", "Round of 16", "Quarter-final", "Semi-final", "Final"]
cols = st.columns(len(bracket_stages))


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


for col, stage in zip(cols, bracket_stages):
    with col:
        st.markdown(f"<span class='pill red'>{stage}</span>", unsafe_allow_html=True)
        for _, row in matches[matches["stage"] == stage].sort_values("match_number").iterrows():
            match_card(row)
        if stage == "Final":
            st.markdown("<span class='pill blue'>Bronze final</span>", unsafe_allow_html=True)
            for _, row in matches[matches["stage"] == "Bronze final"].iterrows():
                match_card(row)

st.divider()

# ---------------------------------------------------------------------------
# 4. Goals per match day
# ---------------------------------------------------------------------------
st.subheader("Goals per match day")
by_day = matches.groupby("date", as_index=False).agg(
    goals=("total_goals", "sum"), matches=("match_id", "size")
)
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
                      marker=dict(size=7, color=ui.BLUE, line=dict(color=ui.WHITE, width=1)))
ui.style_chart(fig_day, xaxis_title="Date", yaxis_title="Goals scored")
st.plotly_chart(fig_day, width="stretch")
st.caption("Total goals scored on each day of the tournament. Busy group-stage days with several matches score the most.")

st.divider()

# ---------------------------------------------------------------------------
# 5. Top 10 highest-scoring matches
# ---------------------------------------------------------------------------
st.subheader("Highest-scoring matches")
top10 = matches.sort_values(["total_goals", "date"], ascending=[False, True]).head(10).copy()
top10["home_flag"] = top10["home_team_id"].map(ui.flag_data_uri)
top10["away_flag"] = top10["away_team_id"].map(ui.flag_data_uri)
st.dataframe(
    top10[["date", "stage", "home_flag", "result", "away_flag", "total_goals", "venue"]],
    hide_index=True,
    width="stretch",
    column_config={
        "date": "Date", "stage": "Stage", "result": "Result", "venue": "Venue",
        "home_flag": st.column_config.ImageColumn("", width="small"),
        "away_flag": st.column_config.ImageColumn("", width="small"),
        "total_goals": st.column_config.ProgressColumn("Goals", format="%d", min_value=0, max_value=int(top10["total_goals"].max())),
    },
)
st.caption("The 10 matches with the most goals. Where matches have the same number of goals, the earlier one is listed first.")

ui.footer()
