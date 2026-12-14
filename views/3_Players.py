import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import charts
import filters
import ui
from data_loader import load_matches, load_player_match_stats, load_players

POSITIONS = {"GK": "Goalkeeper", "DF": "Defender", "MF": "Midfielder", "FW": "Forward"}

all_players = load_players()
pms = load_player_match_stats()
matches = load_matches()

# Sidebar filters: player totals are rebuilt from the matches (and teams, positions) you picked.
flt = filters.current()
players = filters.filtered_players(flt)
_ids = set(filters.filter_matches(matches, flt)["match_id"])
_pm = filters.filter_team_rows(pms[pms["match_id"].isin(_ids)], flt)
if flt.positions:
    _pm = _pm[_pm["player_id"].isin(players["player_id"])]

# A label that is unique even when two players share a name.
all_players["label"] = all_players["player_name"] + " (" + all_players["team"] + ")"
players["label"] = players["player_name"] + " (" + players["team"] + ")"
labels = sorted(players["label"])

ui.page_header(f"{len(players):,} players", "Players", "Top scorers, speed demons, a searchable list of every player, and player profiles.")
filters.banner(flt, "All totals below count only the matches, teams and positions in your filters.")
if players.empty:
    st.warning("No players fit the sidebar filters. Try widening the dates or clearing a filter.")
    st.stop()

ui.kpi_strip([
    ui.kpi("Players used", f"{len(players):,}", f"{int((players['starts'] > 0).sum()):,} started a match"),
    ui.kpi("Different scorers", int((players["goals"] > 0).sum()), f"{int(players['goals'].sum())} goals between them"),
    ui.kpi("Shot accuracy", ui.fmt_pct(ui.pct(players["shots_on_target"].sum(), players["shots"].sum())),
           f"{int(players['shots'].sum()):,} shots", ui.pct(players["shots_on_target"].sum(), players["shots"].sum())),
    ui.kpi("Pass accuracy", ui.fmt_pct(ui.pct(_pm["passes_completed"].sum(), _pm["passes_attempted"].sum())),
           f"{int(_pm['passes_completed'].sum()):,} passes completed",
           ui.pct(_pm["passes_completed"].sum(), _pm["passes_attempted"].sum())),
    ui.kpi("Fastest sprint", f"{players['top_speed_kmh'].max():.1f}",
           f"km/h · {ui.esc(players.loc[players['top_speed_kmh'].idxmax(), 'player_name'])}"),
    ui.kpi("Most km run", f"{players['total_distance_km'].max():.0f}",
           f"km · {ui.esc(players.loc[players['total_distance_km'].idxmax(), 'player_name'])}"),
])

# ---------------------------------------------------------------------------
# 1. Golden Boot
# ---------------------------------------------------------------------------
st.subheader("🥇 Golden Boot race")
boot = (
    players.sort_values(["goals", "shots", "shots_on_target"], ascending=[False, True, False])
    .head(10)[["player_name", "team", "goals", "shots", "shots_on_target"]]
    .rename(columns={"player_name": "Player", "team": "Team", "goals": "Goals", "shots": "Shots", "shots_on_target": "On target"})
)
boot.insert(0, "Rank", range(1, len(boot) + 1))
boot_full = players.sort_values(["goals", "shots", "shots_on_target"], ascending=[False, True, False]).head(10)

# Podium: photo cards for the top 3
medals = ["🥇", "🥈", "🥉"]
podium = st.columns(3)
for col, medal, (_, r) in zip(podium, medals, boot_full.head(3).iterrows()):
    col.markdown(
        ui.player_card(r["player_id"], r["player_name"], r["team"], r["team_id"],
                       meta=f"{r['shots']} shots", badge=f"{medal} {r['goals']} goals"),
        unsafe_allow_html=True,
    )
