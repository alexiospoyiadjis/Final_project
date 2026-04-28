"""Friends — add by email, accept requests, browse a friend's boards.

This is the screen that backs the prof's "Connect with friends" feedback.
"""
from collections import Counter

import streamlit as st

from .. import db, state
from ..theme import COLORS, colorways


def render() -> None:
    user = st.session_state.user
    friend_id = st.session_state.selected_friend_id
    if friend_id:
        _render_friend_profile(friend_id)
        return

    st.markdown("<h1>Friends</h1>", unsafe_allow_html=True)
    st.markdown(
        f"<p style='color:{COLORS['muted']}; font-size:13px; line-height:1.6;'>"
        f"Add people by their Curora email. Once they accept, you'll see each "
        f"other's boards and can share places back and forth.</p>",
        unsafe_allow_html=True,
    )

    # ── Add friend form ──────────────────────────────────────────────
    with st.form("add_friend_form", clear_on_submit=True):
        email = st.text_input(
            "Friend's email",
            placeholder="friend@curora.dev",
            label_visibility="collapsed",
        )
        if st.form_submit_button("Send Friend Request", use_container_width=True):
            try:
                receiver = db.send_friend_request(user.id, email)
                st.success(f"Request sent to {receiver['display_name'] or receiver['email']} ✓")
                state.refresh_places()
            except ValueError as e:
                st.error(str(e))

    st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)

    # ── Incoming requests ────────────────────────────────────────────
    incoming = db.list_incoming_requests(user.id)
    if incoming:
        st.markdown(
            f"<div class='curora-label' style='color:{COLORS['terracotta']};'>"
            f"PENDING REQUESTS</div>",
            unsafe_allow_html=True,
        )
        for r in incoming:
            who = r["display_name"] or r["email"]
            c1, c2, c3 = st.columns([5, 1, 1])
            with c1:
                st.markdown(
                    f"""<div class="curora-card">
                          <b>{who}</b>
                          <div style="font-size:11px; color:{COLORS['muted']};">
                            {r['email']} · wants to connect
                          </div>
                        </div>""",
                    unsafe_allow_html=True,
                )
            with c2:
                if st.button("Accept", key=f"accept_{r['id']}", use_container_width=True):
                    db.accept_friend_request(r["id"], user.id)
                    state.refresh_places()
                    st.rerun()
            with c3:
                if st.button("Decline", key=f"reject_{r['id']}", use_container_width=True):
                    db.reject_friend_request(r["id"], user.id)
                    st.rerun()

    # ── Outgoing requests ────────────────────────────────────────────
    outgoing = db.list_outgoing_requests(user.id)
    if outgoing:
        st.markdown(
            f"<div class='curora-label' style='margin-top:18px;'>SENT</div>",
            unsafe_allow_html=True,
        )
        for r in outgoing:
            who = r["display_name"] or r["email"]
            c1, c2 = st.columns([5, 1])
            with c1:
                st.markdown(
                    f"""<div class="curora-card" style="opacity: 0.75;">
                          {who}
                          <span style='font-size:11px; color:{COLORS['muted']};'>
                            · waiting for them to accept
                          </span>
                        </div>""",
                    unsafe_allow_html=True,
                )
            with c2:
                if st.button("Cancel", key=f"cancel_{r['id']}", use_container_width=True):
                    db.reject_friend_request(user.id, r["id"])
                    st.rerun()

    # ── Friends list ─────────────────────────────────────────────────
    st.markdown(
        "<div class='curora-divider'></div>"
        "<h2 style='margin-top:8px;'>Your Friends</h2>",
        unsafe_allow_html=True,
    )
    friends = db.list_friends(user.id)
    if not friends:
        st.info("You haven't connected with anyone yet. Send your first request above.")
        return

    for f in friends:
        who = f["display_name"] or f["email"]
        friend_count = len(db.list_places(f["id"]))
        cities = len({p.city for p in db.list_places(f["id"])})
        c1, c2 = st.columns([5, 1])
        with c1:
            st.markdown(
                f"""<div class="curora-card" style="display:flex; align-items:center;
                                                    gap: 14px;">
                      <div style="background: linear-gradient(135deg, {COLORS['blush']},
                                  {COLORS['terracotta']}); width:42px; height:42px;
                                  border-radius:50%; line-height:42px;
                                  text-align:center; color:white; font-weight: 500;
                                  font-family: 'Cormorant Garamond', serif;">
                        {who[:1].upper()}
                      </div>
                      <div>
                        <div style="font-weight: 500;">{who}</div>
                        <div style="font-size:11px; color:{COLORS['muted']};">
                          {friend_count} place{'s' if friend_count != 1 else ''}
                          · {cities} cit{'ies' if cities != 1 else 'y'}
                        </div>
                      </div>
                    </div>""",
                unsafe_allow_html=True,
            )
        with c2:
            if st.button("Browse →", key=f"browse_{f['id']}", use_container_width=True):
                st.session_state.selected_friend_id = f["id"]
                st.rerun()


