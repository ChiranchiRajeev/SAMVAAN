# pages/citizen_dashboard.py
import streamlit as st
import pandas as pd
from datetime import datetime

from auth import require_role, get_current_user
from nlp_engine import process_new_issue, find_similar_issues
from db import execute_query

# ────────────────────────────────────────────────
# Helper: Load policies (from DB or fallback CSV)
# ────────────────────────────────────────────────
@st.cache_data(ttl=3600)
def load_policies():
    query = "SELECT policy_id, policy_name, summary, eligibility, required_documents FROM policies"
    rows = execute_query(query, fetch=True)
    if rows:
        return pd.DataFrame(rows)
    
    # Fallback if DB empty
    try:
        df = pd.read_csv("data/policies.csv")
        return df
    except:
        return pd.DataFrame({
            "policy_name": ["Sample Policy 1", "Sample Policy 2"],
            "summary": ["Basic summary 1", "Basic summary 2"],
            "eligibility": ["Everyone", "Low income"],
            "required_documents": ["Aadhaar", "Income certificate"]
        })

# ────────────────────────────────────────────────
# Main citizen dashboard
# ────────────────────────────────────────────────
def show_citizen_dashboard():
    require_role("citizen")
    user = get_current_user()
    
    st.title("Citizen Dashboard")
    st.write(f"Welcome, **{user['name']}** from **{user.get('district', 'your area')}**")

    tab1, tab2, tab3, tab4 = st.tabs([
        "📝 Submit New Issue",
        "📋 Track My Issues",
        "📚 Policy Explainer",
        "🗣️ Anonymous Feedback"
    ])

    # ── Tab 1: Submit New Issue ──
    with tab1:
        st.subheader("Describe Your Issue")

        issue_text = st.text_area(
            "Please explain your problem in detail (the more details, the better)",
            height=180,
            placeholder="Example: No water supply in my area for the last 4 days. It's affecting drinking and cooking..."
        )

        # 🔥 NLP Similar Issue Detection (LIVE)
        if issue_text and issue_text.strip() and len(issue_text.split()) > 3:
            try:
                similar = find_similar_issues(issue_text)

                if similar:
                    st.warning("⚠️ Similar issues already reported:")
                    for s in similar:
                        st.markdown(
                            f"🔹 **Issue #{s['issue_id']}**  \n"
                            f"Similarity: **{s['similarity']*100:.1f}%**  \n"
                            f"{s['text']}"
                        )
            except Exception as e:
                st.error(f"Similarity check failed: {e}")

        col1, col2 = st.columns([3, 1])

        with col1:
            if st.button("Submit Issue", type="primary", use_container_width=True):

                if not issue_text.strip():
                    st.error("Please describe the issue before submitting.")

                else:
                    with st.spinner("Processing your complaint with AI..."):
                        try:
                            # 🔥 Optional: Block duplicates (very high similarity)
                            similar = find_similar_issues(issue_text)
                            if similar and similar[0]['similarity'] > 0.9:
                                st.error("This issue is already reported. Please track existing issue instead.")
                                return

                            processed = process_new_issue(issue_text)
                            
                            query = """
                            INSERT INTO issues 
                            (user_id, issue_text, category, urgency, emotion_score, department, status)
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                            """

                            issue_id = execute_query(
                                query,
                                (
                                    user['user_id'],
                                    issue_text,
                                    processed['category'],
                                    processed['urgency'],
                                    processed['emotion_score'],
                                    processed['department'],
                                    processed['status']
                                ),
                                commit=True
                            )

                            st.success(f"Issue submitted successfully! Reference ID: **#{issue_id}**")

                        except Exception as e:
                            st.error(f"Error submitting issue: {e}")

        with col2:
            st.caption("Your privacy is protected")

    # ── Tab 2: Track My Issues ──
    with tab2:
        st.subheader("My Submitted Issues")

        query = """
        SELECT 
            i.issue_id, i.issue_text, i.department, i.urgency, i.status, i.created_at,
            COUNT(r.response_id) as response_count
        FROM issues i
        LEFT JOIN issue_responses r ON i.issue_id = r.issue_id
        WHERE i.user_id = %s
        GROUP BY i.issue_id
        ORDER BY i.created_at DESC
        """
        issues = execute_query(query, (user['user_id'],), fetch=True)

        if not issues:
            st.info("You haven't submitted any issues yet.")
        else:
            df = pd.DataFrame(issues)
            df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime("%d %b %Y %H:%M")
            df = df.rename(columns={
                'issue_text': 'Description',
                'department': 'Dept',
                'urgency': 'Urgency',
                'status': 'Status',
                'created_at': 'Submitted',
                'response_count': 'Replies'
            })

            st.dataframe(
                df[['issue_id', 'Description', 'Dept', 'Urgency', 'Status', 'Replies', 'Submitted']],
                column_config={
                    "issue_id": st.column_config.NumberColumn("ID", width="small"),
                    "Description": st.column_config.TextColumn("Description", width="large"),
                },
                hide_index=True,
                use_container_width=True
            )

            selected_id = st.selectbox("View details of issue #", options=df['issue_id'].tolist(), index=None)
            if selected_id:
                details_query = "SELECT * FROM issues WHERE issue_id = %s"
                detail = execute_query(details_query, (selected_id,), fetch=True)
                if detail:
                    d = detail[0]
                    st.markdown(f"**Issue #{d['issue_id']}** — {d['created_at'].strftime('%d %b %Y %H:%M')}")
                    st.write(d['issue_text'])
                    st.caption(f"Dept: {d['department']} | Urgency: {d['urgency']} | Status: {d['status']}")

                    resp_query = """
                    SELECT r.response_text, r.response_date, u.name as officer_name
                    FROM issue_responses r
                    JOIN users u ON r.officer_id = u.user_id
                    WHERE r.issue_id = %s
                    ORDER BY r.response_date
                    """
                    responses = execute_query(resp_query, (selected_id,), fetch=True)
                    if responses:
                        st.markdown("**Officer Responses**")
                        for r in responses:
                            st.markdown(f"**{r['officer_name']}** ({r['response_date'].strftime('%d %b %Y %H:%M')})")
                            st.write(r['response_text'])
                            st.markdown("---")
                    else:
                        st.info("No responses yet.")

    # ── Tab 3: Policy Explainer ──
    with tab3:
        st.subheader("Government Schemes & Policies")
        policies = load_policies()

        if policies.empty:
            st.warning("No policies loaded yet.")
        else:
            policy_names = ["Select a policy..."] + policies['policy_name'].tolist()
            selected = st.selectbox("Choose a policy / scheme", policy_names)

            if selected != "Select a policy...":
                pol = policies[policies['policy_name'] == selected].iloc[0]
                st.markdown(f"### {pol['policy_name']}")
                st.write("**Summary**")
                st.info(pol.get('summary', 'No summary available'))
                st.write("**Eligibility**")
                st.write(pol.get('eligibility', 'Not specified'))
                st.write("**Required Documents**")
                st.write(pol.get('required_documents', 'Not specified'))

    # ── Tab 4: Anonymous Feedback ──
    with tab4:
        st.subheader("Anonymous Feedback / Suggestions")
        feedback_text = st.text_area("Your feedback (will be stored anonymously)", height=140)

        if st.button("Submit Feedback", type="primary"):
            if not feedback_text.strip():
                st.error("Please write something before submitting.")
            else:
                # Very basic theme detection (can improve later)
                text_lower = feedback_text.lower()
                theme = "Other"
                if any(w in text_lower for w in ["road", "pothole", "street"]):
                    theme = "Roads & Infrastructure"
                elif any(w in text_lower for w in ["water", "supply", "tap"]):
                    theme = "Water Supply"
                elif any(w in text_lower for w in ["power", "electricity", "bill"]):
                    theme = "Electricity"

                query = """
                INSERT INTO anonymous_feedback (feedback_text, detected_theme)
                VALUES (%s, %s)
                """
                execute_query(query, (feedback_text, theme), commit=True)
                st.success("Thank you! Your feedback has been submitted anonymously.")

if __name__ == "__main__":
    show_citizen_dashboard()