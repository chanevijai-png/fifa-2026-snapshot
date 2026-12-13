"""Shared look and feel: colours, fonts, cards, flags, photos and chart styling.

Every page calls setup_page() first, so the whole app looks the same.
Images live in the static/ folder, which Streamlit serves at app/static/...
"""
import base64
import html
import json
from functools import lru_cache
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
STATIC = ROOT / "static"

# Colours
RED = "#FF3B5C"
BLUE = "#3D7BFF"
CYAN = "#00D1FF"
NAVY = "#0A0F2C"
WHITE = "#F5F7FF"
MUTED = "#9AA3C7"
GRADIENT = f"linear-gradient(135deg, {RED} 0%, #B23BFF 50%, {BLUE} 100%)"

# FIFA's venue names in the data -> photo file and city
STADIUMS = {
    "Atlanta Stadium": ("atlanta", "Atlanta"),
    "BC Place Vancouver": ("vancouver", "Vancouver"),
    "Boston Stadium": ("boston", "Boston"),
    "Dallas Stadium": ("dallas", "Dallas"),
    "Guadalajara Stadium": ("guadalajara", "Guadalajara"),
    "Houston Stadium": ("houston", "Houston"),
    "Kansas City Stadium": ("kansas_city", "Kansas City"),
    "Los Angeles Stadium": ("los_angeles", "Los Angeles"),
    "Mexico City Stadium": ("mexico_city", "Mexico City"),
    "Miami Stadium": ("miami", "Miami"),
    "Monterrey Stadium": ("monterrey", "Monterrey"),
    "New York/New Jersey Stadium": ("new_york", "New York / New Jersey"),
    "Philadelphia Stadium": ("philadelphia", "Philadelphia"),
    "San Francisco Bay Area Stadium": ("san_francisco", "San Francisco Bay Area"),
    "Seattle Stadium": ("seattle", "Seattle"),
    "Toronto Stadium": ("toronto", "Toronto"),
}

