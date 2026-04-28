"""Home — city tile grid.

The main entry point of the app: a grid of cities you've saved places in.
Tap one to drop into the map-first city view. Below the grid, a small
"Friends' Recent Picks" strip if any friends have shared activity.
"""
from datetime import datetime

import streamlit as st

from .. import state
from ..models import Board
from ..theme import COLORS, city_palette


def _greeting() -> str:
    h = datetime.now().hour
    if 5 <= h < 12: return "Good morning"
    if 12 <= h < 18: return "Good afternoon"
    return "Good evening"


def render() -> None:
    user = st.session_state.user
    first = (user.display_name or user.email).split(" ")[0].split("@")[0]

    boards = state.boards()
    places = st.session_state.places

    # ── Header ──────────────────────────────────────────────────────────
    st.markdown(
        f"""
        <div style="display:flex; align-items:flex-start; justify-content:space-between;
                    margin-bottom: 22px;">
          <div>
            <div style="font-size:13px; color:{COLORS['muted']};">{_greeting()},</div>
            <h1 style="margin: 4px 0 0;">{first}</h1>
          </div>
          <div style="background: linear-gradient(135deg, {COLORS['blush']}, {COLORS['terracotta']});
                      width:42px; height:42px; border-radius:50%; line-height:42px;
                      text-align:center; color:white; font-family:Cormorant Garamond, serif;
                      font-size: 18px;">{first[:1].upper()}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Stat strip ──────────────────────────────────────────────────────
    c1, c2, c3 = st.columns(3)
    for col, value, label in (
        (c1, len(places), "Saved"),
        (c2, len(boards), "Cities"),
        (c3, state.visited_count(), "Visited"),
    ):
        col.markdown(
            f"<div style='text-align:center;'>"
            f"<div class='curora-stat-value'>{value}</div>"
            f"<div class='curora-stat-label'>{label}</div></div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)

    # ── City tiles ──────────────────────────────────────────────────────
    if boards:
        head_cols = st.columns([3, 2])
        with head_cols[0]:
            st.markdown(
                "<h2 style='margin-bottom: 4px;'>Your Cities</h2>",
                unsafe_allow_html=True,
            )
        with head_cols[1]:
            st.markdown(
                f"<div style='font-size:11px; color:{COLORS['muted']}; "
                f"text-align:right; padding-top:18px;'>"
                f"Tap a city to see all your spots on the map</div>",
                unsafe_allow_html=True,
            )

        # Two-column responsive tile grid
        for i in range(0, len(boards), 2):
            row = boards[i:i + 2]
            cols = st.columns(2)
            for col, board in zip(cols, row):
                with col:
                    _render_city_tile(board)
    else:
        st.info(
            "No cities yet — tap **+ Add** above to save your first place. "
            "(Or open Profile and use **Load demo places** to populate the map.)"
        )

    # ── Friends' Recent Picks ───────────────────────────────────────────
    friend_places = st.session_state.get("friend_places", [])
    if friend_places:
        st.markdown(
            "<div class='curora-divider'></div>"
            "<h2>Friends' Recent Picks</h2>",
            unsafe_allow_html=True,
        )
        for p, friend_name, _ in friend_places[:5]:
            rating_str = f" · ★ {p.rating:.1f}" if p.rating else ""
            address_str = f" · 📍 {p.address}" if p.address else ""
            c1, c2 = st.columns([5, 1])
            with c1:
                st.markdown(
                    f"""<div class="curora-card" style="display:flex; gap:12px;
                                                          align-items:center;">
                          <div style="font-size: 22px;">{p.category_emoji}</div>
                          <div style="flex:1;">
                            <div style="font-weight:500; font-size: 14px;">
                              {p.name}
                              <span style="color:{COLORS['terracotta']}; font-size:10px;
                                           letter-spacing: 1px; margin-left: 6px;">
                                via {friend_name}
                              </span>
                            </div>
                            <div style="font-size:11px; color:{COLORS['muted']};">
                              {p.city} · {p.category}{rating_str}{address_str}
                            </div>
                          </div>
                        </div>""",
                    unsafe_allow_html=True,
                )
            with c2:
                if st.button("View →", key=f"home_friend_{p.id}",
                             use_container_width=True):
                    st.session_state.selected_place_id = p.id
                    st.rerun()


def _render_city_tile(board: Board) -> None:
    """Atmospheric city tile — three-stop gradient + grain texture."""
    c1, c2, c3 = city_palette(board.city)
    visited = board.visited_count
    pinned = sum(1 for p in board.places if p.latitude is not None)

    meta_bits = [f"{len(board.places)} place{'s' if len(board.places) != 1 else ''}"]
    if visited:
        meta_bits.append(f"{visited} visited")
    if pinned and pinned != len(board.places):
        meta_bits.append(f"{pinned} pinned")
    meta = " · ".join(meta_bits)

    st.markdown(
        f"""
        <div class="curora-city" style="
            background:
              radial-gradient(ellipse at 100% 0%, {c2}aa, transparent 55%),
              radial-gradient(ellipse at 0% 100%, {c3}cc, transparent 65%),
              linear-gradient(135deg, {c1} 0%, {c2} 65%, {c3} 130%);">
          <div class="curora-city-watermark">{board.emoji}</div>
          <div class="curora-city-content">
            <div class="curora-city-emoji">{board.emoji}</div>
            <div class="curora-city-name">{board.city}</div>
            <div class="curora-city-meta">{meta}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button(f"Open {board.city} →", key=f"city_tile_{board.city}",
                 use_container_width=True):
        st.session_state.selected_city = board.city
        st.rerun()
