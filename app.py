# app.py - CORRECTED VERSION (no sidebar navigation, no duplicate titles, department conditional in register)
import streamlit as st
from datetime import datetime, timedelta
import traceback

# Our modules
import config
from auth import (
    init_session_state, is_authenticated, login_to_session, logout,
    login_user, register_user, require_role, get_current_user
)
from db import create_database_and_tables
from utils import show_success, show_error, show_info

# ────────────────────────────────────────────────
# Page Config
# ────────────────────────────────────────────────
st.set_page_config(
    page_title="SAMVAAN – Voice of the People",
    page_icon="🗣️🇮🇳",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://github.com/your-repo/samvaan/issues',
        'Report a bug': "https://github.com/your-repo/samvaan/issues",
        'About': "# SAMVAAN v0.1 – Citizen-Government Bridge\nBuilt with ❤️ in Hyderabad"
    }
)

# ────────────────────────────────────────────────
# One-time DB setup
# ────────────────────────────────────────────────
if 'db_initialized' not in st.session_state:
    try:
        create_database_and_tables()
        st.session_state.db_initialized = True
    except Exception as e:
        st.error(f"Critical: Database initialization failed\n{str(e)}")
        st.stop()

init_session_state()

# ────────────────────────────────────────────────
# Global error boundary
# ────────────────────────────────────────────────
def safe_main():
    try:
        main_content()
    except Exception as e:
        st.error("Something went wrong in the application")
        with st.expander("Technical details (for debugging)"):
            st.code(traceback.format_exc())
        st.info("Please try refreshing the page or contact support.")

# ────────────────────────────────────────────────
# Sidebar – user info + logout only (no navigation)
# ────────────────────────────────────────────────
def render_sidebar():
    with st.sidebar:
        st.markdown(
            "<h2 style='text-align:center; color:#1e88e5;'>SAMVAAN</h2>"
            "<p style='text-align:center; color:gray; margin-top:-12px;'>Citizen–Government Connect</p>",
            unsafe_allow_html=True
        )
        st.markdown("---")

        if is_authenticated():
            user = get_current_user()
            st.markdown(f"**👤 {user['name']}**")
            role_emoji = {"citizen": "🧑‍🌾", "officer": "👮", "admin": "🛠️"}.get(user['role'], "👤")
            st.caption(f"{role_emoji} {user['role'].title()} • {user.get('district', 'N/A')}")

            # Session timeout warning
            if st.session_state.last_activity:
                time_left = timedelta(minutes=60) - (datetime.now() - st.session_state.last_activity)
                if time_left < timedelta(minutes=5):
                    st.warning("⚠️ Session expires soon – stay active!")

            st.markdown("---")
            if st.button("🚪 Logout", type="primary", use_container_width=True):
                logout()
                st.rerun()

        else:
            st.info("Please login or register to continue")

        # Sidebar footer
        st.markdown("---")
        st.caption(f"SAMVAAN v0.1 • {datetime.now().year}")
        st.caption("Built for Telangana • Hyderabad")

# ────────────────────────────────────────────────
# Main Content
# ────────────────────────────────────────────────
def main_content():
    render_sidebar()

    if not is_authenticated():
        # ── Auth Screen ──
        st.markdown("<h1 style='text-align:center;'>Welcome to SAMVAAN</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align:center; color:gray;'>Your voice matters – connect directly with government officers</p>", unsafe_allow_html=True)

        tab_login, tab_reg = st.tabs(["🔑 Login", "✨ Register"])

        with tab_login:
            with st.form("login_form", clear_on_submit=False):
                col_email, col_pass = st.columns([3, 2])
                with col_email:
                    email = st.text_input("Email", placeholder="your@email.com", key="login_email")
                with col_pass:
                    password = st.text_input("Password", type="password", key="login_pass")

                submit_login = st.form_submit_button("Login →", type="primary", use_container_width=True)

                if submit_login:
                    with st.spinner("Authenticating..."):
                        success, msg, user_data = login_user(email, password)
                        if success:
                            login_to_session(user_data)
                            show_success("Login successful!")
                            st.rerun()
                        else:
                            show_error(msg)

        with tab_reg:
            with st.form("register_form"):
                col1, col2 = st.columns(2)
                with col1:
                    name = st.text_input("Full Name *")
                    email_reg = st.text_input("Email *")
                with col2:
                    role = st.selectbox("Register as *", ["citizen", "officer", "admin"])
                    district = st.text_input("District (optional)")

                # Department field – shown only for officer/admin
                department = None
                if role in ["officer", "admin"]:
                    department = st.text_input("Department (required)", placeholder="e.g. Water, Roads, Health")
                    if not department.strip():
                        st.warning("Department is required for officer/admin roles")

                col_pass1, col_pass2 = st.columns(2)
                with col_pass1:
                    password_reg = st.text_input("Password *", type="password")
                with col_pass2:
                    password_confirm = st.text_input("Confirm Password *", type="password")

                submit_reg = st.form_submit_button("Create Account", type="primary", use_container_width=True)

                if submit_reg:
                    if password_reg != password_confirm:
                        show_error("Passwords do not match")
                    elif not all([name, email_reg, password_reg]):
                        show_error("Required fields missing")
                    elif role in ["officer", "admin"] and not department:
                        show_error("Department is required for officer/admin roles")
                    else:
                        with st.spinner("Creating account..."):
                            success, msg = register_user(
                                name, email_reg, password_reg,
                                role=role, department=department, district=district
                            )
                            if success:
                                show_success(msg)
                            else:
                                show_error(msg)

    else:
        # ── Logged-in Dashboard Area ──
        user = get_current_user()

        # Show role-specific dashboard (no navigation needed, tabs are in dashboards)
        if user['role'] == 'citizen':
            from pages.citizen_dashboard import show_citizen_dashboard
            show_citizen_dashboard()

        elif user['role'] == 'officer':
            from pages.officer_dashboard import show_officer_dashboard
            show_officer_dashboard()

        elif user['role'] == 'admin':
            from pages.admin_dashboard import show_admin_dashboard
            show_admin_dashboard()

        else:
            st.error("Unknown role detected.")

    # ── Global Footer ──
    st.markdown("---")
    footer_html = f"""
    <div style='text-align:center; color:gray; padding:20px 0; font-size:0.9em;'>
        SAMVAAN – Empowering Citizens • {datetime.now().year} • Hyderabad, Telangana<br>
        <small>Built with Streamlit • MySQL • Python • For better governance</small>
    </div>
    """
    st.markdown(footer_html, unsafe_allow_html=True)

# ────────────────────────────────────────────────
# Run
# ────────────────────────────────────────────────
if __name__ == "__main__":
    safe_main()