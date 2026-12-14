import html

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import charts
import filters
import ui
from data_loader import (
    load_events,
    load_matches,
    load_passing_network,
    load_player_match_stats,
    load_shots,
)

GOLD = ui.RED
CREAM = ui.WHITE
POSITION_LINE = {"GK": 0, "DF": 1, "MF": 2, "FW": 3}
EVENT_ICON = {
    "goal": "⚽", "own_goal": "⚽", "yellow_card": "🟨", "red_card": "🟥",
    "subbed_on": "🔼", "subbed_off": "🔽",
}

matches = load_matches()
events = load_events()
shots = load_shots()
pms = load_player_match_stats()
network = load_passing_network()

ui.page_header("Every game", "Match Centre", "Pick any of the 104 matches for the scoreboard, timeline, shots, line-ups and passing network.")

# ---------------------------------------------------------------------------
# 1. Match picker, grouped by stage (only matches in the sidebar filters)
# ---------------------------------------------------------------------------
flt = filters.current()
filters.banner(flt, "The match list below only offers matches that fit these filters.")
picker = filters.filter_matches(matches, flt)
if picker.empty:
    st.warning("No matches fit the sidebar filters. Try widening the dates or clearing a filter.")
    st.stop()
stages = (
    picker[["stage_order", "stage"]].drop_duplicates().sort_values("stage_order", ascending=False)["stage"].tolist()
)
p1, p2 = st.columns([1, 3])
stage = p1.selectbox("Stage", stages, index=0)  # starts on the Final
stage_matches = picker[picker["stage"] == stage].sort_values("match_number")
labels = {
    r["match_id"]: f"Match {r['match_number']} · {r['date']:%d %b} · {r['result']}" for _, r in stage_matches.iterrows()
}
by_label = {v: k for k, v in labels.items()}
match_id = by_label[p2.selectbox("Match", list(by_label), key=f"match_{stage}")]
m = matches[matches["match_id"] == match_id].iloc[0]
home, away = m["home_team"], m["away_team"]
home_id, away_id = m["home_team_id"], m["away_team_id"]

# ---------------------------------------------------------------------------
# 2. Scoreboard
# ---------------------------------------------------------------------------
stage_text = m["stage"] if m["stage"] != "Group stage" else f"Group stage · {m['group_name']}"
extra = ""
if m["went_to_penalties"]:
    extra = f"<div class='pill red' style='font-size:0.95rem;'>{html.escape(str(m['penalty_result']))}</div>"
elif m["stage"] == "Final":
    extra = "<div class='pill blue'>After extra time</div>"
