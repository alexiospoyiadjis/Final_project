"""City detail — map-first.

The map is the primary surface: every saved place in the city is pinned,
with a distinct gold pin for places any of your friends have also rated.
Below the map: places without coordinates (so nothing is hidden), then
the full filterable card grid.
"""
import pandas as pd
import streamlit as st

from .. import db, state
from ..theme import COLORS, colorways


def render(city: str) -> None:
    user = st.session_state.user
    places = [p for p in st.session_state.places if p.city == city]

    if st.button("← Back to cities", key="city_back"):
        st.session_state.selected_city = None
        st.rerun()

    st.markdown(f"<h1>{city}</h1>", unsafe_allow_html=True)

    if not places:
        st.info(f"No places saved in {city} yet.")
        return

    # ── Friend-rating overlay ──────────────────────────────────────────
    friend_keys = db.friend_rated_keys(user.id)

    def friend_rated(p) -> bool:
        return (p.name.lower(), p.city.lower()) in friend_keys

    # ── Map (pins, with friend-rated highlighted in gold) ──────────────
    mappable = [p for p in places if p.latitude is not None
                and p.longitude is not None]
    unpinned = [p for p in places if p.latitude is None
                or p.longitude is None]

    friend_count = sum(1 for p in mappable if friend_rated(p))
    st.markdown(
        f"<div style='font-size:12px; color:{COLORS['muted']}; "
        f"margin-bottom: 10px;'>"
        f"📍 {len(mappable)} on the map"
        f"{f' · ✨ {friend_count} also rated by friends' if friend_count else ''}"
        f"{f' · {len(unpinned)} without coordinates' if unpinned else ''}"
        f"</div>",
        unsafe_allow_html=True,
    )

    if mappable:
        df = pd.DataFrame([
            {
                "lat": p.latitude,
                "lon": p.longitude,
                "name": p.name,
                "color": COLORS["gold"] if friend_rated(p) else COLORS["terracotta"],
                "size": 140 if friend_rated(p) else 80,
            }
            for p in mappable
        ])
        st.map(df, latitude="lat", longitude="lon",
               color="color", size="size")

        # Tiny legend
        st.markdown(
            f"""
            <div style="display:flex; gap:18px; font-size:11px;
                        color:{COLORS['muted']}; margin: 8px 0 18px; align-items:center;">
              <span><span style="display:inline-block; width:9px; height:9px;
                                  border-radius:50%; background:{COLORS['terracotta']};
                                  margin-right:6px;"></span>Your saved spots</span>
              {f'<span><span style="display:inline-block; width:11px; height:11px; border-radius:50%; background:{COLORS["gold"]}; margin-right:6px;"></span>Also rated by a friend</span>' if friend_count else ''}
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.info(
            "None of these places have coordinates yet. Add an address when "
            "saving a place and Curora will geocode it onto the map."
        )

    # ── Places without coords (so they're not hidden) ──────────────────
    if unpinned:
        with st.expander(f"Without coordinates · {len(unpinned)}", expanded=False):
            for p in unpinned:
                col1, col2 = st.columns([5, 1])
                with col1:
                    st.markdown(
                        f"<div style='padding: 6px 0;'>"
                        f"<b>{p.category_emoji} {p.name}</b> "
                        f"<span style='font-size:11px; color:{COLORS['muted']};'>"
                        f"· {p.category} · {p.vibe}</span></div>",
                        unsafe_allow_html=True,
                    )
                with col2:
                    if st.button("Open", key=f"unpinned_{p.id}",
                                 use_container_width=True):
                        st.session_state.selected_place_id = p.id
                        st.rerun()

    # ── Filter + sort + grid ───────────────────────────────────────────
    st.markdown("<div class='curora-divider'></div>"
                "<h3>All places</h3>", unsafe_allow_html=True)

    cats = ["All"] + sorted({p.category for p in places})
    st.session_state.setdefault("city_filter", "All")
    selected = st.session_state.city_filter
    if selected not in cats:
        selected = "All"

    head_cols = st.columns([3, 2])
    with head_cols[0]:
        st.markdown(
            f"<div style='color:{COLORS['muted']}; font-size:12px; "
            f"padding-top:6px;'>{len(places)} total</div>",
            unsafe_allow_html=True,
        )
    with head_cols[1]:
        sort_by = st.selectbox(
            "Sort", ["Recently saved", "Highest rated", "Name (A → Z)"],
            key="city_sort", label_visibility="collapsed",
        )

    cat_cols = st.columns(min(len(cats), 6))
    for i, cat in enumerate(cats):
        with cat_cols[i % len(cat_cols)]:
            label = f"● {cat}" if cat == selected else cat
            if st.button(label, key=f"cat_{cat}", use_container_width=True):
                st.session_state.city_filter = cat
                st.rerun()

    visible = [p for p in places if selected == "All" or p.category == selected]
    if sort_by == "Highest rated":
        visible.sort(key=lambda p: ((p.rating or -1), p.saved_at), reverse=True)
    elif sort_by == "Name (A → Z)":
        visible.sort(key=lambda p: p.name.lower())

    if not visible:
        st.info(f"No {selected.lower()} places saved in {city} yet.")
        return

    grid_cols = st.columns(2)
    for i, p in enumerate(visible):
        with grid_cols[i % 2]:
            color = colorways(p.category)
            is_fr = friend_rated(p)

            rating_html = ""
            if p.rating is not None:
                stars = "★" * int(round(p.rating)) + "☆" * (5 - int(round(p.rating)))
                rating_html = (
                    f"<div style='color:{COLORS['gold']}; font-size:11px; margin-top:2px;'>"
                    f"{stars} {p.rating:.1f}</div>"
                )
            badge_html = (
                f"<div style='display:inline-block; background:{COLORS['gold']}; "
                f"color: white; font-size: 9px; letter-spacing: 0.5px; "
                f"padding: 2px 8px; border-radius: 999px; margin-top: 4px;'>"
                f"FRIEND RATED</div>"
            ) if is_fr else ""
            visited_html = (
                "<div class='curora-visited-check'>VISITED ✓</div>"
                if p.visited else ""
            )
            address_html = (
                f"<div style='opacity: 0.75; font-size: 10px; margin-top: 2px;'>"
                f"📍 {p.address}</div>" if p.address else ""
            )

            # Visual states layered: visited → desaturate; friend-rated → gold glow
            classes = ["curora-place-card"]
            if p.visited:
                classes.append("curora-place-card-visited")
            extra_style = (
                f"box-shadow: 0 0 0 2px {COLORS['gold']}, 0 8px 24px rgba(201, 169, 110, 0.35);"
                if is_fr else ""
            )

            # Visited cards get a softer, more "memory" gradient.
            if p.visited:
                gradient = (
                    f"linear-gradient(180deg, {color}66, {color}33), "
                    f"linear-gradient(180deg, {COLORS['stone']}aa, {COLORS['cream']})"
                )
            else:
                gradient = f"linear-gradient(180deg, {color}cc, {color}99)"

            st.markdown(
                f"""
                <div class="{' '.join(classes)}" style="
                    background: {gradient};
                    color: white;
                    border-radius: 14px;
                    padding: 16px;
                    min-height: 180px;
                    display: flex; flex-direction: column;
                    justify-content: space-between;
                    margin-bottom: 10px;
                    transition: transform 0.2s ease, box-shadow 0.2s ease;
                    {extra_style}">
                  <div style="font-size: 36px; text-align:center;">{p.category_emoji}</div>
                  <div>
                    <div style="font-weight: 500; font-size: 14px;">{p.name}</div>
                    <div style="opacity: 0.75; font-size: 10px;">
                      {p.category} · {p.vibe}
                    </div>
                    {address_html}
                    {rating_html}
                    {visited_html}
                    {badge_html}
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("View →", key=f"view_{p.id}", use_container_width=True):
                st.session_state.selected_place_id = p.id
                st.rerun()
