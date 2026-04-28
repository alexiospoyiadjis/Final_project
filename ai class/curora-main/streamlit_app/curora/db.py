"""SQLite-backed persistence layer.

Mirrors the Firestore service from the iOS app: per-user `places` collection
plus a `users` table. Database file lives at ~/.curora/curora.db.
"""
from __future__ import annotations

import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

from .models import Place


DATA_DIR = Path.home() / ".curora"
DATA_DIR.mkdir(exist_ok=True)
IMAGES_DIR = DATA_DIR / "images"
IMAGES_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "curora.db"


@contextmanager
def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init_db() -> None:
    with _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id           TEXT PRIMARY KEY,
            email        TEXT UNIQUE NOT NULL,
            password     TEXT NOT NULL,
            display_name TEXT,
            created_at   TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS places (
            id          TEXT PRIMARY KEY,
            user_id     TEXT NOT NULL,
            name        TEXT NOT NULL,
            city        TEXT NOT NULL,
            country     TEXT,
            address     TEXT,
            category    TEXT,
            vibe        TEXT,
            source_url  TEXT,
            image_path  TEXT,
            notes       TEXT,
            visited     INTEGER DEFAULT 0,
            rating      REAL,
            latitude    REAL,
            longitude   REAL,
            saved_at    TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        );

        CREATE INDEX IF NOT EXISTS idx_places_user ON places (user_id);
        CREATE INDEX IF NOT EXISTS idx_places_city ON places (user_id, city);

        -- One row per direction: (requester → receiver, status='pending'),
        -- becomes ('accepted') after the receiver accepts. Reject = delete.
        CREATE TABLE IF NOT EXISTS friendships (
            requester_id TEXT NOT NULL,
            receiver_id  TEXT NOT NULL,
            status       TEXT NOT NULL,
            created_at   TEXT NOT NULL,
            PRIMARY KEY (requester_id, receiver_id),
            FOREIGN KEY (requester_id) REFERENCES users (id),
            FOREIGN KEY (receiver_id)  REFERENCES users (id)
        );
        CREATE INDEX IF NOT EXISTS idx_friendships_receiver
            ON friendships (receiver_id, status);
        CREATE INDEX IF NOT EXISTS idx_friendships_requester
            ON friendships (requester_id, status);
        """)
        # Cheap idempotent migration for older DBs
        cols = {row["name"] for row in c.execute("PRAGMA table_info(places)")}
        if "latitude" not in cols:
            c.execute("ALTER TABLE places ADD COLUMN latitude REAL")
        if "longitude" not in cols:
            c.execute("ALTER TABLE places ADD COLUMN longitude REAL")


# ──────────────────────────── Users ────────────────────────────
def create_user(user_id: str, email: str, password_hash: str, display_name: str) -> None:
    with _conn() as c:
        c.execute(
            "INSERT INTO users (id, email, password, display_name, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, email, password_hash, display_name, datetime.utcnow().isoformat()),
        )


def get_user_by_email(email: str) -> Optional[sqlite3.Row]:
    with _conn() as c:
        row = c.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return row


def get_user_by_id(user_id: str) -> Optional[sqlite3.Row]:
    with _conn() as c:
        return c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


# ──────────────────────────── Places ───────────────────────────
def _row_to_place(row: sqlite3.Row) -> Place:
    return Place(
        id=row["id"],
        user_id=row["user_id"],
        name=row["name"],
        city=row["city"],
        country=row["country"] or "",
        address=row["address"] or "",
        category=row["category"] or "Other",
        vibe=row["vibe"] or "Casual",
        source_url=row["source_url"] or "",
        image_path=row["image_path"] or "",
        notes=row["notes"] or "",
        visited=bool(row["visited"]),
        rating=row["rating"],
        latitude=row["latitude"] if "latitude" in row.keys() else None,
        longitude=row["longitude"] if "longitude" in row.keys() else None,
        saved_at=datetime.fromisoformat(row["saved_at"]),
    )


def list_places(user_id: str) -> list[Place]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM places WHERE user_id = ? ORDER BY saved_at DESC",
            (user_id,),
        ).fetchall()
    return [_row_to_place(r) for r in rows]


def add_place(p: Place) -> None:
    with _conn() as c:
        c.execute(
            """INSERT INTO places
               (id, user_id, name, city, country, address, category, vibe,
                source_url, image_path, notes, visited, rating,
                latitude, longitude, saved_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                p.id, p.user_id, p.name, p.city, p.country, p.address,
                p.category, p.vibe, p.source_url, p.image_path, p.notes,
                int(p.visited), p.rating, p.latitude, p.longitude,
                p.saved_at.isoformat(),
            ),
        )


