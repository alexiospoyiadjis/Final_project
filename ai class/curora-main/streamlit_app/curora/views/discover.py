"""Discover — Claude reads your saves and proposes new places.

A new tab that turns the user's saved boards into a personalized "what
you should try next" list. Shown only when ANTHROPIC_API_KEY is set.
"""
import streamlit as st

from .. import ai, db, geocode, state
from ..models import Place
from ..theme import COLORS, colorways


def render() -> None:
    user = st.session_state.user
    places = st.session_state.places

    st.markdown(
        f"""
        <div class="curora-label" style="color:{COLORS['terracotta']};">DISCOVER</div>
        <h1 style="margin: 6px 0 4px;">What you'll love next</h1>
        <p style="color:{COLORS['muted']}; font-size:13px; line-height:1.6;">
          Claude reads your saved boards and suggests new places that match
          your taste. Pick a city to focus on, or leave it open.
        </p>
        """,
        unsafe_allow_html=True,
    )

    if not places:
        st.info("Save a few places first — Discover needs your taste to read.")
        return

    if ai.is_demo_only():
        st.markdown(
            f"<div style='font-size:11px; color:{COLORS['terracotta']}; "
            f"letter-spacing:1.2px; text-transform:uppercase; margin: 4px 0 14px;'>"
            f"✨ Demo data — add an Anthropic API key for live Claude responses"
            f"</div>",
            unsafe_allow_html=True,
        )

    cities = ["Anywhere — surprise me"] + state.cities()
    target = st.selectbox("Target city", cities, key="discover_city")

    if st.button("✨ Discover places", use_container_width=True,
                 key="discover_run"):
        target_arg = "" if target.startswith("Anywhere") else target
        with st.spinner("Reading your saves and dreaming up new spots…"):
            result = ai.discover_places(places, target_city=target_arg)
        st.session_state.discover_result = result

    result = st.session_state.get("discover_result")
    if not result:
        return

    # Vibe summary card
    st.markdown(
        f"""
        <div class="curora-card" style="
             background: linear-gradient(135deg, {COLORS['blush']}40, {COLORS['cream']});
             border-color: {COLORS['terracotta']}33; margin-top: 18px;">
          <div class="curora-label" style="color:{COLORS['terracotta']};">YOUR VIBE</div>
          <div style="font-family: Cormorant Garamond, serif; font-size: 18px;
                      color: {COLORS['deep']}; line-height: 1.5; margin-top: 4px;">
            {result['vibe_summary']}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Suggestions
    st.markdown("<h2 style='margin-top: 24px;'>Suggested for you</h2>",
                unsafe_allow_html=True)

    saved_keys = {(p.name.lower(), p.city.lower()) for p in places}

    for idx, s in enumerate(result["suggestions"]):
        already_saved = (s["name"].lower(), s["city"].lower()) in saved_keys
        accent = colorways(s["category"])
        emoji = _category_emoji(s["category"])
        addr_line = (
            f"<div style='font-size:11px; color:{COLORS['muted']}; margin-top:4px;'>"
            f"📍 {s['address']}</div>" if s["address"] else ""
        )

        st.markdown(
            f"""
            <div class="curora-card" style="border-left: 3px solid {accent};">
              <div style="display: flex; gap: 14px; align-items: flex-start;">
                <div style="font-size: 28px; line-height: 1;">{emoji}</div>
                <div style="flex: 1;">
                  <div style="font-weight: 500; font-size: 16px;">
                    {s['name']}
                    <span style="font-size: 12px; color: {COLORS['muted']};
                                 font-weight: 400;"> · {s['city']}</span>
                  </div>
                  <div style="font-size: 11px; color: {COLORS['muted']};
                              margin-top: 2px;">
                    {s['category']} · {s['vibe']}
                  </div>
                  {addr_line}
                  <div style="font-size: 13px; color: {COLORS['deep']};
                              line-height: 1.5; margin-top: 10px;
                              padding-left: 12px;
                              border-left: 2px solid {COLORS['stone']};
                              font-style: italic;">
                    {s['reason']}
                  </div>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if already_saved:
            st.caption("✓ Already on your boards")
        else:
            if st.button(f"Save to my boards", key=f"discover_save_{idx}",
                         use_container_width=True):
                _save_suggestion(user.id, s)
                st.success(f"Saved {s['name']} ✓")
                st.rerun()


def _save_suggestion(user_id: str, s: dict) -> None:
    place = Place(
        name=s["name"],
        city=s["city"],
        address=s["address"],
        category=s["category"] if s["category"] else "Other",
        vibe=s["vibe"] if s["vibe"] else "Casual",
        notes=s["reason"],
        user_id=user_id,
    )
    geo_query = (place.address or f"{place.name} {place.city}").strip()
    if geo_query:
        coords = geocode.geocode(geo_query)
        if coords:
            place.latitude, place.longitude = coords
    db.add_place(place)
    state.refresh_places()


def _category_emoji(category: str) -> str:
    return {
        "Restaurant": "🍽", "Café": "☕️", "Bar": "🍸", "Hotel": "🏨",
        "Activity": "🎭", "Shopping": "🛍", "Wellness": "🌿",
    }.get(category, "📍")
