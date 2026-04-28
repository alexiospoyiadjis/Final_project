"""Claude-powered helpers — auto-fill, trip planner, discover.

Three features here, all sharing the same client + secrets handling:

- ``autofill`` — suggests fields for the Add Place form.
- ``build_itinerary`` — turns a list of saved places + dates into a
  day-by-day trip itinerary with reasoning per stop.
- ``discover_places`` — reads the user's saves and proposes 5 new spots
  the user is likely to love.

All three return ``None`` gracefully when the API key isn't set or the
request fails, so the rest of the app keeps working without AI.
"""
from __future__ import annotations

from typing import Optional, TypedDict

import streamlit as st

from .models import CATEGORIES, VIBES, Place


# Haiku 4.5 — fast and cheap, ideal for click-to-autofill UI.
MODEL = "claude-haiku-4-5"


class AutoFillResult(TypedDict):
    category: str
    vibe: str
    address: str
    notes: str


_SYSTEM_PROMPT = """You help travelers describe places they've saved to a \
personal travel app called Curora. Each save is a place the user wants to \
remember and revisit — restaurants, cafés, hotels, neighborhoods, hidden \
gems they spotted on Instagram or TikTok.

Given a place's name + city (and sometimes a source link), suggest:
- category: the kind of place it is
- vibe: the occasion or feel it best matches
- address: the full street address ONLY if you actually know it. \
If you're not sure of the exact address, return an empty string. \
Never invent or approximate addresses.
- notes: a 1-2 sentence personal-feeling description of what makes the \
place worth saving — flavorful, specific, never generic.

Tone for notes: warm, observational, like a friend's text recommendation. \
Examples of the right voice:
- "Best espresso in Wynwood. Great wifi for working."
- "THE pasta in NYC. Book weeks ahead."
- "Pool is unreal. Worth every penny."

Allowed vibes (pick exactly one): {vibes}."""


_AUTOFILL_TOOL = {
    "name": "autofill_place",
    "description": "Return structured fields for a saved place.",
    "input_schema": {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "enum": CATEGORIES,
                "description": "The kind of place it is.",
            },
            "vibe": {
                "type": "string",
                "enum": VIBES,
                "description": "The vibe or occasion that best matches this place.",
            },
            "address": {
                "type": "string",
                "description": (
                    "Full street address if you genuinely know it. "
                    "Empty string if you don't — never approximate."
                ),
            },
            "notes": {
                "type": "string",
                "description": "1-2 sentence personal-feeling description.",
            },
        },
        "required": ["category", "vibe", "address", "notes"],
    },
}


def _get_api_key() -> Optional[str]:
    """Pull the API key from Streamlit secrets. Returns None if unset/unreadable."""
    try:
        key = st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:
        # No .streamlit/secrets.toml at all — that's a normal "AI off" state.
        return None
    return key.strip() if isinstance(key, str) and key.strip() else None


@st.cache_resource(show_spinner=False)
def _get_client():
    """Lazy-construct the Anthropic client. Cached across reruns."""
    api_key = _get_api_key()
    if not api_key:
        return None
    try:
        import anthropic
    except ImportError:
        return None
    return anthropic.Anthropic(api_key=api_key)


def is_available() -> bool:
    """Always True — falls back to demo data when no real client is configured."""
    return True


def is_demo_only() -> bool:
    """True when there's no real Claude client and we're using canned demo responses."""
    return _get_client() is None


