"""SQLite Database Layer for SAHAYAK-AI Personnel & Welfare Persistence.

Manages 3 tables:
1. personnel_records (Pseudonymized HRMS + latest risk scores & top drivers)
2. self_assessments (Voluntary PSS-10 check-in submissions)
3. intervention_logs (Welfare Officer triage and intervention tracking)
"""

import os
import sqlite3
from typing import Any, Dict, List, Optional
import pandas as pd

DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "welfare.db")


def get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Create and return a SQLite database connection with row factory."""
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """Initialize database tables with the required schema."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS personnel_records (
        pseudo_id TEXT PRIMARY KEY,
        company TEXT NOT NULL,
        posting_zone TEXT NOT NULL,
        weekly_duty_hours REAL NOT NULL,
        days_since_last_leave INTEGER NOT NULL,
        leave_requests_denied INTEGER NOT NULL,
        hard_posting_months INTEGER NOT NULL,
        night_shift_ratio REAL NOT NULL,
        transfers_3yr INTEGER NOT NULL,
        family_separation_months INTEGER NOT NULL,
        sleep_hours_avg REAL NOT NULL,
        pss10_score INTEGER,
        risk_score REAL NOT NULL,
        risk_tier TEXT NOT NULL,
        top_driver TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS self_assessments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pseudo_id TEXT NOT NULL,
        company TEXT,
        pss10_score INTEGER NOT NULL,
        category TEXT NOT NULL,
        requested_counselor INTEGER NOT NULL DEFAULT 0,
        submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS intervention_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pseudo_id TEXT NOT NULL,
        action_taken TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Pending', 'Outreach Initiated', 'Resolved')),
        notes TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    conn.commit()
    conn.close()


def save_personnel_records(df: pd.DataFrame, db_path: str = DEFAULT_DB_PATH) -> int:
    """Save or replace full personnel DataFrame into personnel_records table."""
    init_db(db_path)
    conn = get_connection(db_path)

    # Standardize column names
    expected_cols = [
        "pseudo_id", "company", "posting_zone", "weekly_duty_hours",
        "days_since_last_leave", "leave_requests_denied", "hard_posting_months",
        "night_shift_ratio", "transfers_3yr", "family_separation_months",
        "sleep_hours_avg", "pss10_score", "risk_score", "risk_tier"
    ]
    df_to_save = df.copy()
    if "top_driver" not in df_to_save.columns:
        df_to_save["top_driver"] = "General Operational Strain"

    cols_present = [c for c in expected_cols if c in df_to_save.columns]
    if "top_driver" in df_to_save.columns and "top_driver" not in cols_present:
        cols_present.append("top_driver")

    # Upsert each record
    cursor = conn.cursor()
    count = 0
    for _, row in df_to_save.iterrows():
        cursor.execute("""
            INSERT INTO personnel_records (
                pseudo_id, company, posting_zone, weekly_duty_hours,
                days_since_last_leave, leave_requests_denied, hard_posting_months,
                night_shift_ratio, transfers_3yr, family_separation_months,
                sleep_hours_avg, pss10_score, risk_score, risk_tier, top_driver, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(pseudo_id) DO UPDATE SET
                company=excluded.company,
                posting_zone=excluded.posting_zone,
                weekly_duty_hours=excluded.weekly_duty_hours,
                days_since_last_leave=excluded.days_since_last_leave,
                leave_requests_denied=excluded.leave_requests_denied,
                hard_posting_months=excluded.hard_posting_months,
                night_shift_ratio=excluded.night_shift_ratio,
                transfers_3yr=excluded.transfers_3yr,
                family_separation_months=excluded.family_separation_months,
                sleep_hours_avg=excluded.sleep_hours_avg,
                pss10_score=excluded.pss10_score,
                risk_score=excluded.risk_score,
                risk_tier=excluded.risk_tier,
                top_driver=excluded.top_driver,
                updated_at=CURRENT_TIMESTAMP
        """, (
            str(row["pseudo_id"]),
            str(row.get("company", "Alpha Coy")),
            str(row.get("posting_zone", "Peace")),
            float(row.get("weekly_duty_hours", 48.0)),
            int(row.get("days_since_last_leave", 30)),
            int(row.get("leave_requests_denied", 0)),
            int(row.get("hard_posting_months", 0)),
            float(row.get("night_shift_ratio", 0.2)),
            int(row.get("transfers_3yr", 1)),
            int(row.get("family_separation_months", 3)),
            float(row.get("sleep_hours_avg", 6.5)),
            int(row["pss10_score"]) if pd.notna(row.get("pss10_score")) else None,
            float(row.get("risk_score", 20.0)),
            str(row.get("risk_tier", "Low")),
            str(row.get("top_driver", "General Operational Strain")),
        ))
        count += 1

    conn.commit()
    conn.close()
    return count