st.write("")
boot.insert(2, "Flag", boot_full["team_id"].map(ui.flag_data_uri).values)
st.dataframe(
    boot, hide_index=True, width="stretch",
    column_config={
        "Flag": st.column_config.ImageColumn("", width="small"),
        "Goals": st.column_config.ProgressColumn("Goals", format="%d", min_value=0, max_value=int(boot["Goals"].max())),
    },
)
st.caption(
    "Top 10 scorers. Players level on goals are split by fewer shots taken, then by more shots on target. "
    "Own goals and penalty-shootout kicks are not counted."
)

st.divider()

# Photo strip: every player in the filters who has a free photo
_stars = players[players["player_id"].map(ui.has_player_photo)].sort_values(["goals", "appearances"], ascending=False)
if len(_stars):
    st.markdown("#### In pictures")
    _cards = "".join(
        f"<div>{ui.player_card(r.player_id, r.player_name, r.team, r.team_id, meta=f'{r.appearances} apps', badge=f'⚽ {r.goals}')}</div>"
        for r in _stars.itertuples()
    )
    st.markdown(f'<div class="venue-strip">{_cards}</div>', unsafe_allow_html=True)
    st.caption("Players in your filters who have a freely licensed photo, top scorers first. Scroll sideways for more. "
               "Photo credits are on the Credits page.")

st.divider()

# ---------------------------------------------------------------------------
# 2. Leaderboards
# ---------------------------------------------------------------------------
st.subheader("Leaderboards")
passers = players[players["passes_attempted"] >= 100]
BOARDS = [
    ("Distance", players, "total_distance_km", "Distance covered (km)", "Total distance run across all matches.", ".1f"),
    ("Top speed", players, "top_speed_kmh", "Top speed (km/h)", "The fastest speed each player reached in any match.", ".1f"),
    ("Sprints", players, "sprints_zone4_5", "Sprints", "Total sprints (the two fastest running zones) across all matches.", ".0f"),
    ("Interceptions", players, "interceptions", "Interceptions", "Total passes intercepted across all matches.", ".0f"),
    ("Tackles won", players, "tackles_won", "Tackles won", "Total tackles won across all matches.", ".0f"),
    ("Pass completion", passers, "pass_completion_pct", "Pass completion (%)",
     "Share of passes that reached a team-mate. Only players who attempted at least 100 passes.", ".1f"),
]
tabs = st.tabs([b[0] for b in BOARDS])
for tab, (name, df, col, axis, caption, fmt) in zip(tabs, BOARDS):
    with tab:
        top = df.nlargest(10, col).sort_values(col)
        fig = px.bar(
            top, x=col, y="label", orientation="h", text=col,
            labels={col: axis, "label": "Player"}, color=col, color_continuous_scale=[ui.BLUE, ui.RED],
        )
        fig.update_traces(texttemplate=f"%{{text:{fmt}}}", textposition="outside",
                          unselected=dict(marker=dict(opacity=0.35)))
        ui.style_chart(fig, height=440, xaxis_title=axis, yaxis_title="Player", coloraxis_showscale=False,
                       clickmode="event+select", dragmode=False)
        if col == "pass_completion_pct":
            fig.update_xaxes(range=[min(80, top[col].min() - 2), 100])
        charts.add_row_flags(fig, list(zip(top["label"], top["team_id"])), inside=True)
        st.plotly_chart(fig, width="stretch", on_select="rerun", selection_mode="points", config={"displayModeBar": False},
                        key=ui.chart_key(f"board_{col}"))
        st.caption(f"Top 10 players. {caption} Click a bar to open that player's profile below.")

st.divider()

# ---------------------------------------------------------------------------
# 3. Searchable player table
# ---------------------------------------------------------------------------
st.subheader("Find a player")
f1, f4 = st.columns([4, 1])
search = f1.text_input("Search by name", placeholder="e.g. Messi")
team_filter, pos_filter = [], []  # team and position now come from the sidebar
min_apps = f4.number_input("Min. appearances", min_value=1, max_value=int(players["appearances"].max()), value=1)

table = players[players["appearances"] >= min_apps]
if search:
    table = table[table["player_name"].str.contains(search, case=False, na=False)]