def autofill(
    name: str,
    city: str = "",
    source_url: str = "",
) -> Optional[AutoFillResult]:
    """Suggest fields for a place. Falls back to demo data when no API key is set."""
    if not (name or "").strip() and not (source_url or "").strip():
        return None
    client = _get_client()
    if client is None:
        return _demo_autofill(name, city, source_url)

    user_lines = [f"Place name: {name.strip() or '(unknown — infer from link)'}"]
    if city.strip():
        user_lines.append(f"City: {city.strip()}")
    if source_url.strip():
        user_lines.append(f"Source link: {source_url.strip()}")

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=512,
            system=[
                {
                    "type": "text",
                    "text": _SYSTEM_PROMPT.format(vibes=", ".join(VIBES)),
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            tools=[_AUTOFILL_TOOL],
            tool_choice={"type": "tool", "name": "autofill_place"},
            messages=[{"role": "user", "content": "\n".join(user_lines)}],
        )
    except Exception:
        return None

    for block in response.content:
        if block.type == "tool_use" and block.name == "autofill_place":
            data = block.input or {}
            return AutoFillResult(
                category=str(data.get("category", "")),
                vibe=str(data.get("vibe", "")),
                address=str(data.get("address", "")),
                notes=str(data.get("notes", "")),
            )
    return None


# ════════════════════════════════════════════════════════════════════
#  Trip Planner — given saved places + dates, generate day-by-day plan
# ════════════════════════════════════════════════════════════════════

class ItineraryStop(TypedDict):
    place_name: str
    time_label: str
    reason: str


class ItineraryDay(TypedDict):
    theme: str
    stops: list[ItineraryStop]


_TRIP_SYSTEM = """You're a thoughtful trip planner for Curora, a personal \
travel app. The user gives you a list of places they've already saved in \
one city, plus a number of days. Build them a day-by-day itinerary that:

- Uses only places from the provided list (don't invent new ones)
- Groups places by area when possible so each day flows geographically
- Picks a sensible time of day for each stop based on its category \
(restaurants for lunch/dinner, cafés in the morning, bars at night, etc.)
- Gives each day a short theme phrase (e.g. "Eixample wandering" or "Slow morning, late dinner")
- Adds a one-sentence reason per stop that connects to the place's vibe \
or why it makes sense at that moment

Aim for 3-4 stops per day. It's better to leave a great place for another \
day than to overload one day."""


def _trip_tool(allowed_names: list[str]) -> dict:
    return {
        "name": "build_itinerary",
        "description": "Return a day-by-day itinerary using only the provided places.",
        "input_schema": {
            "type": "object",
            "properties": {
                "days": {
                    "type": "array",
                    "description": "One entry per day, in order from start date.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "theme": {
                                "type": "string",
                                "description": "Short phrase capturing the day's vibe.",
                            },
                            "stops": {
                                "type": "array",
                                "description": "Stops in chronological order.",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "place_name": {
                                            "type": "string",
                                            "enum": allowed_names,
                                            "description": "Must match one of the saved places exactly.",
                                        },
                                        "time_label": {
                                            "type": "string",
                                            "description": "e.g. '9:00 AM', '12:30 PM', 'Late evening'.",
                                        },
                                        "reason": {
                                            "type": "string",
                                            "description": "One sentence on why this stop fits here.",
                                        },
                                    },
                                    "required": ["place_name", "time_label", "reason"],
                                },
                            },
                        },
                        "required": ["theme", "stops"],
                    },
                }
            },
            "required": ["days"],
        },
    }


