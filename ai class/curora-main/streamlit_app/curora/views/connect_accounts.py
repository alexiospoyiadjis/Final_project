"""Connect-accounts onboarding — equivalent of ConnectAccountsView.swift."""
import streamlit as st

from .. import state
from ..theme import COLORS


PLATFORMS = [
    ("instagram", "Instagram",   "📸"),
    ("tiktok",    "TikTok",      "▶️"),
    ("gmaps",     "Google Maps", "🗺"),
]


def render() -> None:
    st.session_state.setdefault("connected_set", set())
    connected = st.session_state.connected_set

    st.markdown(
        f"""
        <div class="curora-label" style="color:{COLORS['terracotta']};">CONNECT</div>
        <h1>Connect your<br/>saved spots</h1>
        <p style="color:{COLORS['muted']}; line-height:1.7; font-size:13px;">
          Link your platforms so Curora can find the places you've already saved.
          You can always add more later.
        </p>
        <div class="curora-divider"></div>
        """,
        unsafe_allow_html=True,
    )

    for pid, name, emoji in PLATFORMS:
        is_connected = pid in connected
        status = "Connected ✓" if is_connected else "Tap to connect"
        col1, col2 = st.columns([5, 1])
        with col1:
            st.markdown(
                f"""
                <div class="curora-card" style="display:flex; align-items:center; gap:14px;
                     {'background:'+COLORS['sage']+'15; border-color:'+COLORS['sage']+'33;' if is_connected else ''}">
                  <div style="font-size: 22px; width: 44px; height: 44px; line-height: 44px;
                       text-align:center; background:{COLORS['blush']}55; border-radius: 10px;">
                    {emoji}
                  </div>
                  <div>
                    <div style="font-weight: 500; font-size: 14px;">{name}</div>
                    <div style="font-size: 11px; color: {COLORS['sage'] if is_connected else COLORS['muted']};">
                      {status}
                    </div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col2:
            label = "✓" if is_connected else "+"
            if st.button(label, key=f"connect_{pid}", use_container_width=True):
                if is_connected:
                    connected.discard(pid)
                else:
                    connected.add(pid)
                st.rerun()

    st.markdown(
        f"<p style='font-size:11px; color:{COLORS['muted']}; text-align:center; margin-top:24px;'>"
        f"Auto-import is coming soon. For now, add places manually after connecting.</p>",
        unsafe_allow_html=True,
    )

    if st.button("Continue →", use_container_width=True, key="connect_cta"):
        st.session_state.has_connected = True
        state.goto("importing")
        st.rerun()