CSS = f"""
<style>
/* Background: deep navy with soft red and blue glows */
.stApp {{
  background:
    radial-gradient(900px 500px at 0% 0%, rgba(255,59,92,0.18), transparent 60%),
    radial-gradient(900px 600px at 100% 10%, rgba(61,123,255,0.22), transparent 60%),
    {NAVY};
}}
[data-testid="stSidebar"] {{
  background: linear-gradient(180deg, rgba(255,59,92,0.10), rgba(61,123,255,0.10)), #0D1338;
  border-right: 1px solid rgba(255,255,255,0.06);
}}
h1, h2, h3 {{ letter-spacing: -0.02em; }}
h1 {{ text-transform: uppercase; }}
.block-container {{ padding-top: 3.6rem; max-width: 1300px; }}

/* Glass card */
.glass {{
  background: rgba(255,255,255,0.05);
  border: 1px solid rgba(255,255,255,0.10);
  border-radius: 20px;
  padding: 18px 20px;
  backdrop-filter: blur(12px);
  box-shadow: 0 10px 30px rgba(0,0,0,0.25);
}}
.metric-card {{ position: relative; overflow: hidden; min-height: 190px; }}
.metric-card .icon {{ font-size: 1.6rem; }}
.metric-card .label {{ color: {MUTED}; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.08em; margin-top: 6px; }}
.metric-card .value {{ font-family: 'Space Grotesk', sans-serif; font-size: 2.1rem; font-weight: 700; line-height: 1.1; }}
.metric-card .sub {{ color: {MUTED}; font-size: 0.8rem; }}
.metric-card::after {{
  content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 4px; background: {GRADIENT};
}}
.grad-text {{
  background: {GRADIENT}; -webkit-background-clip: text; background-clip: text; color: transparent;
}}
.pill {{
  display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 0.75rem; font-weight: 600;
  background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.12); margin-right: 6px;
}}
.pill.red {{ background: rgba(255,59,92,0.18); border-color: rgba(255,59,92,0.5); }}
.pill.blue {{ background: rgba(61,123,255,0.18); border-color: rgba(61,123,255,0.5); }}
.flag {{ height: 1em; width: 1.33em; object-fit: cover; border-radius: 3px; vertical-align: -0.12em;
         box-shadow: 0 0 0 1px rgba(255,255,255,0.15); margin-right: 0.35em; }}

/* Hero banner */
.hero {{
  position: relative; border-radius: 28px; overflow: hidden; min-height: 340px;
  display: flex; align-items: flex-end; padding: 34px; margin-bottom: 22px;
  background-size: cover; background-position: center;
  box-shadow: 0 20px 50px rgba(0,0,0,0.4);
}}
.hero::before {{
  content: ""; position: absolute; inset: 0;
  background: linear-gradient(180deg, rgba(10,15,44,0.05) 0%, rgba(10,15,44,0.85) 85%),
              linear-gradient(120deg, rgba(255,59,92,0.45), rgba(61,123,255,0.35));
}}
.hero > * {{ position: relative; }}
.hero .kicker {{ font-weight: 700; letter-spacing: 0.2em; text-transform: uppercase; font-size: 0.8rem; color: {WHITE}; opacity: 0.85; }}
.hero .title {{ font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: clamp(2.4rem, 6vw, 4.6rem);
                line-height: 0.95; text-transform: uppercase; margin: 6px 0 10px; }}
.hero .credit {{ position: absolute; right: 14px; bottom: 10px; font-size: 0.65rem; opacity: 0.6; }}

/* Photo cards (players, stadiums) */
.photo-card {{ border-radius: 20px; overflow: hidden; position: relative; background: #141B45;
               border: 1px solid rgba(255,255,255,0.10); }}
.photo-card img.photo {{ width: 100%; aspect-ratio: 1 / 1; object-fit: cover; object-position: top; display: block; }}
.photo-card img.wide {{ aspect-ratio: 16 / 10; object-position: center; }}
.photo-card .caption {{ position: absolute; left: 0; right: 0; bottom: 0; padding: 30px 14px 12px;
                        background: linear-gradient(180deg, transparent, rgba(10,15,44,0.92)); }}
.photo-card .name {{ font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 1.05rem; }}
.photo-card .meta {{ color: {MUTED}; font-size: 0.78rem; }}
.photo-card .badge {{ position: absolute; top: 10px; left: 10px; font-family: 'Space Grotesk', sans-serif; font-weight: 700;
                      background: {GRADIENT}; border-radius: 12px; padding: 4px 10px; font-size: 0.9rem; }}

/* Tabs, buttons, inputs */
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; }}
.stTabs [data-baseweb="tab"] {{ border-radius: 999px; padding: 6px 16px; background: rgba(255,255,255,0.05); }}
.stTabs [aria-selected="true"] {{ background: {GRADIENT} !important; }}
.stTabs [aria-selected="true"] p {{ color: #FFFFFF !important; font-weight: 700; }}
.stTabs [data-baseweb="tab"] p {{ color: {WHITE}; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}
[data-testid="stDataFrame"] {{ border-radius: 16px; overflow: hidden; }}
.footer {{ color: {MUTED}; font-size: 0.8rem; margin-top: 40px; padding-top: 16px; border-top: 1px solid rgba(255,255,255,0.08); }}
.footer a {{ color: {WHITE}; }}
</style>
"""


def setup_page() -> None:
    """Inject the shared styles. Call once at the top of every page."""
    st.markdown(CSS, unsafe_allow_html=True)


def esc(text) -> str:
    return html.escape(str(text))


# ---------------------------------------------------------------------------
# Flags
# ---------------------------------------------------------------------------
def flag_url(team_id: str) -> str:
    return f"app/static/flags/{team_id}.svg"


@lru_cache(maxsize=None)
def flag_data_uri(team_id: str) -> str | None:
    """Flag as a data URI, for dataframes and charts (which can't use app/static links)."""
    path = STATIC / "flags" / f"{team_id}.svg"
    if not path.exists():
        return None
    return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode()


def flag_img(team_id: str, size: str = "1em") -> str:
    return f'<img class="flag" style="height:{size}; width:calc({size} * 1.33);" src="{flag_url(team_id)}" alt="">'


def team_label(name: str, team_id: str, size: str = "1em") -> str:
    return f"{flag_img(team_id, size)}{esc(name)}"


