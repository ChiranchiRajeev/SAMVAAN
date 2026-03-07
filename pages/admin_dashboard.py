# pages/admin_dashboard.py
import streamlit as st
import pandas as pd
from datetime import datetime
import plotly.express as px

from auth import require_role, get_current_user
from db import execute_query
from analytics import (
    get_total_issues,
    get_issue_counts_by_department,
    get_high_urgency_count,
    get_average_resolution_time,
    get_monthly_trends_figure,
    detect_silent_zones,
    get_emotion_distribution_figure
)

# ✅ NEW IMPORT FOR SENTIMENT
from nlp_engine import detect_emotion


# ✅ NEW FUNCTION FOR SENTIMENT LABEL
def get_sentiment_label(text):
    score = detect_emotion(text)
    
    if score > 0.1:
        return "🟢 Positive"
    elif score < -0.1:
        return "🔴 Negative"
    else:
        return "🟡 Neutral"


# ────────────────────────────────────────────────
# Main admin dashboard
# ────────────────────────────────────────────────
def show_admin_dashboard():
    require_role("admin")
    user = get_current_user()
    
    st.title("Admin Dashboard")
    st.write(f"System Administrator: **{user['name']}**")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 System Analytics",
        "🚨 Silent Disengagement Zones",
        "🏢 Manage Departments",
        "👥 Users Overview",
        "🗣️ Anonymous Feedback"
    ])

    # ── Tab 1: System Analytics ──
    with tab1:
        st.subheader("Platform Overview")

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Issues", get_total_issues())
        with col2:
            st.metric("High Urgency Issues", get_high_urgency_count(), delta_color="inverse")
        with col3:
            avg_time = get_average_resolution_time()
            st.metric("Avg Resolution Time", f"{avg_time} days" if avg_time else "N/A")
        with col4:
            open_issues = len(execute_query(
                "SELECT issue_id FROM issues WHERE status = 'Open'", fetch=True
            ))
            st.metric("Open Issues", open_issues)

        st.markdown("---")

        st.subheader("Monthly Trends")
        st.plotly_chart(get_monthly_trends_figure(), use_container_width=True)

        st.subheader("Emotion Score Distribution")
        st.plotly_chart(get_emotion_distribution_figure(), use_container_width=True)

        st.subheader("Issues by Department")
        dept_df = get_issue_counts_by_department()
        if not dept_df.empty:
            fig = px.bar(
                dept_df,
                x='department',
                y='count',
                title="Issues per Department",
                color='count',
                color_continuous_scale='Blues'
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No department data yet.")

    # ── Tab 2: Silent Zones ──
    with tab2:
        st.subheader("Silent Disengagement Detection")
        st.caption("Districts with >40% drop in complaints in last 30 days vs previous 30 days")

        flagged = detect_silent_zones(40)

        if not flagged:
            st.success("No silent zones detected at this time. Good citizen engagement!")
        else:
            st.warning(f"{len(flagged)} district(s) flagged for potential disengagement")
            df_flagged = pd.DataFrame(flagged)
            st.dataframe(
                df_flagged[['district', 'previous_count', 'current_count', 'drop_percentage']],
                column_config={
                    "district": "District",
                    "previous_count": "Prev 30 days",
                    "current_count": "Last 30 days",
                    "drop_percentage": st.column_config.NumberColumn("% Drop", format="%.1f%%")
                },
                hide_index=True,
                use_container_width=True
            )

    # ── Tab 3: Manage Departments ──
    with tab3:
        st.subheader("Manage Departments")

        depts = execute_query(
            "SELECT dept_id, dept_name, district FROM departments ORDER BY dept_name",
            fetch=True
        )
        if depts:
            st.dataframe(
                pd.DataFrame(depts),
                column_config={"dept_id": "ID", "dept_name": "Department", "district": "District"},
                hide_index=True
            )
        else:
            st.info("No departments added yet.")

        with st.form("add_department"):
            st.markdown("**Add New Department**")
            col1, col2 = st.columns(2)
            with col1:
                new_dept_name = st.text_input("Department Name", placeholder="e.g. Water Supply")
            with col2:
                new_district = st.text_input("District", placeholder="Hyderabad")

            if st.form_submit_button("Add Department", type="primary"):
                if not new_dept_name.strip():
                    st.error("Department name is required.")
                else:
                    try:
                        query = """
                        INSERT INTO departments (dept_name, district)
                        VALUES (%s, %s)
                        """
                        execute_query(query, (new_dept_name.strip(), new_district.strip() or None), commit=True)
                        st.success(f"Department '{new_dept_name}' added successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error adding department: {e}")

    # ── Tab 4: Users Overview ──
    with tab4:
        st.subheader("Registered Users")

        users = execute_query(
            """
            SELECT 
                user_id, name, email, role, department, district, created_at
            FROM users
            ORDER BY created_at DESC
            """,
            fetch=True
        )

        if not users:
            st.info("No users registered yet.")
        else:
            df_users = pd.DataFrame(users)
            df_users['created_at'] = pd.to_datetime(df_users['created_at']).dt.strftime("%d %b %Y")
            
            st.dataframe(
                df_users,
                column_config={
                    "user_id": "ID",
                    "name": "Name",
                    "email": "Email",
                    "role": st.column_config.SelectboxColumn("Role", options=["citizen", "officer", "admin"]),
                    "department": "Department",
                    "district": "District",
                    "created_at": "Joined"
                },
                hide_index=True,
                use_container_width=True
            )

            st.caption("Full user management (edit/delete/assign) coming in future updates.")

    # ── Tab 5: Anonymous Feedback ──
    with tab5:
        st.subheader("Anonymous Feedback Entries")

        feedback = execute_query(
            """
            SELECT 
                feedback_id, feedback_text, created_at
            FROM anonymous_feedback
            ORDER BY created_at DESC
            """,
            fetch=True
        )

        if not feedback:
            st.info("No anonymous feedback submitted yet.")
        else:
            df_feedback = pd.DataFrame(feedback)
            df_feedback['created_at'] = pd.to_datetime(df_feedback['created_at']).dt.strftime("%d %b %Y %H:%M")

            # ✅ APPLY SENTIMENT
            df_feedback['Nature'] = df_feedback['feedback_text'].apply(get_sentiment_label)
            
            st.dataframe(
                df_feedback,
                column_config={
                    "feedback_id": "ID",
                    "feedback_text": st.column_config.TextColumn("Feedback", width="large"),
                    "Nature": "Nature",
                    "created_at": "Submitted"
                },
                hide_index=True,
                use_container_width=True
            )

            st.caption("Anonymous feedbacks are stored without user information.")


if __name__ == "__main__":
    show_admin_dashboard()