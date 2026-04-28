"""Faux import-progress screen — equivalent of ImportingView.swift."""
import time

import streamlit as st

from .. import state
from ..theme import COLORS


CHIPS = ["Restaurants", "Cafés", "Hotels", "Activities", "Vibes"]


def render() -> None:
    st.markdown(
        f"""
        <div style="background:{COLORS['navy']}; border-radius:20px; padding:60px 28px;
                    text-align:center; color:{COLORS['warm_white']};">
          <div style="display:inline-block; background:{COLORS['terracotta']}22;
                      border-radius:50%; width:100px; height:100px; line-height:100px;
                      font-size: 36px; margin-bottom: 24px;">📍</div>
          <h1 style="color:{COLORS['warm_white']}; font-size: 30px;">Finding your spots…</h1>
        </div>
        """,
        unsafe_allow_html=True,
    )

    progress = st.progress(0, text="Scanning…")
    chip_box = st.empty()

    for step in range(1, 6):
        time.sleep(0.4)
        progress.progress(step / 5, text=f"{step * 9} places discovered")
        chip_html = " ".join(
            f"<span class='curora-pill'>{c}</span>" for c in CHIPS[:step]
        )
        chip_box.markdown(f"<div style='text-align:center; margin-top:12px;'>{chip_html}</div>",
                          unsafe_allow_html=True)

    time.sleep(0.4)
    st.session_state.has_imported = True
    state.goto("main")
    st.rerun()
