"""Search & filter — equivalent of SearchView.swift."""
import streamlit as st

from .. import state
from ..theme import COLORS, colorways


def render() -> None:
    st.markdown("<h1>Search</h1>", unsafe_allow_html=True)

    query = st.text_input(
        "search", placeholder="Restaurants, cafés, cities…",
        label_visibility="collapsed", key="search_query",
    )

    cities = state.cities()
    cats = sorted({p.category for p in st.session_state.places})

    cols = st.columns([1, 1, 1])
    with cols[0]:
        sel_city = st.selectbox(
            "City", ["All cities"] + cities, key="search_city",
        )
    with cols[1]:
        sel_cat = st.selectbox(
            "Category", ["All categories"] + cats, key="search_cat",
        )
    with cols[2]:
        sort_by = st.selectbox(
            "Sort", ["Recently saved", "Highest rated", "Name (A → Z)"],
            key="search_sort",
        )

    results = state.search(query)
    if sel_city != "All cities":
        results = [p for p in results if p.city == sel_city]
    if sel_cat != "All categories":
        results = [p for p in results if p.category == sel_cat]

    if sort_by == "Highest rated":
        results.sort(key=lambda p: ((p.rating or -1), p.saved_at), reverse=True)
    elif sort_by == "Name (A → Z)":
        results.sort(key=lambda p: p.name.lower())
    # "Recently saved" is the default order from state.search()

    st.markdown(
        f"<div style='font-size:11px; color:{COLORS['muted']}; "
        f"letter-spacing:0.3px; margin-top:8px;'>"
        f"{len(results)} place{'s' if len(results) != 1 else ''}</div>",
        unsafe_allow_html=True,
    )
    st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)

    if not results:
        st.info("No matches yet. Try a different name, city, or category.")
        return

    for p in results:
        accent = colorways(p.category)
        rating_str = f" · ★ {p.rating:.1f}" if p.rating is not None else ""
        address_str = (
            f"<div style='font-size: 10px; color:{COLORS['muted']}; margin-top:2px;'>"
            f"📍 {p.address}</div>"
        ) if p.address else ""
        c1, c2 = st.columns([5, 1])
        with c1:
            st.markdown(
                f"""
                <div style="display:flex; align-items:center; gap:14px;
                            padding: 12px 6px; border-bottom: 0.5px solid {COLORS['stone']};">
                  <div style="background:{accent}22; width:44px; height:44px;
                              border-radius:10px; line-height:44px; text-align:center;
                              font-size:20px;">{p.category_emoji}</div>
                  <div>
                    <div style="font-weight: 500; font-size: 14px;">{p.name}</div>
                    <div style="font-size: 11px; color: {COLORS['muted']};">
                      {p.city} · {p.category} · {p.vibe}{rating_str}
                    </div>
                    {address_str}
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with c2:
            if st.button("→", key=f"sr_{p.id}", use_container_width=True):
                st.session_state.selected_place_id = p.id
                st.rerun()
