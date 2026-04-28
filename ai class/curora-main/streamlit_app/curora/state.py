"""Session-state helpers — the Streamlit equivalent of @AppStorage and @Observable.

Holds the current user, active screen, and a cached list of places. All
mutations go through these functions so view code stays declarative.
"""
from __future__ import annotations

from typing import Optional

import streamlit as st

from . import db
from .models import AppUser, Board, Place


SCREENS = (
    "splash",
    "login",
    "connect",
    "importing",
    "main",
)


def init_state() -> None:
    ss = st.session_state
    ss.setdefault("user", None)             # AppUser or None
    ss.setdefault("screen", "splash")
    ss.setdefault("has_seen_splash", False)
    ss.setdefault("has_connected", False)
    ss.setdefault("has_imported", False)
    ss.setdefault("tab", "boards")          # boards | search | trip | profile
    ss.setdefault("selected_city", None)
    ss.setdefault("selected_place_id", None)
    ss.setdefault("show_add_place", False)
    ss.setdefault("places", [])
    ss.setdefault("friend_places", [])
    ss.setdefault("selected_friend_id", None)
    ss.setdefault("error", "")
    ss.setdefault("toast", "")


def login(user: AppUser) -> None:
    st.session_state.user = user
    refresh_places()


def logout() -> None:
    ss = st.session_state
    ss.user = None
    ss.places = []
    ss.screen = "login"
    ss.tab = "boards"
    ss.selected_city = None
    ss.selected_place_id = None
    ss.has_connected = False
    ss.has_imported = False


def refresh_places() -> None:
    user: Optional[AppUser] = st.session_state.user
    if user:
        st.session_state.places = db.list_places(user.id)
        st.session_state.friend_places = db.list_friend_places(user.id, limit=50)
    else:
        st.session_state.places = []
        st.session_state.friend_places = []


def goto(screen: str) -> None:
    st.session_state.screen = screen


def set_tab(tab: str) -> None:
    st.session_state.tab = tab
    st.session_state.selected_city = None
    st.session_state.selected_place_id = None
    st.session_state.selected_friend_id = None


# ─────────────────── Derived data (cheap to recompute) ───────────────────
def cities() -> list[str]:
    return sorted({p.city for p in st.session_state.places if p.city})


def boards() -> list[Board]:
    grouped: dict[str, list[Place]] = {}
    for p in st.session_state.places:
        grouped.setdefault(p.city, []).append(p)
    return sorted(
        [Board(city=c, places=ps) for c, ps in grouped.items()],
        key=lambda b: -len(b.places),
    )


def visited_count() -> int:
    return sum(1 for p in st.session_state.places if p.visited)


def search(query: str) -> list[Place]:
    q = query.strip().lower()
    if not q:
        return list(st.session_state.places)
    return [
        p for p in st.session_state.places
        if q in p.name.lower()
        or q in p.city.lower()
        or q in p.category.lower()
        or q in p.vibe.lower()
        or q in p.notes.lower()
        or q in p.address.lower()
    ]


def find_place(place_id: str) -> Optional[Place]:
    for p in st.session_state.places:
        if p.id == place_id:
            return p
    for p, _, _ in st.session_state.get("friend_places", []):
        if p.id == place_id:
            return p
    return None


def is_friend_place(place_id: str) -> bool:
    """True if the given place_id belongs to a friend (read-only context)."""
    user = st.session_state.user
    if not user:
        return False
    own_ids = {p.id for p in st.session_state.places}
    if place_id in own_ids:
        return False
    return any(p.id == place_id for p, _, _ in st.session_state.get("friend_places", []))


def friend_owner(place_id: str) -> Optional[str]:
    for p, friend_name, _ in st.session_state.get("friend_places", []):
        if p.id == place_id:
            return friend_name
    return None