def update_place(p: Place) -> None:
    with _conn() as c:
        c.execute(
            """UPDATE places SET name=?, city=?, country=?, address=?, category=?,
               vibe=?, source_url=?, image_path=?, notes=?, visited=?, rating=?,
               latitude=?, longitude=?
               WHERE id=? AND user_id=?""",
            (
                p.name, p.city, p.country, p.address, p.category, p.vibe,
                p.source_url, p.image_path, p.notes, int(p.visited), p.rating,
                p.latitude, p.longitude,
                p.id, p.user_id,
            ),
        )


def set_coords(place_id: str, user_id: str, lat: float, lon: float) -> None:
    with _conn() as c:
        c.execute(
            "UPDATE places SET latitude=?, longitude=? WHERE id=? AND user_id=?",
            (lat, lon, place_id, user_id),
        )


def delete_place(place_id: str, user_id: str) -> None:
    with _conn() as c:
        c.execute("DELETE FROM places WHERE id=? AND user_id=?", (place_id, user_id))


def set_visited(place_id: str, user_id: str, visited: bool) -> None:
    with _conn() as c:
        c.execute(
            "UPDATE places SET visited=? WHERE id=? AND user_id=?",
            (int(visited), place_id, user_id),
        )


def set_rating(place_id: str, user_id: str, rating: Optional[float]) -> None:
    with _conn() as c:
        c.execute(
            "UPDATE places SET rating=? WHERE id=? AND user_id=?",
            (rating, place_id, user_id),
        )


# ──────────────────────────── Friendships ──────────────────────────
def send_friend_request(requester_id: str, receiver_email: str) -> sqlite3.Row:
    receiver = get_user_by_email(receiver_email.strip().lower())
    if not receiver:
        raise ValueError("No Curora user found for that email.")
    if receiver["id"] == requester_id:
        raise ValueError("You can't add yourself as a friend.")

    with _conn() as c:
        # Already friends or pending in either direction?
        existing = c.execute(
            """SELECT * FROM friendships
               WHERE (requester_id = ? AND receiver_id = ?)
                  OR (requester_id = ? AND receiver_id = ?)""",
            (requester_id, receiver["id"], receiver["id"], requester_id),
        ).fetchone()
        if existing:
            if existing["status"] == "accepted":
                raise ValueError("You're already friends.")
            raise ValueError("A request between you two is already pending.")

        c.execute(
            """INSERT INTO friendships (requester_id, receiver_id, status, created_at)
               VALUES (?, ?, 'pending', ?)""",
            (requester_id, receiver["id"], datetime.utcnow().isoformat()),
        )
    return receiver


def accept_friend_request(requester_id: str, receiver_id: str) -> None:
    with _conn() as c:
        c.execute(
            """UPDATE friendships SET status = 'accepted'
               WHERE requester_id = ? AND receiver_id = ? AND status = 'pending'""",
            (requester_id, receiver_id),
        )


def reject_friend_request(requester_id: str, receiver_id: str) -> None:
    with _conn() as c:
        c.execute(
            """DELETE FROM friendships
               WHERE requester_id = ? AND receiver_id = ?""",
            (requester_id, receiver_id),
        )


def remove_friend(user_a: str, user_b: str) -> None:
    with _conn() as c:
        c.execute(
            """DELETE FROM friendships
               WHERE (requester_id = ? AND receiver_id = ?)
                  OR (requester_id = ? AND receiver_id = ?)""",
            (user_a, user_b, user_b, user_a),
        )


def list_friends(user_id: str) -> list[sqlite3.Row]:
    """Accepted friendships in either direction → returns the *other* user's row."""
    with _conn() as c:
        return c.execute(
            """SELECT u.* FROM users u
               JOIN friendships f
                 ON (f.receiver_id = u.id  AND f.requester_id = ?)
                 OR (f.requester_id = u.id AND f.receiver_id  = ?)
               WHERE f.status = 'accepted'
               ORDER BY u.display_name COLLATE NOCASE""",
            (user_id, user_id),
        ).fetchall()


def list_incoming_requests(user_id: str) -> list[sqlite3.Row]:
    with _conn() as c:
        return c.execute(
            """SELECT u.*, f.created_at AS requested_at
               FROM friendships f JOIN users u ON u.id = f.requester_id
               WHERE f.receiver_id = ? AND f.status = 'pending'
               ORDER BY f.created_at DESC""",
            (user_id,),
        ).fetchall()


def list_outgoing_requests(user_id: str) -> list[sqlite3.Row]:
    with _conn() as c:
        return c.execute(
            """SELECT u.*, f.created_at AS requested_at
               FROM friendships f JOIN users u ON u.id = f.receiver_id
               WHERE f.requester_id = ? AND f.status = 'pending'
               ORDER BY f.created_at DESC""",
            (user_id,),
        ).fetchall()