photo_url, photo_credit, city = ui.stadium_photo(m["venue"])
bg = f"background-image:url('{photo_url}');" if photo_url else f"background:{ui.GRADIENT};"
st.markdown(
    f"""
<div class="hero" style="{bg} min-height:300px; align-items:center; justify-content:center; text-align:center;">
  <div style="width:100%;">
    <div class="kicker">{html.escape(stage_text)} · Match {m['match_number']}</div>
    <div style="display:flex; align-items:center; justify-content:center; gap:28px; margin:14px 0 8px; flex-wrap:wrap;">
      <div style="flex:1; text-align:right; min-width:160px;">
        <img src="{ui.flag_url(home_id)}" style="height:64px; border-radius:8px; box-shadow:0 6px 20px rgba(0,0,0,0.5);"><br>
        <span style="font-family:Space Grotesk,sans-serif; font-size:1.6rem; font-weight:700;">{html.escape(home)}</span>
      </div>
      <div style="font-family:Space Grotesk,sans-serif; font-size:4.2rem; font-weight:700; line-height:1;
                  padding:6px 22px; border-radius:20px; background:rgba(10,15,44,0.55); border:1px solid rgba(255,255,255,0.15);">
        {m['home_score']}<span style="opacity:0.5;"> – </span>{m['away_score']}
      </div>
      <div style="flex:1; text-align:left; min-width:160px;">
        <img src="{ui.flag_url(away_id)}" style="height:64px; border-radius:8px; box-shadow:0 6px 20px rgba(0,0,0,0.5);"><br>
        <span style="font-family:Space Grotesk,sans-serif; font-size:1.6rem; font-weight:700;">{html.escape(away)}</span>
      </div>
    </div>
    {extra}
    <div style="opacity:0.85; margin-top:6px;">📅 {m['date']:%A %d %B %Y} · ⏰ {m['kickoff']} · 🏟️ {html.escape(m['venue'])}, {html.escape(city)}</div>
  </div>
  <div class="credit">{html.escape(ui.credit_line(photo_credit))}</div>
</div>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Head-to-head KPI bars
# ---------------------------------------------------------------------------
_sh = shots[shots["match_id"] == match_id]
_pm = pms[pms["match_id"] == match_id]


def _team_numbers(tid: str) -> dict:
    t_sh = _sh[_sh["team_id"] == tid]
    t_pm = _pm[_pm["team_id"] == tid]
    return {
        "shots": len(t_sh), "on_target": int(t_sh["on_target"].sum()),
        "shot_acc": ui.pct(t_sh["on_target"].sum(), len(t_sh)) * 100 if len(t_sh) else 0,
        "passes": int(t_pm["passes_completed"].sum()),
        "pass_acc": ui.pct(t_pm["passes_completed"].sum(), t_pm["passes_attempted"].sum()) * 100 if len(t_pm) else 0,
        "line_breaks": int(t_pm["line_breaks_completed"].sum()),
        "regains": int(t_pm["possession_regains"].sum()),
        "km": t_pm["total_distance_m"].sum() / 1000,
    }


_h, _a = _team_numbers(home_id), _team_numbers(away_id)
_share = ui.pct(_h["passes"], _h["passes"] + _a["passes"])
st.markdown(
    f"<div style='display:flex; justify-content:space-between; font-weight:700; margin-top:4px;'>"
    f"<span>{ui.team_label(home, home_id)}</span><span style='color:{ui.MUTED}; font-size:0.8rem; "
    f"letter-spacing:0.1em;'>MATCH STATS</span><span>{ui.team_label(away, away_id)}</span></div>",
    unsafe_allow_html=True,
)
ui.h2h_bars(home, away, [
    ("Goals", m["home_score"], m["away_score"], "d"),
    ("Shots", _h["shots"], _a["shots"], "d"),
    ("Shots on target", _h["on_target"], _a["on_target"], "d"),
    ("Shot accuracy %", _h["shot_acc"], _a["shot_acc"], ".0f"),
    ("Share of passes %", (_share if _share == _share else 0.5) * 100, (1 - (_share if _share == _share else 0.5)) * 100, ".0f"),
    ("Passes completed", _h["passes"], _a["passes"], "d"),
    ("Pass accuracy %", _h["pass_acc"], _a["pass_acc"], ".0f"),
    ("Line breaks", _h["line_breaks"], _a["line_breaks"], "d"),
    ("Ball won back", _h["regains"], _a["regains"], "d"),
    ("Distance run (km)", _h["km"], _a["km"], ".0f"),
])
st.caption("Each bar splits the stat between the two teams: red for the home team, blue for the away team. "
           "'Share of passes' is a stand-in for possession, which the data doesn't include.")
st.write("")

tab_timeline, tab_shots, tab_lineups, tab_network = st.tabs(
    ["Timeline", "Shots", "Line-ups", "Passing network"]
)

# ---------------------------------------------------------------------------
# 3. Timeline
# ---------------------------------------------------------------------------
with tab_timeline:
    ev = events[events["match_id"] == match_id].sort_values(["minute", "event_type"]).copy()
    # An own goal counts for the other team, so show it on that team's side.
    ev["side"] = ev["team_id"]
    og = ev["event_type"] == "own_goal"
    ev.loc[og, "side"] = ev.loc[og, "team_id"].map({home_id: away_id, away_id: home_id})

    def describe(r: pd.Series) -> str:
        name = html.escape(r["player_name"])
        if r["event_type"] == "goal":
            return f"⚽ <b>{name}</b>"
        if r["event_type"] == "own_goal":
            return f"⚽ <b>{name}</b> (own goal)"
        return f"{EVENT_ICON.get(r['event_type'], '')} {name}"

    rows = []
    for _, r in ev.iterrows():
        text = describe(r)
        left = text if r["side"] == home_id else ""
        right = text if r["side"] == away_id else ""
        rows.append(
            f"<tr><td style='text-align:right; padding:3px 10px;'>{left}</td>"
            f"<td style='text-align:center; color:{GOLD}; font-weight:700; width:70px;'>{html.escape(r['minute_raw'])}</td>"
            f"<td style='padding:3px 10px;'>{right}</td></tr>"
        )
    st.markdown(
        f"""<table style="width:100%; border-collapse:collapse;">
<tr><th style="text-align:right; padding:6px 10px;">{ui.team_label(home, home_id)}</th>
<th style="text-align:center;">Min</th><th style="text-align:left; padding:6px 10px;">{ui.team_label(away, away_id)}</th></tr>
{''.join(rows)}</table>""",
        unsafe_allow_html=True,
    )
    st.caption(
        "Goals, cards and substitutions in minute order, with the home team on the left. "
        "⚽ goal · 🟨 yellow card · 🟥 red card · 🔼 came on · 🔽 went off. Own goals appear on the side they counted for."
    )

# ---------------------------------------------------------------------------
# 4. Shots
# ---------------------------------------------------------------------------
with tab_shots:
    sh = shots[shots["match_id"] == match_id]
    c1, c2, c3, c4 = st.columns(4)
    for col, team, tid in [(c1, home, home_id), (c3, away, away_id)]:
        t = sh[sh["team_id"] == tid]
        col.metric(f"{team} shots", len(t))
    for col, team, tid in [(c2, home, home_id), (c4, away, away_id)]:
        t = sh[sh["team_id"] == tid]
        col.metric(f"{team} on target", int(t["on_target"].sum()))

    outcomes = ["Goal", "Saved", "Blocked", "Off target"]
    if (sh["outcome_group"] == "Other").any():
        outcomes.append("Other")
    counts = (
        sh.groupby(["team", "outcome_group"]).size().reindex(
            pd.MultiIndex.from_product([[home, away], outcomes], names=["team", "outcome_group"]), fill_value=0
        ).reset_index(name="shots")
    )
    fig = px.bar(
        counts, x="outcome_group", y="shots", color="team", barmode="group", text="shots",
        category_orders={"outcome_group": outcomes, "team": [home, away]},
        color_discrete_sequence=[ui.RED, ui.BLUE],
        labels={"outcome_group": "Shot outcome", "shots": "Shots", "team": "Team"},
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    ui.style_chart(fig, xaxis_title="Shot outcome", yaxis_title="Number of shots")
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "What happened to each team's shots. 'Other' covers shots the source could not classify. "
        "The shot data can record a goal differently from the scoreline, so trust the scoreboard for the score."
    )

    st.markdown("#### Match momentum")
    _ev = events[(events["match_id"] == match_id) & events["event_type"].isin(["goal", "own_goal"])].copy()
    _ev["side"] = _ev["team_id"]
    _og = _ev["event_type"] == "own_goal"
    _ev.loc[_og, "side"] = _ev.loc[_og, "team_id"].map({home_id: away_id, away_id: home_id})
    st.plotly_chart(
        charts.momentum(sh, _ev, [(home, home_id, ui.RED), (away, away_id, ui.BLUE)]),
        width="stretch", config={"displayModeBar": False},
    )
    st.caption(
        "The running total of shots as the match went on. A steep climb means a team was on top; ⚽ marks each goal "
        "(own goals sit on the side they counted for). Dotted lines are half time and full time."
    )

    st.markdown("#### Shot flow")
    if len(sh):
        st.plotly_chart(charts.shot_flow(sh, {home: ui.RED, away: ui.BLUE}), width="stretch",
                        config={"displayModeBar": False})
        st.caption(
            "Follow every shot from left to right: what the player hit it with, how the chance came about, and what "
            "happened to it. Red streams are the home team's shots, blue the away team's. Hover for the counts."
        )
    else:
        st.info("No shots were recorded for this match.")

# ---------------------------------------------------------------------------
# 5. Line-ups
# ---------------------------------------------------------------------------
LINEUP_COLS = {
    "shirt_number": "#", "player_name": "Player", "position": "Pos", "goals": "Goals",
    "shots": "Shots", "passes_completed": "Passes done", "passes_attempted": "Passes tried",
    "pass_completion_pct": "Pass %", "tackles_won": "Tackles won", "interceptions": "Interceptions",
    "distance_km": "Distance (km)", "top_speed_kmh": "Top speed (km/h)",
}
with tab_lineups:
    lineup = pms[pms["match_id"] == match_id].copy()
    lineup["distance_km"] = (lineup["total_distance_m"] / 1000).round(1)
    lineup["pos_order"] = lineup["position"].map(POSITION_LINE)
    cols = st.columns(2)
    for col, team, tid in [(cols[0], home, home_id), (cols[1], away, away_id)]:
        with col:
            st.markdown(f"#### {ui.team_label(team, tid)}", unsafe_allow_html=True)
            t = lineup[lineup["team_id"] == tid].sort_values(["pos_order", "shirt_number"])
            for label, mask in [("Starters", t["is_starter"]), ("Substitutes", ~t["is_starter"])]:
                st.markdown(f"**{label}**")
                st.dataframe(
                    t[mask][list(LINEUP_COLS)].rename(columns=LINEUP_COLS),
                    hide_index=True, width="stretch",
                )
    st.caption(
        "Each team's starting eleven and the substitutes who came on, ordered goalkeeper, defenders, "
        "midfielders, forwards, with their key numbers from this match."
    )

# ---------------------------------------------------------------------------
# 6. Passing network
# ---------------------------------------------------------------------------
with tab_network:
    MIN_PASSES = 3
    team = st.radio("Team", [home, away], horizontal=True, key=f"net_{match_id}")
    tid = home_id if team == home else away_id

    links = network[
        (network["match_id"] == match_id) & (network["team_id"] == tid)
        & (network["from_player_id"] != network["to_player_id"]) & (network["pass_count"] >= MIN_PASSES)
    ]
    # Combine A->B and B->A into one line; keep both counts for the hover text.
    links = links.assign(
        a=links[["from_player_id", "to_player_id"]].min(axis=1),
        b=links[["from_player_id", "to_player_id"]].max(axis=1),
    )
    pairs = links.groupby(["a", "b"]).agg(
        total=("pass_count", "sum"),
        detail=("pass_count", lambda s: list(zip(links.loc[s.index, "from_player"], links.loc[s.index, "to_player"], s))),
    ).reset_index()

    # Place players on a pitch by position: goalkeeper on the left, forwards on the right.
    squad = pms[(pms["match_id"] == match_id) & (pms["team_id"] == tid)].copy()
    squad = squad[squad["player_id"].isin(set(pairs["a"]) | set(pairs["b"]))]
    squad["line"] = squad["position"].map(POSITION_LINE)
    squad = squad.sort_values(["line", "shirt_number"])
    pos = {}
    for line, grp in squad.groupby("line"):
        n = len(grp)
        for i, pid in enumerate(grp["player_id"]):
            pos[pid] = (10 + line * 27, 100 * (i + 1) / (n + 1))

    fig = go.Figure()
    # Pitch markings
    pitch = dict(line=dict(color="rgba(255,255,255,0.25)", width=2))
    fig.add_shape(type="rect", x0=0, y0=0, x1=105, y1=100, fillcolor="#0F1A4A", layer="below", **pitch)
    fig.add_shape(type="line", x0=52.5, y0=0, x1=52.5, y1=100, layer="below", **pitch)
    fig.add_shape(type="circle", x0=43.5, y0=40, x1=61.5, y1=60, layer="below", **pitch)
    fig.add_shape(type="rect", x0=0, y0=21, x1=16.5, y1=79, layer="below", **pitch)
    fig.add_shape(type="rect", x0=88.5, y0=21, x1=105, y1=79, layer="below", **pitch)

    max_total = pairs["total"].max() if len(pairs) else 1
    for _, r in pairs.iterrows():
        if r["a"] not in pos or r["b"] not in pos:
            continue
        (x0, y0), (x1, y1) = pos[r["a"]], pos[r["b"]]
        hover = "<br>".join(f"{html.escape(f)} → {html.escape(t)}: {c}" for f, t, c in r["detail"])
        fig.add_trace(go.Scatter(
            x=[x0, x1], y=[y0, y1], mode="lines",
            line=dict(color=ui.RED if tid == home_id else ui.BLUE, width=1 + 9 * r["total"] / max_total),
            opacity=0.35 + 0.55 * r["total"] / max_total,
            hoverinfo="text", text=hover, showlegend=False,
        ))
        # Invisible midpoint so hovering on the line shows the counts
        fig.add_trace(go.Scatter(
            x=[(x0 + x1) / 2], y=[(y0 + y1) / 2], mode="markers", marker=dict(size=12, opacity=0),
            hovertemplate=hover + "<extra></extra>", showlegend=False,
        ))

    fig.add_trace(go.Scatter(
        x=[pos[p][0] for p in squad["player_id"]],
        y=[pos[p][1] for p in squad["player_id"]],
        mode="markers+text",
        marker=dict(
            size=12 + squad["passes_completed"].clip(upper=120) / 4,
            color=ui.WHITE, line=dict(color=ui.RED if tid == home_id else ui.BLUE, width=3),
        ),
        text=squad["player_name"].str.split().str[-1],
        textposition="bottom center",
        textfont=dict(color=CREAM, size=11),
        customdata=squad[["player_name", "position", "passes_completed", "passes_attempted"]],
        hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>Passes: %{customdata[2]} of %{customdata[3]} completed<extra></extra>",
        showlegend=False,
    ))
    ui.style_chart(fig, height=560, plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(range=[-2, 107], visible=False, title="Attacking direction →")
    fig.update_yaxes(range=[-4, 104], visible=False, scaleanchor="x", scaleratio=0.68)
    st.plotly_chart(fig, width="stretch")
    st.caption(
        f"Who passed to whom for {team}. Each dot is a player, placed by position (goalkeeper left, attackers right); "
        f"bigger dots completed more passes. Lines join pairs who made at least {MIN_PASSES} passes to each other "
        "in one direction; thicker, brighter lines mean more passes. Hover a line or dot for the numbers."
    )

    st.markdown("#### Pass grid")
    _all_links = network[
        (network["match_id"] == match_id) & (network["team_id"] == tid)
        & (network["from_player_id"] != network["to_player_id"])
    ]
    _squad = pms[(pms["match_id"] == match_id) & (pms["team_id"] == tid)].copy()
    _squad["line"] = _squad["position"].map(POSITION_LINE)
    _squad = _squad[_squad["player_name"].isin(set(_all_links.loc[_all_links["pass_count"] > 0, "from_player"])
                                               | set(_all_links.loc[_all_links["pass_count"] > 0, "to_player"]))]
    _order = _squad.sort_values(["line", "shirt_number"])["player_name"].drop_duplicates().tolist()
    if _order:
        st.plotly_chart(charts.pass_grid(_all_links, _order, ui.RED if tid == home_id else ui.BLUE),
                        width="stretch", config={"displayModeBar": False})
        st.caption(
            f"Every pass between {team} players in this match. Read across a row to see who that player passed to, "
            "down a column to see who fed them. Players run goalkeeper first, forwards last."
        )

ui.footer()
