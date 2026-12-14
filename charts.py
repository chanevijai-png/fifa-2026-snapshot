"""Power BI style visuals shared by the pages: bracket tree, heatmaps, shot flow,
match momentum and the pass grid.

Each function takes ready data frames and returns a Plotly figure, so the pages
only decide *what* to show, not how to draw it.
"""
import pandas as pd
import plotly.graph_objects as go

import ui

# Low -> high for heatmaps: dark navy, then blue, then the app's red.
HEAT_SCALE = [[0, "#141B45"], [0.5, ui.BLUE], [1, ui.RED]]
BRACKET_ROUNDS = ["Round of 32", "Round of 16", "Quarter-final", "Semi-final", "Final"]


def _rgba(hex_colour: str, alpha: float) -> str:
    h = hex_colour.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


# ---------------------------------------------------------------------------
# Knockout bracket as a connected tree
# ---------------------------------------------------------------------------
def bracket_figure(matches: pd.DataFrame, highlight_team: str | None = None) -> go.Figure:
    """Two-sided bracket: Round of 32 on the outside, the Final in the middle.

    The data has no "who plays whom next" column, so the tree is rebuilt by
    following each winner into the next round.
    """
    ko = matches[matches["stage"].isin(BRACKET_ROUNDS)].copy()
    ko["round"] = ko["stage"].map({s: i for i, s in enumerate(BRACKET_ROUNDS)})

    def feeders(m: pd.Series) -> list[pd.Series]:
        if m["round"] == 0:
            return []
        prev = ko[ko["round"] == m["round"] - 1]
        found = []
        for team in (m["home_team"], m["away_team"]):
            hit = prev[prev["winner"] == team]
            if len(hit):
                found.append(hit.iloc[0])
        return found

    final = ko[ko["round"] == 4].iloc[0]
    placed: dict[str, tuple[float, float]] = {}  # match_id -> (x, y)
    leaf_y = {"L": 0, "R": 0}

    def place(m: pd.Series, side: str) -> float:
        kids = feeders(m)
        x = m["round"] if side == "L" else 8 - m["round"]
        if not kids:
            y = float(leaf_y[side])
            leaf_y[side] += 1
        else:
            y = sum(place(k, side) for k in kids) / len(kids)
        placed[m["match_id"]] = (x, y)
        return y

    semis = feeders(final)
    ys = [place(s, side) for s, side in zip(semis, ["L", "R"])]
    final_y = sum(ys) / len(ys) if ys else 3.5
    placed[final["match_id"]] = (4, final_y)
    bronze = matches[matches["stage"] == "Bronze final"]
    if len(bronze):
        placed[bronze.iloc[0]["match_id"]] = (4, final_y + 2.6)

    all_rows = pd.concat([ko, bronze]).set_index("match_id")
    fig = go.Figure()
    W, H = 0.86, 0.78  # box size in axis units

    # Connector lines (child box edge -> elbow -> parent box edge)
    for mid, (x, y) in placed.items():
        row = all_rows.loc[mid]
        if row["stage"] not in BRACKET_ROUNDS:
            continue
        for kid in feeders(row):
            kx, ky = placed[kid["match_id"]]
            sx = kx + W / 2 if kx < x else kx - W / 2
            ex = x - W / 2 if kx < x else x + W / 2
            mx = (sx + ex) / 2
            on_path = highlight_team and kid["winner"] == highlight_team
            fig.add_trace(go.Scatter(
                x=[sx, mx, mx, ex], y=[ky, ky, y, y], mode="lines", hoverinfo="skip", showlegend=False,
                line=dict(color=ui.RED if on_path else "rgba(255,255,255,0.22)", width=3 if on_path else 1.5),
            ))

    hover_x, hover_y, hover_text = [], [], []
    for mid, (x, y) in placed.items():
        r = all_rows.loc[mid]
        involved = highlight_team in (r["home_team"], r["away_team"]) if highlight_team else False
        border = ui.RED if involved or r["stage"] == "Final" else "rgba(255,255,255,0.18)"
        fig.add_shape(
            type="rect", x0=x - W / 2, x1=x + W / 2, y0=y - H / 2, y1=y + H / 2, layer="below",
            fillcolor="rgba(20,27,69,0.95)", line=dict(color=border, width=2 if involved else 1),
        )
        for i, (team, tid, score) in enumerate([
            (r["home_team"], r["home_team_id"], r["home_score"]),
            (r["away_team"], r["away_team_id"], r["away_score"]),
        ]):
            ty = y - H / 4 + i * H / 2
            won = team == r["winner"]
            colour = ui.WHITE if won else ui.MUTED
            fig.add_layout_image(
                source=ui.flag_data_uri(tid), xref="x", yref="y", x=x - W / 2 + 0.05, y=ty,
                sizex=0.13, sizey=0.26, xanchor="left", yanchor="middle", sizing="contain", layer="above",
            )
            pens = " ᴾ" if won and r["went_to_penalties"] else ""
            fig.add_annotation(x=x - W / 2 + 0.22, y=ty, text=f"<b>{tid}</b>" if won else tid, showarrow=False,
                               xanchor="left", font=dict(color=colour, size=12))
            fig.add_annotation(x=x + W / 2 - 0.06, y=ty, text=(f"<b>{score}</b>" if won else str(score)) + pens,
                               showarrow=False, xanchor="right", font=dict(color=colour, size=12))
        hover_x.append(x)
        hover_y.append(y)
        extra = f"<br>{r['penalty_result']}" if r["went_to_penalties"] else ""
        hover_text.append(f"<b>{r['stage']}</b> · Match {r['match_number']}<br>{r['result']}{extra}<br>{r['venue']}")

    # Invisible points so hovering a box shows the full result
    fig.add_trace(go.Scatter(x=hover_x, y=hover_y, mode="markers", marker=dict(size=40, opacity=0),
                             hovertext=hover_text, hoverinfo="text", showlegend=False))

    # Round labels along the top
    for i, stage in enumerate(BRACKET_ROUNDS):
        for x in {i, 8 - i}:
            fig.add_annotation(x=x, y=-1.0, text=stage.upper(), showarrow=False,
                               font=dict(color=ui.RED if stage == "Final" else ui.MUTED, size=11))
    champ = final["winner"]
    fig.add_annotation(x=4, y=final_y - 1.0, text=f"🏆 <b>{champ}</b>", showarrow=False,
                       font=dict(size=16, color=ui.WHITE))
    if len(bronze):
        fig.add_annotation(x=4, y=final_y + 2.6 - 0.65, text="BRONZE FINAL", showarrow=False,
                           font=dict(color=ui.MUTED, size=11))

    ui.style_chart(fig, height=720, plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=0, r=0, t=10, b=0))
    fig.update_xaxes(visible=False, range=[-0.5, 8.5], fixedrange=True)
    fig.update_yaxes(visible=False, range=[8, -1.5], fixedrange=True)
    return fig


