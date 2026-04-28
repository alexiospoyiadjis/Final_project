"""Splash / onboarding slides — equivalent of SplashView.swift."""
import streamlit as st

from .. import state
from ..theme import COLORS


SLIDES = [
    ("your saved spots,\nfinally home.",
     "Collect every place you've ever wanted to visit."),
    ("curate your\nperfect world.",
     "Build beautiful boards by city, mood, and moment."),
    ("never lose a\ngood find again.",
     "Save from Instagram, TikTok, or anywhere — all in one place."),
]


def render() -> None:
    st.session_state.setdefault("splash_idx", 0)
    idx = st.session_state.splash_idx
    headline, sub = SLIDES[idx]

    st.markdown(
        f"""
        <div style="background:{COLORS['navy']}; min-height: 80vh; border-radius:20px;
                    padding: 60px 36px; text-align:center; color:{COLORS['warm_white']};">
          <div style="display:inline-block; background:{COLORS['terracotta']};
                      border-radius: 22px; width:72px; height:72px; line-height:72px;
                      font-size: 32px; margin-bottom: 24px;">📍</div>
          <h1 style="font-style: italic; font-size: 56px; color:{COLORS['warm_white']};
                     margin-bottom: 18px;">curora</h1>
          <div style="white-space: pre-line; opacity: 0.55; font-size: 14px;
                      letter-spacing: 0.3px; line-height: 1.7; margin-bottom: 16px;">
            {headline}
          </div>
          <div style="opacity: 0.4; font-size: 12px;">{sub}</div>
          <div style="margin-top: 36px;">
            {''.join(
                f'<span style="display:inline-block; height:6px; '
                f'width:{20 if i == idx else 6}px; border-radius:3px; margin:0 3px; '
                f'background:{COLORS["terracotta"] if i == idx else "rgba(255,255,255,0.2)"};"></span>'
                for i in range(len(SLIDES))
            )}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    cta_label = "Continue →" if idx < len(SLIDES) - 1 else "Get Started"
    if st.button(cta_label, use_container_width=True, key="splash_cta"):
        if idx < len(SLIDES) - 1:
            st.session_state.splash_idx += 1
        else:
            st.session_state.has_seen_splash = True
            state.goto("login")
        st.rerun()