def build_itinerary(
    city: str,
    places: list[Place],
    days_count: int,
) -> Optional[list[ItineraryDay]]:
    """AI itinerary from saved places. Falls back to demo data when no API key."""
    if not places or days_count < 1:
        return None
    client = _get_client()
    if client is None:
        return _demo_build_itinerary(city, places, days_count)

    place_lines = []
    for p in places:
        bits = [f'"{p.name}"', p.category, p.vibe]
        if p.rating:
            bits.append(f"★{p.rating:.1f}")
        if p.address:
            bits.append(p.address)
        if p.notes:
            bits.append(f'note: "{p.notes}"')
        place_lines.append(" — ".join(bits))

    user_msg = (
        f"City: {city}\nDays: {days_count}\n\nSaved places:\n"
        + "\n".join(f"- {line}" for line in place_lines)
    )

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=2000,
            system=[
                {
                    "type": "text",
                    "text": _TRIP_SYSTEM,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            tools=[_trip_tool([p.name for p in places])],
            tool_choice={"type": "tool", "name": "build_itinerary"},
            messages=[{"role": "user", "content": user_msg}],
        )
    except Exception:
        return None

    for block in response.content:
        if block.type == "tool_use" and block.name == "build_itinerary":
            return list((block.input or {}).get("days", []))
    return None


# ════════════════════════════════════════════════════════════════════
#  Discover — read the user's saves, propose new places
# ════════════════════════════════════════════════════════════════════

class DiscoverSuggestion(TypedDict):
    name: str
    city: str
    category: str
    vibe: str
    address: str
    reason: str


class DiscoverResult(TypedDict):
    vibe_summary: str
    suggestions: list[DiscoverSuggestion]


_DISCOVER_SYSTEM = """You're a taste-aware travel curator for Curora. \
You read what someone has saved on their personal travel boards and \
propose new places that match their sensibility.

Your output has two parts:
1. ``vibe_summary``: a short, warm 1-2 sentence read of who they are as \
a traveler — what kinds of places they save, what moods they go for. \
Sound like a perceptive friend, not a marketing tagline.
2. ``suggestions``: 5 specific real places (only places you have actual \
knowledge of — never invent). For each, write a one-sentence reason \
that explicitly connects to something in their saves.

Don't suggest places they've already saved. If a target city is given, \
prefer that city; otherwise diversify. Always include a real address."""


_DISCOVER_TOOL = {
    "name": "discover_places",
    "description": "Return a vibe summary + 5 personalized place suggestions.",
    "input_schema": {
        "type": "object",
        "properties": {
            "vibe_summary": {
                "type": "string",
                "description": "1-2 sentence read of the user's travel personality.",
            },
            "suggestions": {
                "type": "array",
                "minItems": 3,
                "maxItems": 5,
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "city": {"type": "string"},
                        "category": {"type": "string", "enum": CATEGORIES},
                        "vibe": {"type": "string", "enum": VIBES},
                        "address": {"type": "string"},
                        "reason": {
                            "type": "string",
                            "description": "Why this fits their taste — connect to their saves.",
                        },
                    },
                    "required": ["name", "city", "category", "vibe", "address", "reason"],
                },
            },
        },
        "required": ["vibe_summary", "suggestions"],
    },
}


