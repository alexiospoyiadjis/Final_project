"""Color palette + global CSS injected into every page.

Mirrors Theme.swift from the iOS app so the look stays consistent.
"""
import base64

import streamlit as st


COLORS = {
    "cream":      "#F9F5EF",
    "warm_white": "#FDFAF6",
    "blush":      "#EDD9C8",
    "terracotta": "#C47B5A",
    "deep":       "#2C2118",
    "muted":      "#8A7466",
    "sage":       "#9BAE9A",
    "stone":      "#E3DDD6",
    "gold":       "#C9A96E",
    "navy":       "#0D0F1C",
    "rose":       "#C49E96",
    "charcoal":   "#1A1410",
}


# Inline SVG noise — mirrors the GrainOverlay from Theme.swift.
# Used as a background-image so cards/tiles get a subtle film-grain texture.
_GRAIN_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240">'
    '<filter id="n">'
    '<feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" stitchTiles="stitch"/>'
    '<feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.55 0"/>'
    '</filter>'
    '<rect width="240" height="240" filter="url(#n)"/>'
    '</svg>'
)
GRAIN_URI = "data:image/svg+xml;base64," + base64.b64encode(_GRAIN_SVG.encode()).decode()


CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;0,500;0,600;1,300&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [class*="css"] {{
    font-family: 'DM Sans', -apple-system, sans-serif;
    color: {COLORS['deep']};
}}

.stApp {{ background-color: {COLORS['cream']}; }}

h1, h2, h3, h4 {{
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    font-weight: 500 !important;
    color: {COLORS['deep']} !important;
    letter-spacing: -0.01em;
}}
h1 {{ font-size: 2.4rem !important; }}

.stTextInput > div > div > input,
.stTextArea textarea,
.stSelectbox > div > div {{
    background: {COLORS['warm_white']} !important;
    border: 0.5px solid {COLORS['stone']} !important;
    border-radius: 12px !important;
    color: {COLORS['deep']} !important;
    font-family: 'DM Sans', sans-serif !important;
}}

.stButton > button {{
    background: {COLORS['deep']};
    color: {COLORS['warm_white']};
    border: none;
    border-radius: 12px;
    padding: 0.6rem 1.4rem;
    font-family: 'DM Sans', sans-serif;
    font-weight: 500;
    letter-spacing: 0.5px;
    transition: transform 0.18s cubic-bezier(0.34, 1.56, 0.64, 1),
                background 0.25s ease,
                box-shadow 0.25s ease;
    box-shadow: 0 1px 2px rgba(44, 33, 24, 0.05);
}}
.stButton > button:hover {{
    transform: translateY(-2px);
    background: {COLORS['terracotta']};
    color: white;
    box-shadow: 0 6px 18px rgba(196, 123, 90, 0.35);
}}
.stButton > button:active {{ transform: translateY(0); }}
.stButton > button:focus {{ box-shadow: none !important; }}

[data-testid="stSidebar"] {{
    background: {COLORS['warm_white']};
    border-right: 0.5px solid {COLORS['stone']};
}}

.curora-card {{
    background: {COLORS['warm_white']};
    border: 0.5px solid {COLORS['stone']};
    border-radius: 16px;
    padding: 18px 20px;
    margin-bottom: 14px;
    box-shadow: 0 4px 12px rgba(44, 33, 24, 0.04);
}}

.curora-board-card {{
    background: var(--accent-bg, rgba(196, 123, 90, 0.07));
    border-left: 3px solid var(--accent, {COLORS['terracotta']});
    border-radius: 16px;
    padding: 22px 24px;
    margin-bottom: 14px;
}}

.curora-pill {{
    display: inline-block;
    padding: 5px 14px;
    border-radius: 999px;
    background: {COLORS['warm_white']};
    border: 0.5px solid {COLORS['stone']};
    font-size: 11px;
    color: {COLORS['muted']};
    margin-right: 6px;
    font-family: 'DM Sans', sans-serif;
}}

.curora-pill-active {{
    background: {COLORS['deep']};
    color: white;
    border-color: {COLORS['deep']};
}}

.curora-label {{
    font-size: 9px;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    color: {COLORS['muted']};
    font-weight: 500;
    margin-bottom: 6px;
}}

.curora-stat-value {{
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 28px;
    font-weight: 500;
    color: {COLORS['deep']};
}}
.curora-stat-label {{
    font-size: 9px;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    color: {COLORS['muted']};
}}

.curora-hero {{
    background: linear-gradient(135deg, {COLORS['terracotta']}cc, {COLORS['terracotta']}88);
    border-radius: 20px;
    padding: 40px 28px;
    color: white;
    text-align: center;
    font-size: 64px;
}}