# ---------------------------------------------------------------------------
# Heatmaps
# ---------------------------------------------------------------------------
def percentile_heatmap(values: pd.DataFrame, pct: pd.DataFrame, fmt: dict[str, str],
                       height: int, highlight_row: str | None = None, hover_label: str = "") -> go.Figure:
    """A grid coloured by percentile (0 = lowest, 100 = best), with the real value written in each cell.

    values / pct: same shape, rows and columns already in display order.
    fmt: column -> Python format spec for the cell text.
    """
    text = values.copy().astype(object)
    for c in values.columns:
        text[c] = values[c].map(lambda v, f=fmt.get(c, ".0f"): "–" if pd.isna(v) else format(v, f))
    fig = go.Figure(go.Heatmap(
        z=pct.values, x=[c.replace(" ", "<br>", 1) for c in values.columns], y=list(values.index),
        text=text.values, texttemplate="%{text}", textfont=dict(size=11),
        colorscale=HEAT_SCALE, zmin=0, zmax=100, xgap=2, ygap=2,
        colorbar=dict(title=dict(text="Percentile"), tickvals=[0, 50, 100], thickness=10, len=0.5),
        hovertemplate=f"<b>%{{y}}</b>{hover_label}<br>%{{x}}: %{{text}}<br>Percentile: %{{z:.0f}}<extra></extra>",
    ))
    ui.style_chart(fig, height=height, plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=55, b=10))
    fig.update_xaxes(side="top", showgrid=False, tickangle=0, tickfont=dict(size=11))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    if highlight_row is not None and highlight_row in list(values.index):
        i = list(values.index).index(highlight_row)
        fig.add_shape(type="rect", xref="paper", x0=0, x1=1, yref="y", y0=i - 0.5, y1=i + 0.5,
                      line=dict(color=ui.WHITE, width=3), fillcolor="rgba(0,0,0,0)")
    return fig


# ---------------------------------------------------------------------------
# Match centre
# ---------------------------------------------------------------------------
def shot_flow(sh: pd.DataFrame, team_colours: dict[str, str]) -> go.Figure:
    """Sankey: body part -> how the chance was created -> outcome, coloured by team."""
    stages = ["body_part", "delivery_type", "outcome_group"]
    nodes: list[str] = []
    node_idx: dict[tuple[str, str], int] = {}
    for col in stages:
        for v in sh[col].fillna("Unknown").value_counts().index:
            node_idx[(col, v)] = len(nodes)
            nodes.append(v)
    outcome_colour = {"Goal": ui.RED, "Saved": ui.BLUE, "Blocked": "#B23BFF", "Off target": ui.MUTED, "Other": "#5A638F"}
    node_colours = [outcome_colour.get(n, "#2A3470") if (c == "outcome_group") else "#2A3470"
                    for (c, n) in node_idx]
    src, tgt, val, col, hov = [], [], [], [], []
    for a, b in zip(stages, stages[1:]):
        g = sh.fillna({a: "Unknown", b: "Unknown"}).groupby(["team", a, b]).size().reset_index(name="n")
        for _, r in g.iterrows():
            src.append(node_idx[(a, r[a])])
            tgt.append(node_idx[(b, r[b])])
            val.append(r["n"])
            col.append(_rgba(team_colours[r["team"]], 0.45))
            hov.append(f"{r['team']}: {r[a]} → {r[b]}")
    fig = go.Figure(go.Sankey(
        arrangement="snap",
        node=dict(label=nodes, color=node_colours, pad=14, thickness=16, line=dict(width=0),
                  hovertemplate="%{label}: %{value} shots<extra></extra>"),
        link=dict(source=src, target=tgt, value=val, color=col, customdata=hov,
                  hovertemplate="%{customdata}: %{value} shots<extra></extra>"),
    ))
    ui.style_chart(fig, height=420, margin=dict(l=10, r=10, t=30, b=10), font=dict(size=12, color=ui.WHITE))
    for x, title in [(0, "Body part"), (0.5, "How the chance came"), (1, "Outcome")]:
        fig.add_annotation(x=x, y=1.08, xref="paper", yref="paper", text=title.upper(), showarrow=False,
                           xanchor={0: "left", 1: "right"}.get(x, "center"), font=dict(color=ui.MUTED, size=11))
    return fig