def discover_places(
    user_places: list[Place],
    target_city: str = "",
) -> Optional[DiscoverResult]:
    """Personalized place suggestions. Falls back to demo data when no API key."""
    if not user_places:
        return None
    client = _get_client()
    if client is None:
        return _demo_discover_places(user_places, target_city)

    saved_lines = []
    for p in user_places[:40]:  # cap to keep prompt focused
        bits = [f'"{p.name}" ({p.city})', p.category, p.vibe]
        if p.rating:
            bits.append(f"★{p.rating:.1f}")
        if p.notes:
            bits.append(f'"{p.notes}"')
        saved_lines.append(" — ".join(bits))

    target_line = f"\nTarget city for suggestions: {target_city}" if target_city else \
        "\nTarget city: anywhere (mix it up)"
    user_msg = (
        f"Their saved places:\n" + "\n".join(f"- {line}" for line in saved_lines)
        + target_line
    )

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1500,
            system=[
                {
                    "type": "text",
                    "text": _DISCOVER_SYSTEM,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            tools=[_DISCOVER_TOOL],
            tool_choice={"type": "tool", "name": "discover_places"},
            messages=[{"role": "user", "content": user_msg}],
        )
    except Exception:
        return None

    for block in response.content:
        if block.type == "tool_use" and block.name == "discover_places":
            data = block.input or {}
            suggestions = []
            for s in data.get("suggestions", []):
                suggestions.append(DiscoverSuggestion(
                    name=str(s.get("name", "")),
                    city=str(s.get("city", "")),
                    category=str(s.get("category", "")),
                    vibe=str(s.get("vibe", "")),
                    address=str(s.get("address", "")),
                    reason=str(s.get("reason", "")),
                ))
            return DiscoverResult(
                vibe_summary=str(data.get("vibe_summary", "")),
                suggestions=suggestions,
            )
    return None


# ════════════════════════════════════════════════════════════════════
#  Demo-mode fallbacks — no API key required.
#
#  Used so the UI is fully demo-able without an Anthropic key. Responses
#  are deterministic but personalised to the user's actual saved places
#  so the demo feels real.
# ════════════════════════════════════════════════════════════════════

from collections import Counter


def _demo_autofill(name: str, city: str, source_url: str) -> AutoFillResult:
    blob = f"{name} {source_url}".lower()
    if any(k in blob for k in ("cafe", "café", "coffee", "espresso", "roastery", "bakery")):
        category, vibe = "Café", "Work From"
        notes = "Bright space, great pastries, and the wifi actually holds — a reliable spot."
    elif any(k in blob for k in ("bar", "pub", "lounge", "cocktail", "wine", "speakeasy")):
        category, vibe = "Bar", "Late Night"
        notes = "Cozy, dim, and the cocktails are seriously dialled in."
    elif any(k in blob for k in ("hotel", "inn", "lodge", "resort", "suites")):
        category, vibe = "Hotel", "Luxury"
        notes = "Stylish rooms and a bar worth lingering in even if you're not staying."
    elif any(k in blob for k in ("museum", "park", "gallery", "theatre", "theater", "tour")):
        category, vibe = "Activity", "Tourist Must"
        notes = "Worth a slow afternoon — go early to skip the crowds."
    elif any(k in blob for k in ("spa", "yoga", "studio", "wellness", "sauna")):
        category, vibe = "Wellness", "Casual"
        notes = "Soft lighting, perfect playlist, leave glowing."
    elif any(k in blob for k in ("shop", "store", "market", "boutique")):
        category, vibe = "Shopping", "Casual"
        notes = "Curated and a little pricey, but the kind of place you'll come home with one perfect thing."
    else:
        category, vibe = "Restaurant", "Date Night"
        notes = "Book a couple of weeks ahead — it's the kind of meal you'll talk about for a while."

    return AutoFillResult(
        category=category,
        vibe=vibe,
        address="",
        notes=notes,
    )


def _demo_build_itinerary(
    city: str,
    places: list[Place],
    days_count: int,
) -> list[ItineraryDay]:
    """Distribute places across days, themed roughly by their category mix."""
    pool = list(places)
    days_count = min(days_count, max(1, len(pool)))
    per_day = max(1, (len(pool) + days_count - 1) // days_count)

    time_for = {
        "Café": "9:00 AM",
        "Activity": "11:00 AM",
        "Shopping": "2:00 PM",
        "Wellness": "3:30 PM",
        "Restaurant": "7:30 PM",
        "Bar": "10:00 PM",
        "Hotel": "Check-in",
    }

    def reason_for(p: Place, slot: str) -> str:
        if p.notes:
            return p.notes
        cat = p.category
        if cat == "Café":
            return f"Slow morning, perfect espresso to start the day in {city}."
        if cat == "Restaurant" and slot == "lunch":
            return "Long lunch — the kind that bleeds into the afternoon."
        if cat == "Restaurant":
            return "The dinner reservation that anchors the day."
        if cat == "Bar":
            return "Where the night actually begins. Stay one drink longer."
        if cat == "Hotel":
            return "Drop bags, regroup, and let the city sit for a moment."
        if cat == "Activity":
            return "A real moment in the city — go in without a plan."
        return "A small ritual that makes the trip feel like yours."

    def theme_for(day_places: list[Place]) -> str:
        cats = Counter(p.category for p in day_places)
        top = cats.most_common(1)[0][0]
        if top == "Restaurant":
            return f"Eating your way through {city}"
        if top == "Café":
            return "Slow morning, easy afternoon"
        if top == "Activity":
            return f"{city} on foot"
        if top == "Bar":
            return "Night moves"
        if top == "Hotel":
            return "Arrival day"
        return f"{city} essentials"

    out: list[ItineraryDay] = []
    cursor = 0
    for day_idx in range(days_count):
        chunk = pool[cursor:cursor + per_day]
        cursor += per_day
        if not chunk:
            break
        # Order so cafés/activities come early, bars late
        order = {"Café": 0, "Activity": 1, "Shopping": 2, "Wellness": 3,
                 "Hotel": 4, "Restaurant": 5, "Bar": 6}
        chunk.sort(key=lambda p: order.get(p.category, 5))
        stops = []
        for i, p in enumerate(chunk):
            slot = "lunch" if i == 1 and p.category == "Restaurant" else "any"
            stops.append(ItineraryStop(
                place_name=p.name,
                time_label=time_for.get(p.category, "Afternoon"),
                reason=reason_for(p, slot),
            ))
        out.append(ItineraryDay(theme=theme_for(chunk), stops=stops))
    return out


# Discover library — well-known places not in the seed set, organized by city.
# Used only by demo mode; real Claude generates these from its training.
_DISCOVER_LIBRARY: dict[str, list[DiscoverSuggestion]] = {
    "New York": [
        {"name": "Carbone", "city": "New York", "category": "Restaurant",
         "vibe": "Special Occasion",
         "address": "181 Thompson St, New York, NY 10012",
         "reason": "Italian-American theatre — the spicy rigatoni alone is worth the booking sprint."},
        {"name": "Estela", "city": "New York", "category": "Restaurant",
         "vibe": "Date Night",
         "address": "47 E Houston St, New York, NY 10012",
         "reason": "Tiny dining room above the bar, big wine list, the burrata-anchovy toast is a permanent menu fixture for a reason."},
        {"name": "Buvette", "city": "New York", "category": "Café",
         "vibe": "Brunch",
         "address": "42 Grove St, New York, NY 10014",
         "reason": "All-day Parisian café with the coziest counter in the West Village."},
        {"name": "Death & Co", "city": "New York", "category": "Bar",
         "vibe": "Late Night",
         "address": "433 E 6th St, New York, NY 10009",
         "reason": "The cocktail bar that taught a whole city how cocktails could be."},
    ],
    "Paris": [
        {"name": "Frenchie", "city": "Paris", "category": "Restaurant",
         "vibe": "Date Night",
         "address": "5-6 Rue du Nil, 75002 Paris",
         "reason": "Small, modern, a little wild — Greg Marchand's neo-bistro put rue du Nil on the map."},
        {"name": "Holybelly", "city": "Paris", "category": "Café",
         "vibe": "Brunch",
         "address": "5 Rue Lucien Sampaix, 75010 Paris",
         "reason": "Australians did pancakes, the 10th arrondissement queued. Worth the wait."},
        {"name": "Le Mary Celeste", "city": "Paris", "category": "Bar",
         "vibe": "Late Night",
         "address": "1 Rue Commines, 75003 Paris",
         "reason": "Oysters, natural wine, no reservations — exactly the right kind of buzzy."},
        {"name": "Clamato", "city": "Paris", "category": "Restaurant",
         "vibe": "Casual",
         "address": "80 Rue de Charonne, 75011 Paris",
         "reason": "Septime's casual sister next door — same kitchen energy, no booking."},
    ],
    "Tokyo": [
        {"name": "Den", "city": "Tokyo", "category": "Restaurant",
         "vibe": "Special Occasion",
         "address": "2-3-18 Jingumae, Shibuya City, Tokyo",
         "reason": "Playful, deeply seasonal kaiseki — Zaiyu Hasegawa's the kind of chef who'll meet you at the door."},
        {"name": "Trunk Hotel", "city": "Tokyo", "category": "Hotel",
         "vibe": "Hidden Gem",
         "address": "5-31 Jingumae, Shibuya City, Tokyo",
         "reason": "Boutique, design-forward, around the corner from Cat Street and the best of Shibuya."},
        {"name": "Bar High Five", "city": "Tokyo", "category": "Bar",
         "vibe": "Late Night",
         "address": "Efflore Ginza 5 Bldg B1F, 5-4-15 Ginza, Chuo City",
         "reason": "Hidetsugu Ueno's basement Ginza bar — the most precise Manhattan you'll ever drink."},
    ],
    "Los Angeles": [
        {"name": "Felix Trattoria", "city": "Los Angeles", "category": "Restaurant",
         "vibe": "Date Night",
         "address": "1023 Abbot Kinney Blvd, Venice, CA 90291",
         "reason": "Evan Funke's hand-rolled pastas in a restaurant that takes pasta as seriously as you do."},
        {"name": "Tartine Bianco", "city": "Los Angeles", "category": "Café",
         "vibe": "Brunch",
         "address": "757 N Alameda St, Los Angeles, CA 90012",
         "reason": "The Tartine bread legend, expanded — same starter, more space."},
        {"name": "Apollonia's Pizzeria", "city": "Los Angeles", "category": "Restaurant",
         "vibe": "Casual",
         "address": "5176 Wilshire Blvd, Los Angeles, CA 90036",
         "reason": "New York-style by way of LA. The old-school slice you didn't know LA had."},
    ],
    "Miami": [
        {"name": "Boia De", "city": "Miami", "category": "Restaurant",
         "vibe": "Date Night",
         "address": "5205 NE 2nd Ave, Miami, FL 33137",
         "reason": "Tiny Italian-leaning kitchen tucked into a Buena Vista strip mall — quietly one of the best meals in Miami."},
        {"name": "Sunny's Steakhouse", "city": "Miami", "category": "Restaurant",
         "vibe": "Special Occasion",
         "address": "2740 SW 28th Ln, Miami, FL 33133",
         "reason": "Backyard steakhouse vibes with a wine list that quietly shows off."},
        {"name": "Strawberry Moon", "city": "Miami", "category": "Bar",
         "vibe": "Luxury",
         "address": "2901 Collins Ave, Miami Beach, FL 33140",
         "reason": "Goodtime Hotel rooftop — exactly the kind of poolside cocktail Miami delivers best."},
    ],
    "London": [
        {"name": "St. JOHN", "city": "London", "category": "Restaurant",
         "vibe": "Special Occasion",
         "address": "26 St John St, London EC1M 4AY",
         "reason": "Fergus Henderson's nose-to-tail temple. Bone marrow, parsley salad — the dish, the mood, the place."},
        {"name": "Lyle's", "city": "London", "category": "Restaurant",
         "vibe": "Date Night",
         "address": "Tea Building, 56 Shoreditch High St, London E1 6JJ",
         "reason": "Modern British that's restrained in the best way. The set menu is the move."},
        {"name": "Smoking Goat", "city": "London", "category": "Restaurant",
         "vibe": "Casual",
         "address": "64 Shoreditch High St, London E1 6JJ",
         "reason": "Thai drinking food in a very loud, very fun room. Get the chicken wings."},
    ],
    "Barcelona": [
        {"name": "Bar Cañete", "city": "Barcelona", "category": "Restaurant",
         "vibe": "Date Night",
         "address": "Carrer de la Unió, 17, 08001 Barcelona",
         "reason": "Sit at the long counter, watch them work, order whatever they're plating."},
        {"name": "Disfrutar", "city": "Barcelona", "category": "Restaurant",
         "vibe": "Special Occasion",
         "address": "Carrer de Villarroel, 163, 08036 Barcelona",
         "reason": "Three of elBulli's old guard cooking the most playful tasting menu in Europe."},
    ],
    "Mexico City": [
        {"name": "Máximo Bistrot", "city": "Mexico City", "category": "Restaurant",
         "vibe": "Date Night",
         "address": "Av. Tonalá 133, Roma Nte., 06700 Mexico City",
         "reason": "Eduardo García's second-generation bistrot — local ingredients, French technique, perfect."},
        {"name": "Quintonil", "city": "Mexico City", "category": "Restaurant",
         "vibe": "Special Occasion",
         "address": "Av. Isaac Newton 55, Polanco, 11560 Mexico City",
         "reason": "Jorge Vallejo's tasting menu — Pujol's quieter, equally great rival."},
    ],
    "Lisbon": [
        {"name": "Cervejaria Ramiro", "city": "Lisbon", "category": "Restaurant",
         "vibe": "Casual",
         "address": "Av. Almirante Reis 1H, 1150-007 Lisboa",
         "reason": "Lisbon's most beloved seafood institution. Order shellfish by weight, end with a steak sandwich."},
        {"name": "A Brasileira", "city": "Lisbon", "category": "Café",
         "vibe": "Tourist Must",
         "address": "R. Garrett 122, 1200-205 Lisboa",
         "reason": "The 1905 café where Pessoa wrote. Order a bica, sit by the window, pretend."},
    ],
}


def _demo_discover_places(
    user_places: list[Place],
    target_city: str = "",
) -> DiscoverResult:
    # Vibe summary based on actual user data
    vibe_counts = Counter(p.vibe for p in user_places)
    cat_counts = Counter(p.category for p in user_places)
    cities = Counter(p.city for p in user_places)
    top_vibe = vibe_counts.most_common(1)[0][0] if vibe_counts else "Casual"
    top_cat = cat_counts.most_common(1)[0][0] if cat_counts else "Restaurant"
    avg_rating = (
        sum(p.rating for p in user_places if p.rating) /
        max(1, sum(1 for p in user_places if p.rating))
    ) if any(p.rating for p in user_places) else 0

    summary_bits = [
        f"You lean {top_vibe.lower()} and {top_cat.lower()}-first"
    ]
    if len(cities) >= 3:
        summary_bits.append(f"with a portable taste that travels well across {len(cities)} cities")
    if avg_rating >= 4.5:
        summary_bits.append("you only save the highest-bar spots")
    elif avg_rating >= 4.0:
        summary_bits.append("with a high bar but room for a casual classic")
    vibe_summary = " — ".join(summary_bits) + "."

    # Pick suggestions
    saved_keys = {(p.name.lower(), p.city.lower()) for p in user_places}
    suggestions: list[DiscoverSuggestion] = []
    if target_city and target_city in _DISCOVER_LIBRARY:
        # All from target city
        for s in _DISCOVER_LIBRARY[target_city]:
            if (s["name"].lower(), s["city"].lower()) not in saved_keys:
                suggestions.append(s)
            if len(suggestions) >= 5:
                break
    else:
        # Spread across the user's cities
        user_city_list = [c for c, _ in cities.most_common()]
        for c in user_city_list + list(_DISCOVER_LIBRARY.keys()):
            if c in _DISCOVER_LIBRARY and len(suggestions) < 5:
                for s in _DISCOVER_LIBRARY[c]:
                    if (s["name"].lower(), s["city"].lower()) not in saved_keys:
                        suggestions.append(s)
                        break

    # Pad up to 3 if short
    if len(suggestions) < 3:
        for c in _DISCOVER_LIBRARY:
            for s in _DISCOVER_LIBRARY[c]:
                if (s["name"].lower(), s["city"].lower()) not in saved_keys:
                    if all(x["name"] != s["name"] for x in suggestions):
                        suggestions.append(s)
                if len(suggestions) >= 5:
                    break
            if len(suggestions) >= 5:
                break

    return DiscoverResult(
        vibe_summary=vibe_summary,
        suggestions=suggestions[:5],
    )