.curora-banner {{
    background: {COLORS['gold']}15;
    border: 0.5px solid {COLORS['gold']}33;
    color: {COLORS['gold']};
    border-radius: 12px;
    padding: 12px 16px;
    font-size: 12px;
}}

.curora-divider {{
    height: 0.5px;
    background: {COLORS['stone']};
    margin: 20px 0;
}}

/* Atmospheric city tile — bold gradient + grain overlay */
.curora-city {{
    position: relative;
    overflow: hidden;
    border-radius: 22px;
    padding: 30px 26px;
    height: 200px;
    color: white;
    margin-bottom: 6px;
    box-shadow: 0 8px 28px rgba(13, 15, 28, 0.18);
    transition: transform 0.25s ease, box-shadow 0.25s ease;
}}
.curora-city:hover {{
    transform: translateY(-3px);
    box-shadow: 0 14px 38px rgba(13, 15, 28, 0.28);
}}
.curora-city::before {{
    content: "";
    position: absolute; inset: 0;
    background-image: url("{GRAIN_URI}");
    background-size: 240px 240px;
    opacity: 0.55;
    mix-blend-mode: overlay;
    pointer-events: none;
}}
.curora-city-watermark {{
    position: absolute;
    right: -16px; bottom: -32px;
    font-size: 168px; line-height: 1;
    opacity: 0.12;
    pointer-events: none;
    user-select: none;
}}
.curora-city-content {{ position: relative; z-index: 1; }}
.curora-city-emoji {{ font-size: 36px; line-height: 1; }}
.curora-city-name {{
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 32px; font-weight: 500; line-height: 1.05;
    margin-top: 12px;
    letter-spacing: -0.01em;
}}
.curora-city-meta {{
    font-size: 10px;
    letter-spacing: 1.4px;
    text-transform: uppercase;
    opacity: 0.78;
    margin-top: 6px;
    font-weight: 500;
}}

/* Visited place card — desaturated to read as "already done" */
.curora-place-card-visited {{
    filter: saturate(0.35) brightness(1.04);
    opacity: 0.92;
}}
.curora-visited-check {{
    display: inline-block;
    background: rgba(155, 174, 154, 0.95);
    color: white;
    font-size: 9px;
    font-weight: 600;
    letter-spacing: 1px;
    padding: 3px 9px;
    border-radius: 999px;
    margin-top: 6px;
}}

#MainMenu, footer, header {{ visibility: hidden; }}
.block-container {{ padding-top: 2rem; max-width: 920px; }}
</style>
"""


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def colorways(category: str) -> str:
    return {
        "Restaurant": COLORS["terracotta"],
        "Café": COLORS["sage"],
        "Hotel": COLORS["gold"],
        "Bar": COLORS["rose"],
        "Activity": COLORS["blush"],
    }.get(category, COLORS["muted"])


def city_accent(city: str) -> str:
    return {
        "Miami": COLORS["terracotta"],
        "New York": COLORS["deep"],
        "Paris": COLORS["gold"],
        "Los Angeles": COLORS["sage"],
        "London": COLORS["rose"],
    }.get(city, COLORS["muted"])


def city_palette(city: str) -> tuple[str, str, str]:
    """Three-stop gradient for the atmospheric city tile.

    Each city gets a mood: Miami warm-coral, NYC ink with a gold spark,
    Paris golden hour, LA sage-into-sunset, etc.
    """
    palettes = {
        "Miami":       (COLORS["terracotta"], COLORS["rose"],       COLORS["deep"]),
        "New York":    (COLORS["navy"],       COLORS["deep"],       COLORS["gold"]),
        "Paris":       ("#B8924E",            COLORS["gold"],       COLORS["charcoal"]),
        "Los Angeles": (COLORS["sage"],       COLORS["blush"],      COLORS["terracotta"]),
        "London":      (COLORS["muted"],      COLORS["rose"],       COLORS["deep"]),
        "Tokyo":       (COLORS["rose"],       COLORS["terracotta"], COLORS["navy"]),
        "Barcelona":   (COLORS["terracotta"], COLORS["gold"],       COLORS["sage"]),
        "Madrid":      (COLORS["gold"],       COLORS["terracotta"], COLORS["deep"]),
        "Mexico City": (COLORS["terracotta"], COLORS["sage"],       COLORS["deep"]),
        "Lisbon":      (COLORS["blush"],      COLORS["gold"],       COLORS["navy"]),
        "Rome":        (COLORS["gold"],       COLORS["terracotta"], COLORS["charcoal"]),
        "Berlin":      (COLORS["muted"],      COLORS["stone"],      COLORS["deep"]),
    }
    return palettes.get(
        city,
        (COLORS["muted"], COLORS["stone"], COLORS["deep"]),
    )
