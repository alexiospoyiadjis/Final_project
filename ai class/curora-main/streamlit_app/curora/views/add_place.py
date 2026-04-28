"""Add place form — equivalent of AddPlaceView.swift.

Includes an "✨ Auto-fill with AI" panel that uses Claude (via curora.ai)
to suggest category, vibe, address, and notes from just a place name +
city. Only shown when ANTHROPIC_API_KEY is configured in Streamlit secrets.
"""
from urllib.parse import urlparse

import streamlit as st

from .. import ai, db, geocode, state, storage
from ..models import CATEGORIES, VIBES, Place


# Form widget keys — declared so the AI auto-fill panel can pre-populate them.
FORM_KEYS = (
    "ap_name", "ap_city", "ap_country", "ap_address",
    "ap_category", "ap_vibe", "ap_notes",
)


def _extract_name(url: str) -> str:
    if not url:
        return "Saved Place"
    try:
        parsed = urlparse(url)
        parts = [p for p in parsed.path.split("/") if p]
        raw = parts[-1] if parts else parsed.netloc
        return raw.replace("-", " ").replace("_", " ").title() or "Saved Place"
    except Exception:
        return "Saved Place"


def _ensure_form_defaults() -> None:
    for key in FORM_KEYS:
        st.session_state.setdefault(key, "")
    st.session_state.setdefault("ap_category", CATEGORIES[0])
    st.session_state.setdefault("ap_vibe", VIBES[0])


def _autofill_panel() -> None:
    """Render the AI auto-fill expander above the form."""
    if not ai.is_available():
        return

    expander_label = (
        "✨  Auto-fill with AI (demo data)" if ai.is_demo_only()
        else "✨  Auto-fill with AI (Claude)"
    )
    with st.expander(expander_label, expanded=False):
        st.caption(
            "Type a place name and city — Claude will suggest category, "
            "vibe, address, and a short note. You can still edit everything below."
            + (" Currently using demo data — add an Anthropic API key for live responses."
               if ai.is_demo_only() else "")
        )
        c1, c2 = st.columns([3, 2])
        with c1:
            qa_name = st.text_input(
                "Place name", key="ap_qa_name",
                placeholder="e.g. Via Carota",
            )
        with c2:
            qa_city = st.text_input(
                "City", key="ap_qa_city", placeholder="e.g. New York",
            )
        qa_link = st.text_input(
            "Or paste a link (optional)", key="ap_qa_link",
            placeholder="https://www.instagram.com/…",
        )

        if st.button("✨ Auto-fill", key="ap_qa_btn", use_container_width=True):
            if not qa_name.strip() and not qa_link.strip():
                st.warning("Add a place name or a link first.")
                return
            with st.spinner("Asking Claude…"):
                suggestion = ai.autofill(qa_name, qa_city, qa_link)
            if suggestion is None:
                st.error("Couldn't reach the AI service. Try again or fill in manually.")
                return
            # Pre-fill the main form widgets, then rerun so they pick up the values
            st.session_state["ap_name"] = qa_name.strip() or suggestion.get("notes", "")[:40]
            st.session_state["ap_city"] = qa_city.strip()
            st.session_state["ap_address"] = suggestion["address"]
            st.session_state["ap_notes"] = suggestion["notes"]
            if suggestion["category"] in CATEGORIES:
                st.session_state["ap_category"] = suggestion["category"]
            if suggestion["vibe"] in VIBES:
                st.session_state["ap_vibe"] = suggestion["vibe"]
            st.success("Auto-filled below. Review and save.")
            st.rerun()


def render() -> None:
    _ensure_form_defaults()

    st.markdown("<h1>Save a Place</h1>", unsafe_allow_html=True)

    mode = st.radio(
        "Input mode", ["Manual", "Paste Link"],
        horizontal=True, label_visibility="collapsed", key="add_mode",
    )

    _autofill_panel()

    user = st.session_state.user

    with st.form("add_place_form", clear_on_submit=False):
        if mode == "Manual":
            uploaded = st.file_uploader(
                "Photo (optional)", type=["jpg", "jpeg", "png", "webp"],
                key="add_photo",
            )
            name = st.text_input(
                "Place Name *", key="ap_name", placeholder="e.g. Via Carota",
            )
            link = ""
        else:
            link = st.text_area(
                "Paste a link", key="ap_link",
                placeholder="https://www.instagram.com/…", height=80,
            )
            uploaded = None
            name = ""

        col1, col2 = st.columns(2)
        with col1:
            city = st.text_input(
                "City *", key="ap_city", placeholder="e.g. New York",
            )
        with col2:
            country = st.text_input(
                "Country", key="ap_country", placeholder="e.g. USA",
            )

        address = st.text_input(
            "Address", key="ap_address",
            placeholder="e.g. 51 Grove St, New York, NY 10014",
        )

        col3, col4 = st.columns(2)
        with col3:
            cat_idx = CATEGORIES.index(st.session_state["ap_category"]) \
                if st.session_state.get("ap_category") in CATEGORIES else 0
            category = st.selectbox(
                "Category", CATEGORIES, index=cat_idx, key="ap_category",
            )
        with col4:
            vibe_idx = VIBES.index(st.session_state["ap_vibe"]) \
                if st.session_state.get("ap_vibe") in VIBES else 0
            vibe = st.selectbox(
                "Vibe", VIBES, index=vibe_idx, key="ap_vibe",
            )

        rating = st.slider("Rating (optional)", 0.0, 5.0, 0.0, 0.5,
                           key="ap_rating")
        notes = st.text_area(
            "Your Note", key="ap_notes",
            placeholder="Why did you save this? What's the vibe?", height=110,
        )

        submitted = st.form_submit_button("Save Place", use_container_width=True)

    if submitted:
        if mode == "Manual" and not (name.strip() and city.strip()):
            st.error("Please add a place name and city.")
            return
        if mode == "Paste Link" and not link.strip():
            st.error("Please paste a link.")
            return
        if mode == "Paste Link" and not city.strip():
            st.error("Please enter a city for this link.")
            return

        final_name = _extract_name(link) if mode == "Paste Link" else name.strip()
        place = Place(
            name=final_name,
            city=city.strip(),
            country=country.strip(),
            address=address.strip(),
            category=category,
            vibe=vibe,
            source_url=link.strip() if mode == "Paste Link" else "",
            notes=notes.strip(),
            rating=rating if rating > 0 else None,
            user_id=user.id,
        )
        if uploaded is not None:
            place.image_path = storage.save_place_image(uploaded, user.id, place.id)

        # Try to geocode (silent fail: a place without coords still works fine)
        geo_query = (place.address or f"{place.name} {place.city} {place.country}").strip()
        if geo_query:
            with st.spinner("Locating on map…"):
                coords = geocode.geocode(geo_query)
                if coords:
                    place.latitude, place.longitude = coords

        db.add_place(place)
        state.refresh_places()
        st.success(f"Saved {final_name} ✓")
        # Reset form fields for next save
        for key in FORM_KEYS + ("ap_qa_name", "ap_qa_city", "ap_qa_link"):
            st.session_state.pop(key, None)
        st.session_state.show_add_place = False
        st.rerun()

    if st.button("Cancel", key="add_cancel", use_container_width=True):
        st.session_state.show_add_place = False
        st.rerun()
