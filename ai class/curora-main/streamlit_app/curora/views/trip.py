"""Trip planner — geographic itinerary builder.

Replaces the random-shuffle MVP. When places have coordinates we cluster
them so each day visits geographically close spots (greedy nearest-neighbor
seeded from a different starting place each day). Falls back to a shuffle
when no coordinates are available.
"""
from __future__ import annotations

import math
import random
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from .. import ai, state
from ..models import Place
from ..theme import COLORS


TIME_LABELS = ["9:00 AM", "12:30 PM", "3:00 PM", "7:30 PM"]
DAY_COLORS = ["terracotta", "gold", "sage", "rose"]


def render() -> None:
    st.markdown(
        f"""
        <div style="background:{COLORS['navy']}; border-radius:20px; padding:36px 28px;
                    color:{COLORS['warm_white']}; margin-bottom:20px;">
          <div class="curora-label" style="color:{COLORS['rose']};">TRIP PLANNER</div>
          <h1 style="color:{COLORS['warm_white']}; font-size:42px; line-height:1.05;
                     margin: 8px 0 12px;">Plan your<br/>next trip</h1>
          <p style="color: rgba(253, 250, 246, 0.4); font-size: 13px; line-height: 1.6;">
            Curora groups your saved spots into days that flow geographically —
            so morning coffee, lunch, and dinner stay close together.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cities = state.cities()
    if not cities:
        st.info(
            "Save some places first to plan a trip. "
            "Try the **Boards** tab — your demo data already has Miami, NYC, "
            "Paris, and LA."
        )
        return

    sel_city = st.selectbox("Destination", cities, key="trip_city")

    today = date.today()
    c1, c2 = st.columns(2)
    with c1:
        start = st.date_input("From", value=today, key="trip_start")
    with c2:
        end = st.date_input("To", value=today + timedelta(days=3),
                            min_value=start, key="trip_end")

    ai_on = ai.is_available()
    button_label = "✨ Build with AI" if ai_on else "✨ Build Itinerary"
    if st.button(button_label, use_container_width=True, key="trip_build"):
        days_count = max(1, (end - start).days + 1)
        city_places = [p for p in st.session_state.places if p.city == sel_city]
        result = None
        if ai_on:
            with st.spinner("Asking Claude to plan your trip…"):
                result = ai.build_itinerary(sel_city, city_places, days_count)
        if result:
            st.session_state.trip_itinerary = _hydrate_ai_days(result, city_places)
            st.session_state.trip_ai_used = True
        else:
            st.session_state.trip_itinerary = _build(sel_city, start, end)
            st.session_state.trip_ai_used = False

    itinerary = st.session_state.get("trip_itinerary")
    ai_used = st.session_state.get("trip_ai_used", False)
    if not itinerary:
        return

    if ai_used:
        badge = "✨ Demo data (no API key)" if ai.is_demo_only() else "✨ Curated by Claude"
        st.markdown(
            f"<div style='font-size:11px; color:{COLORS['terracotta']}; "
            f"letter-spacing:1.2px; text-transform:uppercase; "
            f"margin-top: 14px;'>{badge}</div>",
            unsafe_allow_html=True,
        )

    # Map of every pin in the itinerary, day-coloured
    pins = []
    for day_idx, day in enumerate(itinerary):
        for stop in day.get("stops", []):
            p = stop["place"]
            if p.latitude is None or p.longitude is None:
                continue
            pins.append({
                "lat": p.latitude, "lon": p.longitude,
                "name": p.name, "day": day_idx + 1,
            })
    if pins:
        df = pd.DataFrame(pins)
        st.markdown("<h2 style='margin-top: 24px;'>Trip Map</h2>", unsafe_allow_html=True)
        st.map(df, latitude="lat", longitude="lon", size=100,
               color=f"#{COLORS['terracotta'].lstrip('#')}")

    st.markdown("<h2 style='margin-top: 24px;'>Your Itinerary</h2>",
                unsafe_allow_html=True)

    for day_idx, day in enumerate(itinerary):
        the_date = start + timedelta(days=day_idx)
        # Both AI and fallback shapes are normalized to {theme, stops}
        theme = day.get("theme", "")
        stops = day.get("stops", [])

        theme_html = (
            f"<div style='font-family: Cormorant Garamond, serif; font-size: 18px; "
            f"font-weight: 500; color: {COLORS['deep']}; margin-top: 4px;'>"
            f"{theme}</div>"
        ) if theme else ""

        st.markdown(
            f"""<div class="curora-card">
                  <div class="curora-label" style="color:{COLORS['terracotta']};">
                    DAY {day_idx + 1} · {the_date.strftime('%b %d')}
                  </div>
                  {theme_html}""",
            unsafe_allow_html=True,
        )
        for i, stop in enumerate(stops):
            place: Place = stop["place"]
            time_label = stop.get("time_label") or (
                TIME_LABELS[i] if i < len(TIME_LABELS) else "Evening"
            )
            reason = stop.get("reason", "")
            dot_color = COLORS[DAY_COLORS[i % len(DAY_COLORS)]]
            address_line = (
                f"<div style='font-size:11px; color:{COLORS['muted']}; margin-top:2px;'>"
                f"📍 {place.address}</div>" if place.address else ""
            )
            reason_line = (
                f"<div style='font-size:11px; color:{COLORS['muted']}; "
                f"font-style: italic; margin-top:6px; line-height:1.5;'>"
                f"{reason}</div>"
            ) if reason else ""
            st.markdown(
                f"""<div style="display:flex; gap:14px; padding: 12px 0;">
                      <div style="background:{dot_color}; width:8px; height:8px;
                                  border-radius:50%; margin-top: 8px;
                                  flex-shrink:0;"></div>
                      <div>
                        <div style="font-size: 9px; letter-spacing: 0.5px;
                                    color: {COLORS['muted']};">{time_label}</div>
                        <div style="font-weight: 500; font-size: 14px;">{place.name}</div>
                        <div style="font-size: 11px; color: {COLORS['muted']};">
                          {place.category_emoji} {place.category} · {place.vibe}
                        </div>
                        {address_line}
                        {reason_line}
                      </div>
                    </div>""",
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)


# ────────────────────── Itinerary construction ─────────────────────
def _hydrate_ai_days(ai_days: list, city_places: list[Place]) -> list[dict]:
    """Convert AI's place-name strings into actual Place objects.

    Returns the unified itinerary shape used by both AI and fallback paths:
    ``[{"theme": str, "stops": [{"place": Place, "time_label": str, "reason": str}, ...]}, ...]``
    """
    by_name = {p.name.lower(): p for p in city_places}
    out: list[dict] = []
    for day in ai_days:
        stops = []
        for stop in day.get("stops", []):
            name = (stop.get("place_name") or "").lower()
            place = by_name.get(name)
            if place is None:
                continue
            stops.append({
                "place": place,
                "time_label": stop.get("time_label", ""),
                "reason": stop.get("reason", ""),
            })
        if stops:
            out.append({"theme": day.get("theme", ""), "stops": stops})
    return out


def _haversine(a: Place, b: Place) -> float:
    """Distance in km between two coordinate-bearing places."""
    if None in (a.latitude, a.longitude, b.latitude, b.longitude):
        return float("inf")
    lat1, lon1 = math.radians(a.latitude), math.radians(a.longitude)
    lat2, lon2 = math.radians(b.latitude), math.radians(b.longitude)
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def _build(city: str, start: date, end: date) -> list[dict]:
    """Geographic-clustering fallback. Returns the same shape as the AI path."""
    days = max(1, (end - start).days + 1)
    pool = [p for p in st.session_state.places if p.city == city]
    if not pool:
        return []

    geo = [p for p in pool if p.latitude is not None and p.longitude is not None]
    no_geo = [p for p in pool if p not in geo]

    per_day = max(2, min(4, math.ceil(len(pool) / days)))
    raw_days: list[list[Place]] = []

    if geo:
        anchors: list[Place] = [random.choice(geo)]
        candidates = [p for p in geo if p not in anchors]
        while len(anchors) < min(days, len(geo)) and candidates:
            nxt = max(candidates,
                      key=lambda c: min(_haversine(c, a) for a in anchors))
            anchors.append(nxt)
            candidates.remove(nxt)

        remaining = [p for p in geo if p not in anchors]
        for anchor in anchors:
            day = [anchor]
            remaining.sort(key=lambda p: _haversine(p, anchor))
            day.extend(remaining[:per_day - 1])
            for p in day[1:]:
                remaining.remove(p)
            raw_days.append(day)

    leftover = no_geo + [p for p in geo if all(p not in d for d in raw_days)]
    random.shuffle(leftover)
    while len(raw_days) < days:
        chunk = leftover[:per_day] or pool[:per_day]
        leftover = leftover[per_day:]
        raw_days.append(chunk)

    raw_days = raw_days[:days]
    return [
        {
            "theme": "",
            "stops": [
                {"place": p, "time_label": "", "reason": ""}
                for p in day
            ],
        }
        for day in raw_days
    ]
