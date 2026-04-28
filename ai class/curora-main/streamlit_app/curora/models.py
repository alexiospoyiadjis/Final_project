from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional
import uuid


CATEGORIES = ["Restaurant", "Café", "Bar", "Hotel", "Activity", "Shopping", "Wellness", "Other"]
VIBES = [
    "Date Night", "Girls Night", "Brunch", "Work From", "Late Night",
    "Tourist Must", "Hidden Gem", "Special Occasion", "Casual", "Luxury", "Explore",
]


@dataclass
class AppUser:
    id: str
    email: str
    display_name: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Place:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    city: str = ""
    country: str = ""
    address: str = ""
    category: str = "Restaurant"
    vibe: str = "Casual"
    source_url: str = ""
    image_path: str = ""
    notes: str = ""
    visited: bool = False
    rating: Optional[float] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    saved_at: datetime = field(default_factory=datetime.utcnow)
    user_id: str = ""

    @property
    def category_emoji(self) -> str:
        return {
            "Restaurant": "🍽",
            "Café": "☕️",
            "Bar": "🍸",
            "Hotel": "🏨",
            "Activity": "🎭",
            "Shopping": "🛍",
            "Wellness": "🌿",
        }.get(self.category, "📍")

    @property
    def source_display(self) -> str:
        u = self.source_url.lower()
        if "instagram" in u: return "Instagram"
        if "tiktok" in u: return "TikTok"
        if "google" in u or "maps" in u: return "Google Maps"
        if not self.source_url: return "Manual Entry"
        return "Link"

    @property
    def source_emoji(self) -> str:
        return {
            "Instagram": "📸",
            "TikTok": "▶️",
            "Google Maps": "🗺",
            "Manual Entry": "✏️",
        }.get(self.source_display, "🔗")

    def to_dict(self) -> dict:
        d = asdict(self)
        d["saved_at"] = self.saved_at.isoformat() if isinstance(self.saved_at, datetime) else self.saved_at
        return d


@dataclass
class Board:
    city: str
    places: list[Place]

    @property
    def visited_count(self) -> int:
        return sum(1 for p in self.places if p.visited)

    @property
    def emoji(self) -> str:
        return {
            "Miami": "🌴", "New York": "🗽", "Paris": "🗼",
            "Los Angeles": "🌅", "London": "🎡", "Barcelona": "🏖",
            "Tokyo": "⛩", "Mexico City": "🌵", "Lisbon": "🚋",
            "Madrid": "🥘", "Rome": "🏛", "Berlin": "🌆",
        }.get(self.city, "📍")