# ---------------------------------------------------------------------------
# Photos and credits
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _credits(kind: str) -> dict:
    path = STATIC / kind / "credits.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def player_photo(player_id: str) -> tuple[str, dict | None]:
    """Return (url, credit). Falls back to the red/blue silhouette when there is no free photo."""
    credit = _credits("players").get(player_id)
    if credit and (STATIC / "players" / credit["file"]).exists():
        return f"app/static/players/{credit['file']}", credit
    return "app/static/players/_silhouette.svg", None


def has_player_photo(player_id: str) -> bool:
    return player_id in _credits("players")


def stadium_photo(venue: str) -> tuple[str | None, dict | None, str]:
    """Return (url, credit, city) for a venue name from the data."""
    key, city = STADIUMS.get(venue, (None, venue))
    credit = _credits("stadiums").get(key) if key else None
    if credit and (STATIC / "stadiums" / credit["file"]).exists():
        return f"app/static/stadiums/{credit['file']}", credit, city
    return None, None, city


def credit_line(credit: dict | None) -> str:
    if not credit:
        return ""
    return f"Photo: {esc(credit['author'] or 'Wikimedia Commons')} · {esc(credit['license'])}"


def all_credits() -> dict:
    return {"stadiums": _credits("stadiums"), "players": _credits("players")}


# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------
def metric_card(icon: str, label: str, value, sub: str = "") -> str:
    return (
        f'<div class="glass metric-card"><div class="icon">{icon}</div>'
        f'<div class="label">{esc(label)}</div><div class="value">{value}</div>'
        f'<div class="sub">{sub}</div></div>'
    )


def metric_row(cards: list[str]) -> None:
    cols = st.columns(len(cards))
    for col, card in zip(cols, cards):
        col.markdown(card, unsafe_allow_html=True)


def page_header(kicker: str, title: str, blurb: str = "") -> None:
    st.markdown(
        f'<div class="kicker" style="color:{RED}; font-weight:700; letter-spacing:0.2em; '
        f'text-transform:uppercase; font-size:0.8rem;">{esc(kicker)}</div>'
        f'<h1 style="margin-top:0; padding-top:0;"><span class="grad-text">{esc(title)}</span></h1>'
        + (f'<p style="color:{MUTED}; margin-top:-6px;">{esc(blurb)}</p>' if blurb else ""),
        unsafe_allow_html=True,
    )


def player_card(player_id: str, name: str, team: str, team_id: str, meta: str = "", badge: str = "") -> str:
    url, credit = player_photo(player_id)
    title = esc(credit_line(credit)) if credit else "No free photo available"
    return (
        f'<div class="photo-card" title="{title}">'
        + (f'<div class="badge">{esc(badge)}</div>' if badge else "")
        + f'<img class="photo" src="{url}" alt="{esc(name)}">'
        f'<div class="caption"><div class="name">{esc(name)}</div>'
        f'<div class="meta">{flag_img(team_id)}{esc(team)}{(" · " + meta) if meta else ""}</div></div></div>'
    )


def stadium_card(venue: str, meta: str = "") -> str:
    url, credit, city = stadium_photo(venue)
    img = f'<img class="photo wide" src="{url}" alt="">' if url else '<div style="aspect-ratio:16/10; background:' + GRADIENT + ';"></div>'
    return (
        f'<div class="photo-card" title="{esc(credit_line(credit))}">{img}'
        f'<div class="caption"><div class="name">{esc(city)}</div><div class="meta">{esc(meta or venue)}</div></div></div>'
    )


def footer() -> None:
    st.markdown(
        '<div class="footer">Data: FIFA Training Centre post-match reports, via the '
        '<a href="https://github.com/Alamyy/Worldcup26">Worldcup26 dataset</a> by Alamyy (CC BY 4.0), '
        "cleaned and reshaped for this app. Photos from Wikimedia Commons under free licences; flags from "
        "flag-icons (MIT). Full photo credits are on the Credits page. Not affiliated with FIFA.</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
def style_chart(fig, height: int | None = None, **layout):
    """One consistent look for every Plotly chart."""
    base = dict(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.02)",
        font=dict(family="Inter, sans-serif", color=WHITE, size=13),
        margin=dict(l=10, r=10, t=20, b=10),
        hoverlabel=dict(bgcolor="#141B45", bordercolor=BLUE, font=dict(family="Inter, sans-serif")),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    if height:
        base["height"] = height
    fig.update_layout(**(base | layout))
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.1)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.1)")
    return fig