def get_all_personnel(db_path: str = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Retrieve all personnel records as a pandas DataFrame."""
    init_db(db_path)
    conn = get_connection(db_path)
    query = "SELECT * FROM personnel_records ORDER BY risk_score DESC"
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_personnel_by_pseudo_id(pseudo_id: str, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """Retrieve a single personnel record by pseudo_id as a dictionary."""
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM personnel_records WHERE pseudo_id = ?", (pseudo_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None


def log_self_assessment(
    pseudo_id: str,
    company: str,
    pss10_score: int,
    category: str,
    requested_counselor: bool = False,
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """Record a voluntary PSS-10 self-assessment submission."""
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO self_assessments (pseudo_id, company, pss10_score, category, requested_counselor, submitted_at)
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, (pseudo_id, company, int(pss10_score), category, 1 if requested_counselor else 0))
    inserted_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return inserted_id


def log_intervention(
    pseudo_id: str,
    action_taken: str,
    status: str = "Outreach Initiated",
    notes: str = "",
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """Record or update a Welfare Officer intervention."""
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO intervention_logs (pseudo_id, action_taken, status, notes, updated_at)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, (pseudo_id, action_taken, status, notes))
    inserted_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return inserted_id


def get_intervention_logs(pseudo_id: Optional[str] = None, db_path: str = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Retrieve intervention logs, optionally filtered by pseudo_id."""
    init_db(db_path)
    conn = get_connection(db_path)
    if pseudo_id:
        query = "SELECT * FROM intervention_logs WHERE pseudo_id = ? ORDER BY updated_at DESC"
        df = pd.read_sql_query(query, conn, params=(pseudo_id,))
    else:
        query = "SELECT * FROM intervention_logs ORDER BY updated_at DESC"
        df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_self_assessments(pseudo_id: Optional[str] = None, db_path: str = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Retrieve self assessments, optionally filtered by pseudo_id."""
    init_db(db_path)
    conn = get_connection(db_path)
    if pseudo_id:
        query = "SELECT * FROM self_assessments WHERE pseudo_id = ? ORDER BY submitted_at DESC"
        df = pd.read_sql_query(query, conn, params=(pseudo_id,))
    else:
        query = "SELECT * FROM self_assessments ORDER BY submitted_at DESC"
        df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def update_personnel_assessment(
    pseudo_id: str,
    pss10_score: int,
    risk_score: float,
    risk_tier: str,
    top_driver: str,
    sleep_hours_avg: Optional[float] = None,
    company: Optional[str] = None,
    db_path: str = DEFAULT_DB_PATH,
) -> None:
    """Update personnel record with new PSS-10 score and re-scored risk metrics."""
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()

    existing = get_personnel_by_pseudo_id(pseudo_id, db_path)
    if existing:
        updates = ["pss10_score = ?", "risk_score = ?", "risk_tier = ?", "top_driver = ?", "updated_at = CURRENT_TIMESTAMP"]
        params = [int(pss10_score), float(risk_score), risk_tier, top_driver]
        if sleep_hours_avg is not None:
            updates.append("sleep_hours_avg = ?")
            params.append(float(sleep_hours_avg))
        if company:
            updates.append("company = ?")
            params.append(company)
        params.append(pseudo_id)
        cursor.execute(f"UPDATE personnel_records SET {', '.join(updates)} WHERE pseudo_id = ?", params)
    else:
        # Create a new default record if it doesn't exist yet
        comp = company or "Alpha Coy"
        sleep = sleep_hours_avg if sleep_hours_avg is not None else 6.5
        cursor.execute("""
            INSERT INTO personnel_records (
                pseudo_id, company, posting_zone, weekly_duty_hours,
                days_since_last_leave, leave_requests_denied, hard_posting_months,
                night_shift_ratio, transfers_3yr, family_separation_months,
                sleep_hours_avg, pss10_score, risk_score, risk_tier, top_driver, updated_at
            ) VALUES (?, ?, 'Peace', 48.0, 30, 0, 0, 0.2, 1, 2, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (pseudo_id, comp, sleep, int(pss10_score), float(risk_score), risk_tier, top_driver))

    conn.commit()
    conn.close()


def get_counselor_requests(db_path: str = DEFAULT_DB_PATH) -> set:
    """Get set of pseudo_ids that requested counselor callback via self-assessments."""
    init_db(db_path)
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT pseudo_id FROM self_assessments WHERE requested_counselor = 1")
    result = {row["pseudo_id"] for row in cursor.fetchall()}
    conn.close()
    return result
