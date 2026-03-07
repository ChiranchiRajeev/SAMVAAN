# analytics.py - CORRECTED & IMPROVED VERSION
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go

from db import execute_query
import config

# ────────────────────────────────────────────────
# Helper: Fetch all issues as DataFrame
# ────────────────────────────────────────────────
def get_issues_df() -> pd.DataFrame:
    query = """
    SELECT 
        issue_id, user_id, issue_text, category, urgency, emotion_score,
        department, status, created_at
    FROM issues
    ORDER BY created_at DESC
    """
    rows = execute_query(query, fetch=True)
    if not rows:
        return pd.DataFrame()
    
    df = pd.DataFrame(rows)
    df['created_at'] = pd.to_datetime(df['created_at'])
    df['created_date'] = df['created_at'].dt.date
    df['created_month'] = df['created_at'].dt.to_period('M')
    df['created_week'] = df['created_at'].dt.to_period('W')
    return df


# ────────────────────────────────────────────────
# 1. Basic Counts & Metrics
# ────────────────────────────────────────────────
def get_issue_counts_by_department():
    df = get_issues_df()
    if df.empty:
        return pd.DataFrame(columns=['department', 'count'])
    return df['department'].value_counts().reset_index(name='count')


def get_issues_by_status():
    df = get_issues_df()
    if df.empty:
        return pd.DataFrame(columns=['status', 'count'])
    return df['status'].value_counts().reset_index(name='count')


def get_high_urgency_count():
    df = get_issues_df()
    if df.empty:
        return 0
    return len(df[df['urgency'] == 'High'])


def get_total_issues():
    df = get_issues_df()
    return len(df)


def get_average_resolution_time():
    query = """
    SELECT 
        i.issue_id,
        i.created_at AS submitted_at,
        MAX(r.response_date) AS last_response_date
    FROM issues i
    LEFT JOIN issue_responses r ON i.issue_id = r.issue_id
    WHERE i.status IN ('Resolved', 'Closed')
    GROUP BY i.issue_id
    """
    rows = execute_query(query, fetch=True)
    if not rows:
        return None
    
    df = pd.DataFrame(rows)
    df['submitted_at'] = pd.to_datetime(df['submitted_at'])
    df['last_response_date'] = pd.to_datetime(df['last_response_date'])
    df['days_to_resolve'] = (df['last_response_date'] - df['submitted_at']).dt.days
    return round(df['days_to_resolve'].mean(), 1) if not df['days_to_resolve'].isna().all() else None


# ────────────────────────────────────────────────
# 2. Monthly Trends (Plotly figure)
# ────────────────────────────────────────────────
def get_monthly_trends_figure():
    df = get_issues_df()
    if df.empty:
        return go.Figure().update_layout(title="No data yet")
    
    monthly = df.groupby('created_month').size().reset_index(name='count')
    monthly['created_month'] = monthly['created_month'].astype(str)
    
    fig = px.line(
        monthly,
        x='created_month',
        y='count',
        markers=True,
        title="Monthly Issue Submission Trends",
        labels={'created_month': 'Month', 'count': 'Number of Issues'}
    )
    fig.update_layout(
        xaxis_title="Month",
        yaxis_title="Issues Submitted",
        hovermode="x unified"
    )
    return fig


# ────────────────────────────────────────────────
# 3. Silent Disengagement Detection (corrected - group by department instead of district)
# ────────────────────────────────────────────────
def detect_silent_zones(threshold_drop_pct=40):
    """
    Flag departments where issue submissions dropped significantly
    in the last 30 days compared to the previous 30 days.
    Returns list of flagged departments with drop percentage.
    (Changed from 'district' to 'department' since table has no 'district')
    """
    df = get_issues_df()
    if len(df) < 10:
        return []
    
    today = datetime.now().date()
    last_30 = today - timedelta(days=30)
    prev_30_start = last_30 - timedelta(days=30)
    
    recent = df[(df['created_date'] >= last_30) & (df['created_date'] <= today)]
    previous = df[(df['created_date'] >= prev_30_start) & (df['created_date'] < last_30)]
    
    if previous.empty or recent.empty:
        return []
    
    recent_by_dept = recent.groupby('department').size().to_dict()
    prev_by_dept = previous.groupby('department').size().to_dict()
    
    flagged = []
    for dept in set(recent_by_dept.keys()) | set(prev_by_dept.keys()):
        curr = recent_by_dept.get(dept, 0)
        prev = prev_by_dept.get(dept, 0)
        if prev == 0:
            continue
        drop_pct = ((prev - curr) / prev) * 100
        if drop_pct > threshold_drop_pct:
            flagged.append({
                'department': dept or 'Unknown',
                'previous_count': prev,
                'current_count': curr,
                'drop_percentage': round(drop_pct, 1)
            })
    
    return sorted(flagged, key=lambda x: x['drop_percentage'], reverse=True)


# ────────────────────────────────────────────────
# 4. Emotion / Sentiment Distribution (for admin/officer view)
# ────────────────────────────────────────────────
def get_emotion_distribution_figure():
    df = get_issues_df()
    if df.empty:
        return go.Figure().update_layout(title="No emotion data")
    
    fig = px.histogram(
        df,
        x='emotion_score',
        nbins=20,
        title="Distribution of Citizen Emotion Scores",
        labels={'emotion_score': 'Sentiment Polarity (-1 = negative, +1 = positive)'},
        color_discrete_sequence=['#636EFA']
    )
    fig.add_vline(x=0, line_dash="dash", line_color="red", annotation_text="Neutral")
    fig.update_layout(
        xaxis_title="Emotion Score",
        yaxis_title="Number of Issues",
        bargap=0.1
    )
    return fig


# ────────────────────────────────────────────────
# Quick test / CLI mode
# ────────────────────────────────────────────────
if __name__ == "__main__":
    print("Total issues:", get_total_issues())
    print("High urgency issues:", get_high_urgency_count())
    print("Avg resolution time (days):", get_average_resolution_time())
    print("\nSilent zones:", detect_silent_zones())
    print("\nIssues by department:\n", get_issue_counts_by_department())