if team_filter:
    table = table[table["team"].isin(team_filter)]
if pos_filter:
    table = table[table["position"].isin(pos_filter)]

table = table.assign(flag=table["team_id"].map(ui.flag_data_uri))
shown = table.sort_values(["goals", "appearances"], ascending=False)
st.dataframe(
    shown[[
        "flag", "player_name", "team", "position", "appearances", "starts", "goals", "shots",
        "pass_completion_pct", "interceptions", "tackles_won", "total_distance_km", "top_speed_kmh",
    ]],
    hide_index=True,
    width="stretch",
    height=380,
    on_select="rerun", selection_mode="single-row", key=ui.chart_key("pl_table"),
    column_config={
        "flag": st.column_config.ImageColumn("", width="small"),
        "player_name": "Player", "team": "Team", "position": "Pos", "appearances": "Apps",
        "starts": "Starts", "goals": "Goals", "shots": "Shots",
        "pass_completion_pct": st.column_config.NumberColumn("Pass %", format="%.1f"),
        "interceptions": "Interceptions", "tackles_won": "Tackles won",
        "total_distance_km": st.column_config.NumberColumn("Distance (km)", format="%.1f"),
        "top_speed_kmh": st.column_config.NumberColumn("Top speed (km/h)", format="%.1f"),
    },
)
st.caption(f"{len(table)} of {len(players)} players match your filters. Click a column header to sort, or tick a row to open that player's profile.")

st.divider()

# ---------------------------------------------------------------------------
# 4. Player profile
# ---------------------------------------------------------------------------
st.subheader("Player profile")
# Cross-filtering: a click on any leaderboard bar or table row picks the player here.
for _name, _df, _col, *_ in BOARDS:
    _pts = ui.selected_points(f"board_{_col}")
    _new = ui.new_value(f"board_{_col}", _pts[0].get("y") if _pts else None)
    if _new in labels:
        st.session_state["profile_pick"] = _new
_rows = ui.selected_rows("pl_table")
_new = ui.new_value("pl_table", shown.iloc[_rows[0]]["label"] if _rows and _rows[0] < len(shown) else None)
if _new in labels:
    st.session_state["profile_pick"] = _new
if st.session_state.get("profile_pick") not in labels:
    # Someone outside the current filters (or nobody yet): fall back to the top scorer in the filters.
    _wanted = st.session_state.get("profile_pick")
    if _wanted:
        st.info(f"{_wanted} isn't in the current sidebar filters, so their profile isn't shown. "
                "Reset the filters to see them.")
    st.session_state["profile_pick"] = players.loc[players["goals"].idxmax(), "label"]
chosen = st.selectbox("Pick a player", labels, key="profile_pick")
p = players[players["label"] == chosen].iloc[0]

photo_col, stats_col = st.columns([1, 3])
photo_col.markdown(
    ui.player_card(p["player_id"], p["player_name"], p["team"], p["team_id"],
                   meta=POSITIONS.get(p["position"], p["position"])),
    unsafe_allow_html=True,
)
_url, _credit = ui.player_photo(p["player_id"])
photo_col.caption(ui.credit_line(_credit) if _credit else "No freely licensed photo found for this player.")
with stats_col:
    ui.metric_row([
        ui.metric_card("🗓️", "Appearances", p["appearances"], f"{p['starts']} starts"),
        ui.metric_card("⚽", "Goals", p["goals"], f"{p['shots']} shots · {p['shots_on_target']} on target"),
        ui.metric_card("🎯", "Pass completion",
                       "–" if pd.isna(p["pass_completion_pct"]) else f"{p['pass_completion_pct']:.0f}%",
                       f"{p['passes_completed']} of {p['passes_attempted']} passes"),
    ])
    st.write("")
    ui.metric_row([
        ui.metric_card("🏃", "Distance per match", f"{p['distance_per_match_km']:.1f} km", f"{p['total_distance_km']:.1f} km in total"),
        ui.metric_card("⚡", "Top speed", f"{p['top_speed_kmh']:.1f}", "km/h"),
        ui.metric_card("🛡️", "Tackles won", p["tackles_won"], f"{p['interceptions']} interceptions"),
    ])