def momentum(sh: pd.DataFrame, goals: pd.DataFrame, teams: list[tuple[str, str, str]]) -> go.Figure:
    """Running total of shots through the match, one line per team, with goals marked.

    teams: (team name, team_id, colour) for home and away.
    goals: events rows for goals/own goals, with a 'side' column naming the team that benefited.
    """
    end = int(max(90, sh["minute"].max() if len(sh) else 90, goals["minute"].max() if len(goals) else 90))
    fig = go.Figure()
    for name, tid, colour in teams:
        t = sh[sh["team_id"] == tid].sort_values("minute")
        xs = [0] + t["minute"].tolist() + [end]
        ys = [0] + list(range(1, len(t) + 1)) + [len(t)]
        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode="lines", line=dict(color=colour, width=3, shape="hv"), name=f"{name} shots",
            fill="tozeroy", fillcolor=_rgba(colour, 0.08),
            hovertemplate=f"{name}: %{{y}} shots by %{{x}}'<extra></extra>",
        ))
        g = goals[goals["side"] == tid]
        if len(g):
            gy = [int((t["minute"] <= mnt).sum()) for mnt in g["minute"]]
            fig.add_trace(go.Scatter(
                x=g["minute"], y=gy, mode="markers+text", text=["⚽"] * len(g), textposition="top center",
                marker=dict(size=12, color=colour, line=dict(color=ui.WHITE, width=2)), name=f"{name} goals",
                customdata=g["player_name"],
                hovertemplate=f"<b>GOAL</b> {name}<br>%{{customdata}}, %{{x}}'<extra></extra>",
            ))
    fig.add_vline(x=45, line=dict(color="rgba(255,255,255,0.2)", dash="dot"))
    fig.add_vline(x=90, line=dict(color="rgba(255,255,255,0.2)", dash="dot"))
    ui.style_chart(fig, height=340, xaxis_title="Minute", yaxis_title="Shots so far",
                   legend=dict(orientation="h", y=1.12, bgcolor="rgba(0,0,0,0)"))
    fig.update_xaxes(range=[0, end + 2])
    return fig


def pass_grid(links: pd.DataFrame, order: list[str], colour: str) -> go.Figure:
    """Passer (rows) x receiver (columns) grid of pass counts."""
    grid = (
        links.pivot_table(index="from_player", columns="to_player", values="pass_count", aggfunc="sum", fill_value=0)
        .reindex(index=order, columns=order, fill_value=0)
    )
    short = [n.split()[-1] for n in order]
    fig = go.Figure(go.Heatmap(
        z=grid.values, x=short, y=short, customdata=[[f"{a} → {b}" for b in order] for a in order],
        colorscale=[[0, "rgba(20,27,69,1)"], [1, colour]], xgap=1, ygap=1,
        text=grid.values, texttemplate="%{text}", textfont=dict(size=10),
        colorbar=dict(title=dict(text="Passes"), thickness=10, len=0.5),
        hovertemplate="%{customdata}: %{z} passes<extra></extra>",
    ))
    ui.style_chart(fig, height=520, plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=10, b=10),
                   xaxis_title="Received by", yaxis_title="Passed by")
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=False, tickangle=-45)
    return fig


# ---------------------------------------------------------------------------
# Flags beside category labels
# ---------------------------------------------------------------------------
def add_row_flags(fig: go.Figure, rows: list[tuple[str, str]], gap_px: int = 34, inside: bool = False) -> go.Figure:
    """Put a small flag next to each y-axis label.

    rows: (y value as drawn on the chart, team_id).
    inside=False puts the flag between the label and the plot (for heatmaps);
    inside=True puts it at the start of a horizontal bar.
    """
    for y, tid in rows:
        src = ui.flag_data_uri(tid)
        if not src:
            continue
        fig.add_layout_image(
            source=src, xref="paper", yref="y", x=(0.005 if inside else -0.004), y=y,
            xanchor="left" if inside else "right", yanchor="middle",
            sizex=0.04, sizey=0.55, sizing="contain", layer="above",
        )
    if not inside:
        fig.update_yaxes(ticklabelstandoff=gap_px)
    return fig
