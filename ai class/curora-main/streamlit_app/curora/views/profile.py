"""Profile + stats — equivalent of ProfileView.swift."""
from collections import Counter

import streamlit as st

from .. import seed, state
from ..theme import COLORS


def render() -> None:
    user = st.session_state.user
    first = (user.display_name or user.email).split(" ")[0].split("@")[0]

    c1, c2 = st.columns([5, 1])
    with c1:
        st.markdown("<h1>Profile</h1>", unsafe_allow_html=True)
    with c2:
        if st.button("Sign out", key="profile_signout", use_container_width=True):
            state.logout()
            st.rerun()

    st.markdown(
        f"""
        <div style="text-align:center; margin: 20px 0 24px;">
          <div style="background: linear-gradient(135deg, {COLORS['blush']}, {COLORS['terracotta']});
                      width:72px; height:72px; border-radius:50%; line-height:72px;
                      margin: 0 auto 12px; color:white; font-family: 'Cormorant Garamond', serif;
                      font-size: 32px;">{first[:1].upper()}</div>
          <div style="font-family: 'Cormorant Garamond', serif; font-size: 24px;
                      font-weight: 500;">{first}</div>
          <div style="font-size: 12px; color:{COLORS['muted']};">{user.email}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    places = st.session_state.places
    boards = state.boards()

    s1, s2, s3 = st.columns(3)
    for col, value, label in (
        (s1, len(places), "Saved"),
        (s2, len(boards), "Cities"),
        (s3, state.visited_count(), "Visited"),
    ):
        col.markdown(
            f"<div style='text-align:center;'>"
            f"<div class='curora-stat-value'>{value}</div>"
            f"<div class='curora-stat-label'>{label}</div></div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)

    if not places:
        st.info("No places saved yet. Tap **+ Add** above to start your collection.")
        if st.button("📍  Load demo places", key="profile_seed",
                     use_container_width=True):
            seed.seed_user(user.id)
            state.refresh_places()
            st.rerun()
        return

    # Cities breakdown
    st.markdown("<h2>Places by City</h2>", unsafe_allow_html=True)
    total = len(places)
    for board in boards[:6]:
        pct = len(board.places) / total
        st.markdown(
            f"""
            <div class="curora-card">
              <div style="display:flex; justify-content:space-between; font-size: 13px;">
                <b>{board.city}</b>
                <span style="color:{COLORS['muted']}; font-size:11px;">
                  {len(board.places)} saved · {board.visited_count} visited
                </span>
              </div>
              <div style="background:{COLORS['stone']}; height:3px; border-radius:2px;
                          margin-top: 8px;">
                <div style="background:{COLORS['terracotta']}cc; height:3px;
                            width: {pct * 100:.1f}%; border-radius:2px;"></div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Categories
    st.markdown("<h2>By Category</h2>", unsafe_allow_html=True)
    counts = Counter(p.category for p in places)
    cols = st.columns(3)
    for i, (cat, n) in enumerate(sorted(counts.items())):
        with cols[i % 3]:
            sample = next(p for p in places if p.category == cat)
            st.markdown(
                f"""
                <div class="curora-card" style="text-align:center;">
                  <div style="font-size: 26px;">{sample.category_emoji}</div>
                  <div class="curora-stat-value" style="font-size: 22px;">{n}</div>
                  <div style="font-size: 10px; color:{COLORS['muted']};">{cat}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Reset / re-seed
    st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)
    with st.expander("Settings"):
        if st.button("🔄  Reset to demo data",
                     key="profile_reset", use_container_width=True):
            seed.reset_user(user.id)
            state.refresh_places()
            st.success("Reset to fresh demo data.")
            st.rerun()

    # Top-rated
    rated = [p for p in places if p.rating is not None]
    if rated:
        st.markdown("<h2>Top Rated</h2>", unsafe_allow_html=True)
        for p in sorted(rated, key=lambda x: -(x.rating or 0))[:5]:
            stars = "★" * int(round(p.rating)) + "☆" * (5 - int(round(p.rating)))
            st.markdown(
                f"""
                <div class="curora-card" style="display:flex; justify-content:space-between;
                     align-items:center;">
                  <div>
                    <div style="font-weight:500;">{p.category_emoji} {p.name}</div>
                    <div style="font-size: 11px; color:{COLORS['muted']};">{p.city}</div>
                  </div>
                  <div style="color:{COLORS['gold']}; font-size: 14px;">
                    {stars} <span style="color:{COLORS['muted']}; font-size:11px;">
                    {p.rating:.1f}</span>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
