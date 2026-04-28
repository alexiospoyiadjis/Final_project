"""Login / sign-up screen — equivalent of LoginView.swift."""
import streamlit as st

from .. import auth, state
from ..theme import COLORS


def render() -> None:
    st.session_state.setdefault("login_is_signup", False)

    st.markdown(
        f"""
        <div style="background:{COLORS['navy']}; border-radius: 20px; padding: 48px 28px;
                    text-align:center; color:{COLORS['warm_white']}; margin-bottom: 24px;">
          <div style="display:inline-block; background:{COLORS['terracotta']};
                      border-radius: 18px; width:64px; height:64px; line-height:64px;
                      font-size: 26px; margin-bottom: 16px;">📍</div>
          <h1 style="font-style: italic; font-size: 44px; color:{COLORS['cream']};
                     margin: 0;">curora</h1>
          <div style="opacity: 0.4; font-size: 12px; letter-spacing: 1.2px;
                      margin-top: 8px;">your saved spots, finally home</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    is_signup = st.session_state.login_is_signup

    with st.form("login_form", clear_on_submit=False):
        if is_signup:
            name = st.text_input("Your name", key="login_name")
        else:
            name = ""
        email = st.text_input("Email address", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")

        submitted = st.form_submit_button(
            "Create Account" if is_signup else "Sign In",
            use_container_width=True,
        )

    if submitted:
        try:
            if is_signup:
                user = auth.sign_up(email, password, name)
            else:
                user = auth.sign_in(email, password)
            state.login(user)
            state.goto("connect" if is_signup or not st.session_state.has_connected else "main")
            st.rerun()
        except ValueError as e:
            st.error(str(e))

    cols = st.columns([1, 1])
    with cols[0]:
        toggle_label = ("Already have an account? Sign in"
                        if is_signup else "New to Curora? Create an account")
        if st.button(toggle_label, key="login_toggle", use_container_width=True):
            st.session_state.login_is_signup = not is_signup
            st.rerun()
    with cols[1]:
        if st.button("← Back to splash", key="login_back", use_container_width=True):
            state.goto("splash")
            st.rerun()