games = _pm[_pm["player_id"] == p["player_id"]].sort_values("date").copy()
games["distance_km"] = games["total_distance_m"] / 1000
games["match_label"] = games["date"].map(lambda d: f"{d:%d %b}") + " · " + games["stage"]

c1, c2 = st.columns(2)
fig_d = px.line(
    games, x="match_label", y="distance_km", markers=True,
    labels={"match_label": "Match", "distance_km": "Distance (km)"}, color_discrete_sequence=[ui.RED],
)
fig_d.update_traces(line_width=3, marker_size=9)
ui.style_chart(fig_d, xaxis_title="Match (date · stage)", yaxis_title="Distance (km)")
c1.plotly_chart(fig_d, width="stretch")
c1.caption("Distance covered in each match the player appeared in. Short distances usually mean they came on as a substitute.")

fig_p = px.line(
    games, x="match_label", y=["passes_attempted", "passes_completed"], markers=True,
    labels={"match_label": "Match", "value": "Passes", "variable": ""},
    color_discrete_sequence=[ui.BLUE, ui.RED],
)
fig_p.for_each_trace(lambda t: t.update(name={"passes_attempted": "Attempted", "passes_completed": "Completed"}[t.name]))
fig_p.update_traces(line_width=3, marker_size=9)
ui.style_chart(fig_p, xaxis_title="Match (date · stage)", yaxis_title="Passes", legend_title_text="")
c2.plotly_chart(fig_p, width="stretch")
c2.caption("Passes attempted and completed in each match the player appeared in.")

# Form heatmap: every match the player played, each stat coloured against all players in the same position.
st.markdown("#### Match-by-match form")
FORM = {
    "Goals": ("goals", ".0f"), "Shots": ("shots", ".0f"), "On target": ("shots_on_target", ".0f"),
    "Passes done": ("passes_completed", ".0f"), "Pass %": ("pass_completion_pct", ".0f"),
    "Line breaks": ("line_breaks_completed", ".0f"), "Take-ons": ("take_ons", ".0f"),
    "Tackles won": ("tackles_won", ".0f"), "Intercepts": ("interceptions", ".0f"),
    "Ball won back": ("possession_regains", ".0f"), "Distance (km)": ("distance_km", ".1f"),
    "Top speed": ("top_speed_kmh", ".1f"), "Sprints": ("sprints_zone4_5", ".0f"),
}
_peer = pms[pms["position"] == p["position"]].copy()
_peer["distance_km"] = _peer["total_distance_m"] / 1000
_ranked = pd.DataFrame({k: _peer[c].rank(pct=True) * 100 for k, (c, _f) in FORM.items()}, index=_peer.index)
_opp = matches.set_index("match_id")
_g = games.copy()
_g["opp"] = [
    (_opp.at[mid, "away_team_id"] if _opp.at[mid, "home_team_id"] == tid else _opp.at[mid, "home_team_id"])
    for mid, tid in zip(_g["match_id"], _g["team_id"])
]
_g["row"] = _g["date"].map(lambda d: f"{d:%d %b}") + " vs " + _g["opp"] + " · " + _g["stage"]
form_vals = pd.DataFrame({k: _g[c].values for k, (c, _f) in FORM.items()}, index=_g["row"].values)
form_pct = _ranked.loc[_g.index].set_axis(_g["row"].values)
_fig_form = charts.percentile_heatmap(
    form_vals, form_pct, {k: f for k, (_c, f) in FORM.items()}, height=110 + 38 * len(_g),
)
charts.add_row_flags(_fig_form, list(zip(_g["row"], _g["opp"])))
st.plotly_chart(_fig_form, width="stretch", config={"displayModeBar": False})
st.caption(
    f"One row per match {p['player_name']} played, one column per stat. The number is what they did in that match; "
    f"the colour compares it with every {POSITIONS.get(p['position'], 'player').lower()} appearance at the "
    "tournament (red = among the best, dark navy = among the lowest)."
)