def are_friends(user_a: str, user_b: str) -> bool:
    with _conn() as c:
        row = c.execute(
            """SELECT 1 FROM friendships
               WHERE status = 'accepted'
                 AND ((requester_id = ? AND receiver_id = ?)
                   OR (requester_id = ? AND receiver_id = ?))""",
            (user_a, user_b, user_b, user_a),
        ).fetchone()
    return row is not None


def list_friend_places(user_id: str, limit: Optional[int] = None) -> list[tuple[Place, str, str]]:
    """Recent places saved by the user's friends.

    Returns tuples of (place, friend_display_name, friend_email).
    """
    with _conn() as c:
        sql = """
            SELECT p.*, u.display_name AS friend_name, u.email AS friend_email
            FROM places p
            JOIN users u ON u.id = p.user_id
            JOIN friendships f
              ON ((f.requester_id = u.id AND f.receiver_id = ?)
               OR (f.receiver_id  = u.id AND f.requester_id = ?))
            WHERE f.status = 'accepted'
            ORDER BY p.saved_at DESC
        """
        params: tuple = (user_id, user_id)
        if limit is not None:
            sql += " LIMIT ?"
            params = (*params, limit)
        rows = c.execute(sql, params).fetchall()
    return [(_row_to_place(r), r["friend_name"] or r["friend_email"], r["friend_email"])
            for r in rows]


def list_places_for_friend(user_id: str, friend_id: str) -> list[Place]:
    """Read-only view of one friend's places (only if the friendship is accepted)."""
    if not are_friends(user_id, friend_id):
        return []
    return list_places(friend_id)


def friend_rated_keys(user_id: str) -> set[tuple[str, str]]:
    """Return the set of (name_lower, city_lower) that ANY accepted friend has rated.

    Used by the city map to highlight pins your friends have weighed in on.
    """
    with _conn() as c:
        rows = c.execute(
            """SELECT DISTINCT LOWER(p.name) AS nm, LOWER(p.city) AS ct
               FROM places p
               JOIN friendships f
                 ON ((f.requester_id = p.user_id AND f.receiver_id = ?)
                  OR (f.receiver_id  = p.user_id AND f.requester_id = ?))
               WHERE f.status = 'accepted' AND p.rating IS NOT NULL""",
            (user_id, user_id),
        ).fetchall()
    return {(r["nm"], r["ct"]) for r in rows}


def friend_ratings_for_place(user_id: str, place_name: str, city: str) -> list[tuple[str, float]]:
    """Find ratings from your friends on places matching this name + city.

    Returns (friend_display, rating) sorted high → low.
    """
    with _conn() as c:
        rows = c.execute(
            """SELECT COALESCE(NULLIF(u.display_name, ''), u.email) AS who, p.rating
               FROM places p
               JOIN users u ON u.id = p.user_id
               JOIN friendships f
                 ON ((f.requester_id = u.id AND f.receiver_id = ?)
                  OR (f.receiver_id  = u.id AND f.requester_id = ?))
               WHERE f.status = 'accepted'
                 AND p.rating IS NOT NULL
                 AND LOWER(p.name) = LOWER(?)
                 AND LOWER(p.city) = LOWER(?)
               ORDER BY p.rating DESC""",
            (user_id, user_id, place_name, city),
        ).fetchall()
    return [(r["who"], float(r["rating"])) for r in rows]


def share_place(place_id: str, from_user_id: str, to_user_id: str) -> Optional[Place]:
    """Copy a place into the recipient's collection (idempotent on name + city)."""
    if not are_friends(from_user_id, to_user_id):
        raise ValueError("You can only share with accepted friends.")

    with _conn() as c:
        original = c.execute(
            "SELECT * FROM places WHERE id = ? AND user_id = ?",
            (place_id, from_user_id),
        ).fetchone()
        if not original:
            return None

        # Skip if recipient already has this place by name+city
        dupe = c.execute(
            "SELECT 1 FROM places WHERE user_id = ? AND LOWER(name) = LOWER(?) AND LOWER(city) = LOWER(?)",
            (to_user_id, original["name"], original["city"]),
        ).fetchone()
        if dupe:
            return None

    new_place = _row_to_place(original)
    new_place.id = secrets.token_hex(12)
    new_place.user_id = to_user_id
    new_place.visited = False
    new_place.rating = None
    new_place.saved_at = datetime.utcnow()
    new_place.image_path = ""  # don't copy the file across users
    add_place(new_place)
    return new_place
