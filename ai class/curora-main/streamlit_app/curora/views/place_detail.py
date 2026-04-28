"""Single-place detail with rating, address, friend ratings, share + visited toggle.

Equivalent of PlaceDetailView.swift but extended with the new prof-feedback features:
address with Google Maps link, ranking history from friends, and a "Share to a
friend" action that copies the place into their collection.
"""
from urllib.parse import quote_plus

import streamlit as st

from .. import db, state, storage
from ..theme import COLORS, colorways


def render(place_id: str) -> None:
    place = state.find_place(place_id)
    if place is None:
        st.warning("Place not found.")
        if st.button("← Back"):
            st.session_state.selected_place_id = None
            st.rerun()
        return

    user = st.session_state.user
    is_friend_view = state.is_friend_place(place_id)
    owner = state.friend_owner(place_id) if is_friend_view else None

    if st.button("← Back", key="detail_back"):
        st.session_state.selected_place_id = None
        st.rerun()

    if is_friend_view:
        st.markdown(
            f"<div class='curora-banner' style='margin-bottom:18px;'>"
            f"👀 &nbsp; You're viewing <b>{owner}</b>'s saved place. "
            f"Tap <b>Save to my boards</b> below to keep your own copy.</div>",
            unsafe_allow_html=True,
        )

    color = colorways(place.category)
    img = storage.load_image(place.image_path) if place.image_path else None
    if img is not None:
        st.image(img, use_container_width=True)
    else:
        st.markdown(
            f"""<div class="curora-hero" style="
                background: linear-gradient(135deg, {color}f2, {color}aa);">
                {place.category_emoji}</div>""",
            unsafe_allow_html=True,
        )

    st.markdown(f"<h1>{place.name}</h1>", unsafe_allow_html=True)
    st.markdown(
        f"<span class='curora-pill'>{place.category_emoji} {place.category}</span>"
        f"<span class='curora-pill'>✨ {place.vibe}</span>"
        f"<span class='curora-pill'>📍 {place.city}</span>",
        unsafe_allow_html=True,
    )
    st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)

    # ── Address + map + Google Maps link ────────────────────────────────
    if place.address or place.latitude is not None:
        maps_query = quote_plus(
            f"{place.name} {place.address or place.city}"
        )
        maps_url = f"https://www.google.com/maps/search/?api=1&query={maps_query}"
        st.markdown("<div class='curora-label'>ADDRESS</div>",
                    unsafe_allow_html=True)
        if place.address:
            st.markdown(
                f"<div style='font-size:14px; line-height:1.5;'>{place.address}</div>",
                unsafe_allow_html=True,
            )
        if place.latitude is not None and place.longitude is not None:
            import pandas as pd
            df = pd.DataFrame([{"lat": place.latitude, "lon": place.longitude}])
            st.map(df, latitude="lat", longitude="lon", zoom=14, size=120)
        st.markdown(
            f"<a href='{maps_url}' target='_blank' "
            f"style='color:{COLORS['terracotta']}; font-size:12px;'>"
            f"🗺  Open in Google Maps ↗</a>",
            unsafe_allow_html=True,
        )
        st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)

    if place.notes:
        st.markdown(
            f"<div class='curora-label'>{'THEIR NOTE' if is_friend_view else 'YOUR NOTE'}</div>"
            f"<div style='font-style: italic; font-size: 15px; line-height: 1.7;'>"
            f"\u201C{place.notes}\u201D</div>",
            unsafe_allow_html=True,
        )
        st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)

    # ── Rating ──────────────────────────────────────────────────────────
    if not is_friend_view:
        st.markdown("<div class='curora-label'>YOUR RATING</div>",
                    unsafe_allow_html=True)
        current = float(place.rating) if place.rating is not None else 0.0
        new_rating = st.slider(
            "Rating", 0.0, 5.0, current, 0.5,
            key=f"rating_{place.id}", label_visibility="collapsed",
            help="Drag to rate this place from 0 to 5 stars.",
        )
        if new_rating != current:
            db.set_rating(place.id, place.user_id, new_rating if new_rating > 0 else None)
            state.refresh_places()
            st.rerun()
        if place.rating is not None:
            full = int(round(place.rating))
            st.markdown(
                f"<div style='color:{COLORS['gold']}; font-size:18px;'>"
                f"{'★' * full}{'☆' * (5 - full)} &nbsp;"
                f"<span style='font-size:13px; color:{COLORS['muted']};'>"
                f"{place.rating:.1f}/5</span></div>",
                unsafe_allow_html=True,
            )
    elif place.rating is not None:
        full = int(round(place.rating))
        st.markdown(
            f"<div class='curora-label'>{owner.upper()}'S RATING</div>"
            f"<div style='color:{COLORS['gold']}; font-size:18px;'>"
            f"{'★' * full}{'☆' * (5 - full)} &nbsp;"
            f"<span style='font-size:13px; color:{COLORS['muted']};'>"
            f"{place.rating:.1f}/5</span></div>",
            unsafe_allow_html=True,
        )

    # ── Friend rating average ───────────────────────────────────────────
    friend_ratings = db.friend_ratings_for_place(user.id, place.name, place.city)
    if friend_ratings:
        avg = sum(r for _, r in friend_ratings) / len(friend_ratings)
        rows_html = "".join(
            f"<div style='display:flex; justify-content:space-between; "
            f"font-size:12px; padding: 4px 0;'>"
            f"<span>{name}</span>"
            f"<span style='color:{COLORS['gold']};'>★ {r:.1f}</span></div>"
            for name, r in friend_ratings
        )
        st.markdown(
            f"<div class='curora-divider'></div>"
            f"<div class='curora-label'>FRIENDS HAVE RATED THIS</div>"
            f"<div class='curora-card'>"
            f"<div style='display:flex; justify-content:space-between; "
            f"align-items:baseline; margin-bottom: 8px;'>"
            f"<span style='font-family: Cormorant Garamond, serif; font-size: 22px;'>"
            f"★ {avg:.1f}</span>"
            f"<span style='font-size:11px; color:{COLORS['muted']};'>"
            f"{len(friend_ratings)} friend{'s' if len(friend_ratings) != 1 else ''}</span>"
            f"</div>{rows_html}</div>",
            unsafe_allow_html=True,
        )

    # ── Source link ────────────────────────────────────────────────────
    if place.source_url:
        st.markdown(
            f"<div class='curora-divider'></div>"
            f"<div class='curora-label'>SOURCE</div>"
            f"<a href='{place.source_url}' target='_blank' "
            f"style='color:{COLORS['terracotta']};'>"
            f"{place.source_emoji} Saved from {place.source_display} ↗</a>",
            unsafe_allow_html=True,
        )

    st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)

    # ── Action row ──────────────────────────────────────────────────────
    if is_friend_view:
        if st.button("Save to my boards", key="copy_friend_place",
                     use_container_width=True):
            new_place = db.share_place(place.id, place.user_id, user.id)
            if new_place:
                state.refresh_places()
                st.success(f"Saved {new_place.name} to your boards ✓")
                st.session_state.selected_place_id = new_place.id
                st.rerun()
            else:
                st.info("You already have this place saved.")
        return

    # Owner of the place: visited toggle + share + delete
    c1, c2 = st.columns(2)
    with c1:
        label = "Visited ✓" if place.visited else "Mark as Visited"
        if st.button(label, key=f"toggle_visited_{place.id}", use_container_width=True):
            db.set_visited(place.id, place.user_id, not place.visited)
            state.refresh_places()
            st.rerun()
    with c2:
        if st.button("Delete place", key=f"delete_{place.id}", use_container_width=True):
            storage.delete_place_image(place.image_path)
            db.delete_place(place.id, place.user_id)
            state.refresh_places()
            st.session_state.selected_place_id = None
            st.success("Place deleted.")
            st.rerun()

    # Share with a friend
    friends_rows = db.list_friends(user.id)
    if friends_rows:
        st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)
        st.markdown("<div class='curora-label'>SHARE WITH A FRIEND</div>",
                    unsafe_allow_html=True)
        opts = {f"{f['display_name'] or f['email']}": f["id"] for f in friends_rows}
        choice = st.selectbox(
            "Friend", list(opts.keys()),
            key=f"share_target_{place.id}", label_visibility="collapsed",
        )
        if st.button(f"Send to {choice}", key=f"share_btn_{place.id}",
                     use_container_width=True):
            try:
                shared = db.share_place(place.id, user.id, opts[choice])
                if shared:
                    st.success(f"Shared with {choice} ✓")
                else:
                    st.info(f"{choice} already has this place.")
            except ValueError as e:
                st.error(str(e))
