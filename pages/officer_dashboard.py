# pages/officer_dashboard.py

import streamlit as st
import pandas as pd
from datetime import datetime

from auth import require_role, get_current_user
from nlp_engine import find_similar_issues, load_issues_for_similarity
from db import execute_query
import config

from analytics import (
    get_issue_counts_by_department,
    get_high_urgency_count,
    get_monthly_trends_figure
)

# ────────────────────────────────────────────────
# Pre-load similarity index once per session
# ────────────────────────────────────────────────
if 'similarity_loaded' not in st.session_state:
    with st.spinner("Loading similar issues index... (one-time setup)"):
        load_issues_for_similarity()
    st.session_state.similarity_loaded = True


# ────────────────────────────────────────────────
# Officer Dashboard
# ────────────────────────────────────────────────
def show_officer_dashboard():

    require_role("officer")
    user = get_current_user()

    dept = user.get('department', 'General')
    district = user.get('district', 'N/A')

    st.title("Officer Dashboard")
    st.write(f"**{user['name']}** | Department: **{dept}** | District: **{district}**")

    tab1, tab2, tab3 = st.tabs([
        "📥 Assigned Issues",
        "📊 Department Snapshot",
        "🔍 Respond to Issue"
    ])

    # =====================================================
    # TAB 1 — ASSIGNED ISSUES
    # =====================================================
    with tab1:

        st.subheader(f"Issues Assigned to {dept}")

        query = """
        SELECT 
            i.issue_id, i.issue_text, i.urgency, i.emotion_score,
            i.status, i.created_at, u.name as citizen_name, u.district
        FROM issues i
        JOIN users u ON i.user_id = u.user_id
        WHERE i.department = %s
          AND i.status NOT IN ('Resolved', 'Rejected', 'Closed')
        ORDER BY 
            CASE i.urgency 
                WHEN 'High' THEN 1
                WHEN 'Medium' THEN 2
                ELSE 3
            END,
            i.created_at DESC
        """

        issues = execute_query(query, (dept,), fetch=True)

        if not issues:
            st.info(f"No pending issues in {dept} department right now.")
        else:
            df = pd.DataFrame(issues)

            df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime("%d %b %Y %H:%M")
            df['emotion_score'] = df['emotion_score'].round(2)

            st.dataframe(
                df[['issue_id', 'issue_text', 'urgency', 'emotion_score',
                    'status', 'created_at', 'citizen_name', 'district']],
                column_config={
                    "issue_id": "ID",
                    "issue_text": st.column_config.TextColumn("Complaint", width="large"),
                    "urgency": st.column_config.SelectboxColumn(
                        "Urgency",
                        options=["High", "Medium", "Low"]
                    ),
                    "emotion_score": "Emotion",
                    "status": "Current Status",
                    "created_at": "Submitted",
                    "citizen_name": "Citizen",
                    "district": "District"
                },
                hide_index=True,
                use_container_width=True
            )

    # =====================================================
    # TAB 2 — DEPARTMENT SNAPSHOT
    # =====================================================
    with tab2:

        st.subheader("Quick Department Overview")

        col1, col2, col3 = st.columns(3)

        with col1:
            total_dept = len(execute_query(
                "SELECT issue_id FROM issues WHERE department = %s",
                (dept,),
                fetch=True
            ))
            st.metric("Total Dept Issues", total_dept)

        with col2:
            high_urg = get_high_urgency_count()
            st.metric("High Urgency (All Depts)", high_urg, delta_color="inverse")

        with col3:
            dept_counts = get_issue_counts_by_department()
            my_dept_count = dept_counts[
                dept_counts['department'] == dept
            ]['count'].values

            st.metric(
                f"{dept} Total Issues",
                int(my_dept_count[0]) if len(my_dept_count) > 0 else 0
            )

        st.markdown("---")

        st.subheader("Monthly Trends")
        st.plotly_chart(
            get_monthly_trends_figure(),
            use_container_width=True
        )

    # =====================================================
    # TAB 3 — RESPOND TO ISSUE
    # =====================================================
    with tab3:

        st.subheader("Respond to an Issue")

        all_issue_ids = execute_query(
            """
            SELECT issue_id
            FROM issues
            WHERE department = %s
            ORDER BY created_at DESC
            """,
            (dept,),
            fetch=True
        )

        issue_options = [f"#{r['issue_id']}" for r in all_issue_ids] if all_issue_ids else []

        selected = st.selectbox(
            "Select Issue",
            options=["Select an issue..."] + issue_options
        )

        if selected != "Select an issue...":

            issue_id = int(selected.replace("#", ""))

            detail_query = """
            SELECT i.*, u.name as citizen_name, u.district
            FROM issues i
            JOIN users u ON i.user_id = u.user_id
            WHERE i.issue_id = %s
            """

            detail_rows = execute_query(detail_query, (issue_id,), fetch=True)

            if not detail_rows:
                st.error("Issue not found.")
                return

            issue = detail_rows[0]

            st.markdown(
                f"**Issue #{issue_id}** — Submitted by "
                f"**{issue['citizen_name']}** ({issue['district']})"
            )

            st.caption(
                f"Urgency: **{issue['urgency']}** | "
                f"Emotion: **{issue['emotion_score']:.2f}** | "
                f"Status: **{issue['status']}**"
            )

            st.write(issue['issue_text'])

            # -------------------------------
            # Similar Issues
            # -------------------------------
            similar = find_similar_issues(issue['issue_text'], top_n=3)

            if similar:
                st.markdown("**Similar Past Issues**")
                for sim in similar:
                    st.caption(
                        f"ID #{sim['issue_id']} — "
                        f"Similarity: **{sim['similarity']*100:.0f}%**"
                    )
                    st.write(sim['text'])
                    st.markdown("---")
            else:
                st.info("No similar past issues found.")

            # -------------------------------
            # Previous Responses
            # -------------------------------
            resp_query = """
            SELECT r.response_text, r.response_date, u.name as officer
            FROM issue_responses r
            JOIN users u ON r.officer_id = u.user_id
            WHERE r.issue_id = %s
            ORDER BY r.response_date
            """

            responses = execute_query(resp_query, (issue_id,), fetch=True)

            if responses:
                st.markdown("**Previous Responses**")
                for r in responses:
                    st.markdown(
                        f"**{r['officer']}** — "
                        f"{r['response_date'].strftime('%d %b %Y %H:%M')}"
                    )
                    st.write(r['response_text'])
                    st.markdown("---")

            # -------------------------------
            # Response Form
            # -------------------------------
            with st.form(f"respond_form_{issue_id}"):

                response_text = st.text_area(
                    "Your Response / Update",
                    height=150
                )

                new_status = st.selectbox(
                    "Update Status",
                    options=config.ISSUE_STATUSES,
                    index=config.ISSUE_STATUSES.index(issue['status'])
                )

                submit = st.form_submit_button(
                    "Send Response & Update",
                    type="primary"
                )

                if submit:

                    if not response_text.strip():
                        st.error("Please write a response before submitting.")
                    else:
                        try:
                            execute_query(
                                """
                                INSERT INTO issue_responses
                                (issue_id, officer_id, response_text)
                                VALUES (%s, %s, %s)
                                """,
                                (issue_id, user['user_id'], response_text),
                                commit=True
                            )

                            execute_query(
                                """
                                UPDATE issues
                                SET status = %s,
                                    updated_at = CURRENT_TIMESTAMP
                                WHERE issue_id = %s
                                """,
                                (new_status, issue_id),
                                commit=True
                            )

                            st.success(
                                f"Response sent and status updated to **{new_status}**!"
                            )
                            st.rerun()

                        except Exception as e:
                            st.error(f"Error saving response: {e}")


# For direct testing
if __name__ == "__main__":
    show_officer_dashboard()
