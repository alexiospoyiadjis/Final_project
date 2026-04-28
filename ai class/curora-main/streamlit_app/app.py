"""Curora — Streamlit entry point.

Routes between onboarding screens and the main app the same way ContentView.swift
does on iOS:  Splash → Login → Connect → Importing → Main (Boards | Search | Trip | Profile).
"""
import streamlit as st

from curora import db, state
from curora.theme import COLORS, apply_theme
from curora import db
from curora import ai
from curora.views import (
    add_place,
    city_board,
    connect_accounts,
    discover,
    friends,
    home,
    importing,
    login,
    place_detail,
    profile,
    search,
    splash,
    trip,
)


st.set_page_config(
    page_title="Curora",
    page_icon="📍",
    layout="centered",
    initial_sidebar_state="collapsed",
)

db.init_db()
apply_theme()
state.init_state()


# ─────────────────────── Routing ────────────────────────
ss = st.session_state

# Auto-advance to login once splash has been seen
if not ss.user and ss.has_seen_splash and ss.screen == "splash":
    state.goto("login")
if ss.user and ss.screen in ("splash", "login"):
    state.goto("main")

screen = ss.screen


def _render_main() -> None:
    """The four-tab main app, with floating add button + drill-down screens."""
    user = ss.user
    if user is None:
        state.goto("login")
        st.rerun()
        return

    # Lazy-load on first render after login (the iOS equivalent of
    # PlacesViewModel.startListening on .onAppear)
    if not ss.places:
        state.refresh_places()

    if ss.show_add_place:
        add_place.render()
        return

    if ss.selected_place_id:
        place_detail.render(ss.selected_place_id)
        return

    if ss.tab == "boards" and ss.selected_city:
        city_board.render(ss.selected_city)
        return

    # Friends-tab badge: number of incoming requests waiting
    pending = len(db.list_incoming_requests(user.id))
    friends_label = f"👥  Friends ({pending})" if pending else "👥  Friends"

    tabs = [
        ("boards",   "🗂  Boards"),
        ("search",   "🔍  Search"),
        ("trip",     "🗺  Trip"),
        ("discover", "✨  Discover"),
        ("friends",  friends_label),
        ("profile",  "👤  Profile"),
    ]
    cols = st.columns(len(tabs) + 1)
    for i, (tab_id, label) in enumerate(tabs):
        with cols[i]:
            is_active = ss.tab == tab_id
            if st.button(
                ("● " + label) if is_active else label,
                key=f"tab_{tab_id}", use_container_width=True,
            ):
                state.set_tab(tab_id)
                st.rerun()
    with cols[-1]:
        if st.button("➕ Add", key="tab_add", use_container_width=True):
            ss.show_add_place = True
            st.rerun()

    st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)

    if ss.tab == "boards":
        home.render()
    elif ss.tab == "search":
        search.render()
    elif ss.tab == "trip":
        trip.render()
    elif ss.tab == "discover":
        discover.render()
    elif ss.tab == "friends":
        friends.render()
    elif ss.tab == "profile":
        profile.render()


# Dispatch
if screen == "splash":
    splash.render()
elif screen == "login":
    login.render()
elif screen == "connect":
    connect_accounts.render()
elif screen == "importing":
    importing.render()
else:
    _render_main()


# Footer
st.markdown(
    f"<div style='text-align:center; padding: 24px 0 8px; color:{COLORS['muted']};"
    f"font-size: 10px; letter-spacing: 1.5px;'>CURORA · YOUR SAVED SPOTS, FINALLY HOME</div>",
    unsafe_allow_html=True,
)
