import streamlit as st

import ui
from data_loader import load_events, load_matches, load_players, load_teams

matches = load_matches()
teams = load_teams()
players = load_players()
events = load_events()

final = matches[matches["stage"] == "Final"].iloc[0]
champion = teams[teams["finish"] == "Champion"].iloc[0]
top = players.sort_values(["goals", "shots"], ascending=[False, True]).iloc[0]
goals = int(events["event_type"].isin(["goal", "own_goal"]).sum())

# Hero banner: the final's stadium as the background
hero_url, hero_credit, hero_city = ui.stadium_photo(final["venue"])
bg = f"background-image:url('{hero_url}');" if hero_url else f"background:{ui.GRADIENT};"
st.markdown(
    f"""
<div class="hero" style="{bg}">
  <div>
    <div class="kicker">USA · Canada · Mexico — 11 June to 19 July 2026</div>
    <div class="title">World Cup<br><span class="grad-text">2026 Snapshot</span></div>
    <div>
      <span class="pill red">🏆 {ui.team_label(champion['team'], champion['team_id'])} are champions</span>
      <span class="pill blue">⚽ {goals} goals</span>
      <span class="pill">🏟️ 16 stadiums</span>
    </div>
  </div>
  <div class="credit">{ui.esc(ui.credit_line(hero_credit))}</div>
</div>
""",
    unsafe_allow_html=True,
)
st.markdown(
    "Every match, team and player from the first 48-team World Cup. Dive into the numbers, "
    "compare your favourites and relive every goal."
)

ui.metric_row([
    ui.metric_card("🏆", "Champion", f"{ui.flag_img(champion['team_id'])}{ui.esc(champion['team'])}",
                   f"Beat {ui.esc(final['away_team'] if final['winner'] == final['home_team'] else final['home_team'])} "
                   f"{final['home_score']}-{final['away_score']} in the final"),
    ui.metric_card("👟", "Golden Boot", ui.esc(top["player_name"]), f"{ui.flag_img(top['team_id'])}{top['goals']} goals"),
    ui.metric_card("⚽", "Goals", goals, f"{goals / len(matches):.2f} per match"),
    ui.metric_card("🎯", "Penalty shootouts", int(matches["went_to_penalties"].sum()), "Knockout ties settled from the spot"),
])

st.write("")
st.subheader("Jump in")
c = st.columns(4)
links = [
    ("views/1_Overview.py", "📊 Overview", "Goals by stage, the bracket and the wildest matches"),
    ("views/2_Teams.py", "🛡️ Teams", "Standings, every team's road and head-to-heads"),
    ("views/3_Players.py", "👟 Players", "Golden Boot, speed kings and player profiles"),
    ("views/4_Match_Centre.py", "🏟️ Match Centre", "Timelines, shots, line-ups and passing maps"),
]
for col, (page, label, blurb) in zip(c, links):
    with col.container(border=True):
        st.page_link(page, label=f"**{label}**")
        st.caption(blurb)

st.write("")
st.subheader("The 16 stadiums")
venue_counts = matches.groupby("venue").size()
cols = st.columns(4)
for i, venue in enumerate(sorted(ui.STADIUMS, key=lambda v: ui.STADIUMS[v][1])):
    n = int(venue_counts.get(venue, 0))
    cols[i % 4].markdown(ui.stadium_card(venue, f"{n} matches"), unsafe_allow_html=True)
    cols[i % 4].write("")

ui.footer()
