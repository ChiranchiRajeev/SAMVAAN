# utils.py
import re
from datetime import datetime
import streamlit as st

# ────────────────────────────────────────────────
# Date & Time Formatting
# ────────────────────────────────────────────────
def format_datetime(dt: datetime | str, format_str: str = "%d %b %Y %H:%M") -> str:
    """Convert datetime or string to nice readable format"""
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt.replace(" ", "T"))
        except:
            return dt  # fallback
    if isinstance(dt, datetime):
        return dt.strftime(format_str)
    return "N/A"


def time_ago(dt: datetime | str) -> str:
    """Human-friendly 'X days ago' format"""
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt.replace(" ", "T"))
        except:
            return dt
    
    delta = datetime.now() - dt
    if delta.days > 365:
        return f"{delta.days // 365}y ago"
    elif delta.days > 30:
        return f"{delta.days // 30}mo ago"
    elif delta.days > 0:
        return f"{delta.days}d ago"
    elif delta.seconds > 3600:
        return f"{delta.seconds // 3600}h ago"
    elif delta.seconds > 60:
        return f"{delta.seconds // 60}m ago"
    else:
        return "just now"


# ────────────────────────────────────────────────
# Text Helpers
# ────────────────────────────────────────────────
def truncate_text(text: str, max_len: int = 180, add_ellipsis: bool = True) -> str:
    """Shorten long text for display (e.g. in tables)"""
    if not text:
        return ""
    if len(text) <= max_len:
        return text
    return text[:max_len].rsplit(' ', 1)[0] + ("..." if add_ellipsis else "")


def clean_input(text: str) -> str:
    """Basic sanitization: strip, remove excessive whitespace"""
    if not isinstance(text, str):
        return ""
    text = re.sub(r'\s+', ' ', text.strip())
    return text


def is_valid_email(email: str) -> bool:
    """Simple email validation regex"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


# ────────────────────────────────────────────────
# Streamlit Helpers
# ────────────────────────────────────────────────
def show_success(msg: str, icon: str = "✅"):
    st.success(msg, icon=icon)


def show_error(msg: str, icon: str = "🚨"):
    st.error(msg, icon=icon)


def show_info(msg: str, icon: str = "ℹ️"):
    st.info(msg, icon=icon)


def spinner_wrapper(task_name: str):
    """Context manager for consistent spinners"""
    return st.spinner(f"{task_name}...")


# ────────────────────────────────────────────────
# Urgency Color Mapping (for badges/tables)
# ────────────────────────────────────────────────
def get_urgency_color(urgency: str) -> str:
    colors = {
        "High": "red",
        "Medium": "orange",
        "Low": "green"
    }
    return colors.get(urgency, "grey")


def urgency_badge(urgency: str) -> str:
    color = get_urgency_color(urgency)
    return f'<span style="background-color:{color};color:white;padding:4px 8px;border-radius:4px;font-weight:bold;">{urgency}</span>'


# ────────────────────────────────────────────────
# Quick test (run file directly)
# ────────────────────────────────────────────────
if __name__ == "__main__":
    now = datetime.now()
    print("time_ago(now):", time_ago(now))
    print("truncate_text:", truncate_text("This is a very long complaint text that needs to be shortened for display in tables or cards.", 60))
    print("urgency_badge:", urgency_badge("High"))