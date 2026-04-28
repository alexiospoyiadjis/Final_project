# Curora — Streamlit Edition

A Python/Streamlit port of the Curora iOS app. Same product, same screens,
same data model — re-implemented as a single-page web app so it can run anywhere
Python runs.

## What carried over from the iOS version

| iOS screen                     | Streamlit equivalent                  |
| ------------------------------ | ------------------------------------- |
| `SplashView`                   | `curora/views/splash.py`              |
| `LoginView` (Firebase Auth)    | `curora/views/login.py` (local auth)  |
| `ConnectAccountsView`          | `curora/views/connect_accounts.py`    |
| `ImportingView`                | `curora/views/importing.py`           |
| `HomeView` + boards            | `curora/views/home.py`                |
| `CityBoardView`                | `curora/views/city_board.py`          |
| `PlaceDetailView`              | `curora/views/place_detail.py`        |
| `AddPlaceView`                 | `curora/views/add_place.py`           |
| `SearchView`                   | `curora/views/search.py`              |
| `PlanTripView`                 | `curora/views/trip.py`                |
| `ProfileView`                  | `curora/views/profile.py`             |
| `Place` / `Board` / `AppUser`  | `curora/models.py`                    |
| `FirestoreService`             | `curora/db.py` (SQLite)               |
| `StorageService`               | `curora/storage.py` (local JPEG)      |
| `AuthViewModel`                | `curora/auth.py` + `state.py`         |
| `Theme.swift` color palette    | `curora/theme.py` (CSS injection)     |
| *(new)* Friends system         | `curora/views/friends.py` + `db.py`   |

## Run it

```bash
cd streamlit_app
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at <http://localhost:8501>. Sign up with any email and password —
accounts are stored locally in `~/.curora/curora.db`, uploaded photos in
`~/.curora/images/<user-id>/`, and the Nominatim geocoding cache in
`~/.curora/geocode.json`. **New accounts are seeded with 12 demo places**
across Miami, NYC, Paris, and LA so the boards tab is alive on first load.

### Optional: Claude-powered auto-fill

The Add Place form has a `✨ Auto-fill with AI` panel that uses Claude to
suggest category, vibe, address, and a personal-feeling note from just a
place name + city. To enable it:

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# Open the file and paste your key from console.anthropic.com
```

Without the key, the panel is hidden and everything else works exactly the
same.

## Why SQLite instead of Firebase?

The iOS project ships with `GoogleService-Info.plist`, which only works for the
iOS bundle. A Streamlit port would need a Firebase **web** app config plus a
service-account JSON for Firestore writes. To keep the project runnable on a
fresh machine for grading, this version uses a local SQLite store that exposes
the same operations (`add_place`, `list_places`, `set_visited`, `set_rating`,
etc.) as the original Firestore service. Swapping the backend later only
touches `curora/db.py` — every view above it is unchanged.

## What's new beyond the iOS feature set (v2)

- **Seed data on signup** — every new account starts with 12 curated demo
  places (with real addresses + coordinates) so the boards tab is never
  empty during a demo.
- **Real maps** — every place is geocoded via OpenStreetMap Nominatim on
  save. City boards render an `🗺  Map` expander; place detail shows a
  zoomed-in pin. Coordinates are cached at `~/.curora/geocode.json` so
  the same address never hits the network twice.
- **Geographic trip planner** — itineraries now cluster nearby places per
  day using haversine distance, picking spread-out anchor places and
  filling each day with their nearest neighbours. Falls back to random
  shuffle when coordinates are missing.
- **Claude AI auto-fill** — `curora/ai.py` calls Claude Haiku 4.5 with
  tool-use for structured output. One click pre-fills category, vibe,
  address, and notes on the Add Place form. Optional — only shows up
  when an `ANTHROPIC_API_KEY` is set in Streamlit secrets.
- **Profile settings** — Reset-to-demo button so you can wipe and reseed
  any user account. Empty-state CTA on profile loads the demo set if
  the user clears their data.

## Original feature set

These cover the four "add more value" items from the professor's feedback:

- **Address** — every place stores an address. Detail screen renders an
  "Open in Google Maps" deep link, and the address shows in city-board cards
  and search rows.
- **Ranking** — 0–5 star slider on the detail screen. Search and city boards
  can sort by Highest Rated. Profile shows a "Top Rated" leaderboard.
- **Friends** — full system in `views/friends.py`:
  - Send a friend request by email
  - Accept / decline / cancel pending requests (the Friends tab shows a
    badge with the count of incoming requests)
  - Browse a friend's full boards read-only
  - **Friends' Recent Picks** strip on the Home tab
  - "Share with a friend" on any place you own → copies it into their
    collection
  - Friend ratings show as a per-friend list and an aggregate average on
    every place's detail screen, even if your friends saved it under their
    own copy.
- **Address + Ranking + Friends compose:** when a friend rates a place you
  also have, their score appears under "Friends have rated this," and the
  Maps link works on both your copy and theirs.

## Project layout

```
streamlit_app/
├── app.py                    # router (Splash → Login → Connect → Importing → Main)
├── requirements.txt
├── .streamlit/config.toml    # theme overrides
└── curora/
    ├── models.py             # Place / Board / AppUser dataclasses
    ├── theme.py              # color palette + global CSS
    ├── db.py                 # SQLite persistence
    ├── auth.py               # email + password auth (hashed)
    ├── storage.py            # image save/load
    ├── state.py              # session_state helpers + derived data
    └── views/                # one module per screen
```