def _render_friend_profile(friend_id: str) -> None:
    user = st.session_state.user
    friend_row = db.get_user_by_id(friend_id)
    if not friend_row or not db.are_friends(user.id, friend_id):
        st.warning("That person isn't on your friends list.")
        if st.button("← Back"):
            st.session_state.selected_friend_id = None
            st.rerun()
        return

    if st.button("← Back to friends", key="friend_back"):
        st.session_state.selected_friend_id = None
        st.rerun()

    who = friend_row["display_name"] or friend_row["email"]
    places = db.list_places_for_friend(user.id, friend_id)
    cities = sorted({p.city for p in places})

    st.markdown(
        f"""
        <div style="text-align:center; padding: 20px 0 8px;">
          <div style="background: linear-gradient(135deg, {COLORS['blush']},
                      {COLORS['terracotta']}); width:64px; height:64px; border-radius:50%;
                      margin: 0 auto 12px; line-height: 64px; color: white;
                      font-family: 'Cormorant Garamond', serif; font-size: 28px;">
            {who[:1].upper()}
          </div>
          <h2 style="margin: 0;">{who}</h2>
          <div style="font-size: 12px; color:{COLORS['muted']};">{friend_row['email']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    s1, s2, s3 = st.columns(3)
    visited = sum(1 for p in places if p.visited)
    for col, value, label in (
        (s1, len(places), "Saved"),
        (s2, len(cities), "Cities"),
        (s3, visited, "Visited"),
    ):
        col.markdown(
            f"<div style='text-align:center;'>"
            f"<div class='curora-stat-value'>{value}</div>"
            f"<div class='curora-stat-label'>{label}</div></div>",
            unsafe_allow_html=True,
        )
    st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)

    if not places:
        st.info(f"{who} hasn't saved any places yet.")
    else:
        st.markdown(f"<h3>{who}'s Boards</h3>", unsafe_allow_html=True)
        # Group by city
        by_city: dict[str, list] = {}
        for p in places:
            by_city.setdefault(p.city, []).append(p)
        for city, ps in sorted(by_city.items(), key=lambda kv: -len(kv[1])):
            st.markdown(f"<div class='curora-label'>{city.upper()}</div>",
                        unsafe_allow_html=True)
            for p in ps[:6]:
                rating_str = f" · ★ {p.rating:.1f}" if p.rating else ""
                accent = colorways(p.category)
                st.markdown(
                    f"""<div class="curora-card" style="border-left: 3px solid {accent};
                                                          display: flex; gap: 12px;
                                                          align-items: center;">
                          <div style="font-size: 24px;">{p.category_emoji}</div>
                          <div style="flex: 1;">
                            <div style="font-weight: 500;">{p.name}</div>
                            <div style="font-size: 11px; color:{COLORS['muted']};">
                              {p.category} · {p.vibe}{rating_str}
                            </div>
                          </div>
                        </div>""",
                    unsafe_allow_html=True,
                )

    # Remove friend
    st.markdown("<div class='curora-divider'></div>", unsafe_allow_html=True)
    if st.button(f"Remove {who} from friends", key="remove_friend"):
        db.remove_friend(user.id, friend_id)
        state.refresh_places()
        st.session_state.selected_friend_id = None
        st.rerun()
