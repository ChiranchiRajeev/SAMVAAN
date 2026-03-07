# auth.py - FINAL WORKING VERSION (no invalid hash issues)
import bcrypt
import streamlit as st
from datetime import datetime, timedelta

import db  # your database helpers

# ────────────────────────────────────────────────
# Password hashing helpers
# ────────────────────────────────────────────────
def hash_password(password: str) -> bytes:
    """Generate a valid bcrypt hash (always returns bytes)"""
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed


def verify_password(plain_password: str, stored_hash: any) -> bool:
    """Safe password verification - handles any stored format gracefully"""
    # Convert stored hash to bytes if it's a string (old DB rows)
    if isinstance(stored_hash, str):
        stored_hash = stored_hash.encode('utf-8')
    
    if not isinstance(stored_hash, bytes) or len(stored_hash) < 59:
        return False  # invalid format → fail safely
    
    try:
        return bcrypt.checkpw(plain_password.encode('utf-8'), stored_hash)
    except Exception:
        return False  # corrupted hash


# ────────────────────────────────────────────────
# Register new user
# ────────────────────────────────────────────────
def register_user(name: str, email: str, password: str, role: str = 'citizen',
                  department: str = None, district: str = None) -> tuple[bool, str]:
    name = name.strip()
    email = email.strip().lower()
    
    if not name or not email or not password:
        return False, "All fields are required"

    if len(password) < 8:
        return False, "Password must be at least 8 characters long"

    existing = db.get_user_by_email(email)
    if existing:
        return False, "Email already registered"

    try:
        password_hash = hash_password(password)  # always bytes
    except ValueError as e:
        return False, str(e)

    try:
        user_id = db.create_user(
            name=name,
            email=email,
            password_hash=password_hash,
            role=role,
            department=department.strip() if department else None,
            district=district.strip() if district else None
        )
        return True, f"Registration successful! Welcome, {name}. You can now log in."
    except Exception as e:
        return False, f"Database error during registration: {str(e)}"


# ────────────────────────────────────────────────
# Login user
# ────────────────────────────────────────────────
def login_user(email: str, password: str) -> tuple[bool, str, dict | None]:
    email = email.strip().lower()

    user = db.get_user_by_email(email)
    if not user:
        return False, "Email not found. Please register first.", None

    if not verify_password(password, user.get('password_hash')):
        return False, "Incorrect password. Please try again.", None

    user_data = {k: v for k, v in user.items() if k != 'password_hash'}
    return True, "Login successful", user_data


# ────────────────────────────────────────────────
# Session management
# ────────────────────────────────────────────────
def init_session_state():
    defaults = {
        'logged_in': False,
        'user': None,
        'last_activity': None,
        'role': None
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def login_to_session(user_data: dict):
    st.session_state.logged_in = True
    st.session_state.user = user_data
    st.session_state.role = user_data.get('role')
    st.session_state.last_activity = datetime.now()


def is_authenticated() -> bool:
    init_session_state()
    if not st.session_state.logged_in or not st.session_state.user:
        return False

    last = st.session_state.last_activity
    if last and (datetime.now() - last) > timedelta(minutes=60):
        logout()
        return False

    st.session_state.last_activity = datetime.now()
    return True


def get_current_user():
    return st.session_state.user if is_authenticated() else None


def logout():
    for key in ['logged_in', 'user', 'role', 'last_activity']:
        if key in st.session_state:
            del st.session_state[key]
    st.rerun()


def require_role(required_role: str | list[str]):
    if not is_authenticated():
        st.warning("Please log in to access this page.")
        st.stop()

    current = st.session_state.role
    allowed = [required_role] if isinstance(required_role, str) else required_role

    if current not in allowed:
        st.error(f"Access denied. This page is for {', '.join(allowed)} only.")
        st.stop()