st.divider()

# ---------------------------------------------------------------------------
# 5. Player comparison radar
# ---------------------------------------------------------------------------
st.subheader("Compare two players")

# The radar always uses the whole tournament, so any two players can be compared.
players = all_players
labels = sorted(players["label"])
# Per-match rates so that players with more appearances don't win automatically.
rates = players.copy()
apps = rates["appearances"]
RADAR = {
    "Passes completed": rates["passes_completed"] / apps,
    "Line breaks": rates["line_breaks_completed"] / apps,
    "Take-ons": rates["take_ons"] / apps,
    "Interceptions": rates["interceptions"] / apps,
    "Tackles won": rates["tackles_won"] / apps,
    "Distance (km)": rates["distance_per_match_km"],
    "Shots": rates["shots"] / apps,
    "Ball progressions": rates["ball_progressions"] / apps,
}
radar_raw = pd.DataFrame(RADAR)
basis = st.radio(
    "Rank each player against", ["Everyone", "Players in the same position"], horizontal=True,
    help="'Same position' compares a defender with other defenders, a forward with other forwards, and so on.",
)
if basis == "Everyone":
    # Percentile: 100 means the best of all 1,042 players on that stat, 50 means middle of the pack.
    radar_pct = radar_raw.rank(pct=True) * 100
else:
    radar_pct = radar_raw.groupby(players["position"]).rank(pct=True) * 100

messi = next((l for l in labels if l.startswith("Lionel Messi")), labels[0])
a = st.session_state.get("cmp_pa", messi)
b = st.session_state.get("cmp_pb", players.loc[players["goals"].idxmax(), "label"])
st.caption("👈 Pick the two players in the sidebar under **Compare → Two players**. "
           "This comparison always covers the whole tournament.")
pa = players[players["label"] == a].iloc[0]
pb = players[players["label"] == b].iloc[0]
v1, v2, v3 = st.columns([2, 1, 2])
v1.markdown(ui.player_card(pa["player_id"], pa["player_name"], pa["team"], pa["team_id"]), unsafe_allow_html=True)
v2.markdown(f"<div style='text-align:center; font-family:Space Grotesk,sans-serif; font-size:3rem; font-weight:700; "
            f"margin-top:40%;' class='grad-text'>VS</div>", unsafe_allow_html=True)
v3.markdown(ui.player_card(pb["player_id"], pb["player_name"], pb["team"], pb["team_id"]), unsafe_allow_html=True)

fig_r = go.Figure()
for lbl, colour in [(a, ui.RED), (b, ui.BLUE)]:
    i = players.index[players["label"] == lbl][0]
    cats = list(RADAR)
    fig_r.add_trace(go.Scatterpolar(
        r=radar_pct.loc[i, cats].tolist() + [radar_pct.loc[i, cats[0]]],
        theta=cats + [cats[0]],
        customdata=radar_raw.loc[i, cats].tolist() + [radar_raw.loc[i, cats[0]]],
        hovertemplate="%{theta}: %{customdata:.1f} per match<br>Percentile: %{r:.0f}<extra></extra>",
        name=lbl, line_color=colour, fill="toself", opacity=0.7,
    ))
ui.style_chart(
    fig_r,
    height=520,
    polar=dict(
        bgcolor="rgba(255,255,255,0.03)",
        radialaxis=dict(range=[0, 100], title=dict(text="Percentile"), tickvals=[25, 50, 75, 100],
                        gridcolor="rgba(255,255,255,0.12)"),
        angularaxis=dict(gridcolor="rgba(255,255,255,0.12)"),
    ),
)
st.plotly_chart(fig_r, width="stretch")
st.caption(
    "Each spoke is a per-match average, shown as a percentile: 100 is the best, 50 is the middle. Choose whether "
    "that is against every player or only players in the same position. Hover to see the actual per-match number."
)

ui.footer()
