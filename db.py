# db.py
import os
import mysql.connector
from mysql.connector import Error
from datetime import datetime
import config   # still using it for paths, thresholds, etc. (not DB creds)

# ────────────────────────────────────────────────
# Database connection – environment variables preferred
# ────────────────────────────────────────────────
def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host=os.getenv("MYSQL_HOST", "127.0.0.1"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user=os.getenv("MYSQL_USER", "root"),
            password=os.getenv("MYSQL_PASSWORD", "Rajeevsonu@2005"),
            database=os.getenv("MYSQL_DATABASE", "samvaan_db"),
            # ssl_disabled=True   # ← uncomment only if your local MySQL really needs it
            # raise_on_warnings=True,
        )
        print("MySQL connection established successfully")
        return conn
    except Error as e:
        print(f"Failed to connect to MySQL: {e}")
        print("Check: MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE env vars")
        raise


# For one-time cleanup (optional – call manually if needed)
def close_db_connection(conn):
    if conn and conn.is_connected():
        conn.close()
        print("MySQL connection closed")


# ────────────────────────────────────────────────
# Create database + all tables (idempotent = safe to run many times)
# ────────────────────────────────────────────────
def create_database_and_tables():
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Create database if it doesn't exist
        db_name = os.getenv("MYSQL_DATABASE", "samvaan_db")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
        cursor.execute(f"USE {db_name}")

        # users
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(150) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            role ENUM('citizen', 'officer', 'admin') NOT NULL DEFAULT 'citizen',
            department VARCHAR(100) DEFAULT NULL,
            district VARCHAR(100) DEFAULT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # departments
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS departments (
            dept_id INT AUTO_INCREMENT PRIMARY KEY,
            dept_name VARCHAR(100) UNIQUE NOT NULL,
            district VARCHAR(100) NOT NULL
        )
        """)

        # issues
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS issues (
            issue_id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            issue_text TEXT NOT NULL,
            category VARCHAR(100) DEFAULT 'Uncategorized',
            urgency ENUM('Low', 'Medium', 'High') DEFAULT 'Medium',
            emotion_score FLOAT DEFAULT 0.0,
            department VARCHAR(100) DEFAULT 'General',
            status ENUM('Open', 'Under Review', 'In Progress', 'Resolved', 'Rejected', 'Closed') 
                   DEFAULT 'Open',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
        )
        """)

        # issue_responses
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS issue_responses (
            response_id INT AUTO_INCREMENT PRIMARY KEY,
            issue_id INT NOT NULL,
            officer_id INT NOT NULL,
            response_text TEXT NOT NULL,
            response_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (issue_id) REFERENCES issues(issue_id) ON DELETE CASCADE,
            FOREIGN KEY (officer_id) REFERENCES users(user_id) ON DELETE CASCADE
        )
        """)

        # policies
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS policies (
            policy_id INT AUTO_INCREMENT PRIMARY KEY,
            policy_name VARCHAR(200) NOT NULL,
            policy_text TEXT NOT NULL,
            summary TEXT,
            eligibility TEXT,
            required_documents TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # anonymous_feedback
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS anonymous_feedback (
            feedback_id INT AUTO_INCREMENT PRIMARY KEY,
            feedback_text TEXT NOT NULL,
            detected_theme VARCHAR(150) DEFAULT 'Other',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)

        conn.commit()
        print(f"Database '{db_name}' and all tables created/verified successfully.")

    except Error as e:
        print(f"Error during schema creation: {e}")
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


# ────────────────────────────────────────────────
# Safe query helpers (parameterized = SQL injection protected)
# ────────────────────────────────────────────────
def execute_query(query, params=None, fetch=False, commit=False, many=False):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        if many:
            cursor.executemany(query, params)
        else:
            cursor.execute(query, params or ())

        if commit:
            conn.commit()

        if fetch:
            return cursor.fetchall() if cursor.with_rows else []
        elif commit and "INSERT" in query.upper():
            return cursor.lastrowid
        return None

    except Error as e:
        print(f"Query error: {e}\nQuery: {query}\nParams: {params}")
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


# Common quick helpers
def get_user_by_email(email):
    rows = execute_query(
        "SELECT * FROM users WHERE email = %s LIMIT 1",
        (email,), fetch=True
    )
    return rows[0] if rows else None


def get_user_by_id(user_id):
    rows = execute_query(
        "SELECT * FROM users WHERE user_id = %s LIMIT 1",
        (user_id,), fetch=True
    )
    return rows[0] if rows else None


def create_user(name, email, password_hash, role='citizen', department=None, district=None):
    query = """
    INSERT INTO users (name, email, password_hash, role, department, district)
    VALUES (%s, %s, %s, %s, %s, %s)
    """
    return execute_query(query,
                        (name, email, password_hash, role, department, district),
                        commit=True)


# Run schema creation when file is executed directly (for setup)
if __name__ == "__main__":
    print("Creating/verifying SAMVAAN database schema...")
    create_database_and_tables()