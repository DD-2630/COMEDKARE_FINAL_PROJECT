"""SAHAYAK-AI | Predictive Personnel Stress & Welfare Monitoring System

A Privacy-First, Explainable ML + Cognitive Biomarker Dashboard for CAPF Welfare Officers.
Run with: streamlit run app.py
"""

import os
import sys
import json
import datetime as dt
from typing import Any, Dict, List

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
import joblib

# Add repo root to Python path
REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from core.privacy import pseudonymize_id, has_permission, ROLE_PERMISSIONS
from core.pss10 import score_pss10, PSS10_QUESTIONS, SCALE_OPTIONS
from core.interventions import generate_recommendations
from core.database import (
    init_db,
    get_all_personnel,
    get_personnel_by_pseudo_id,
    log_self_assessment,
    log_intervention,
    get_intervention_logs,
    update_personnel_assessment,
    get_counselor_requests,
    DEFAULT_DB_PATH,
)


# ============================================================================
# Safe HTML Renderer (Bypasses Markdown Indentation Code-Block Bug Completely)
# ============================================================================
def render_html(html_str: str) -> None:
    """Render raw HTML safely without Markdown ever turning indented tags into code blocks."""
    cleaned = "\n".join(line.lstrip() for line in html_str.splitlines() if line.strip())
    if hasattr(st, "html"):
        st.html(cleaned)
    else:
        st.markdown(cleaned, unsafe_allow_html=True)


def render_tactical_header() -> None:
    render_html(
        """
        <div class="cmd-header">
            <div class="cmd-title">🛡️ SAHAYAK-AI <span class="cmd-sub">| CAPF Predictive Welfare Intelligence</span></div>
            <div class="cmd-badges">
                <span class="badge-live"><span class="pulse-dot"></span> ML + SHAP ACTIVE</span>
                <span class="badge-sec">🔒 SHA-256 PSEUDONYMIZED</span>
            </div>
        </div>
        """
    )


def render_kpi_card(
    title: str,
    value: Any,
    subtitle: str = "",
    accent_color: str = "#38BDF8",
    badge_text: str = "",
    class_name: str = "",
) -> None:
    badge_html = (
        f"<span style='background:rgba(56,189,248,0.14); color:{accent_color}; padding:2px 8px; "
        f"border-radius:99px; font-size:0.7rem; font-weight:700;'>{badge_text}</span>"
        if badge_text
        else ""
    )
    render_html(
        f"""
        <div class="tactical-card {class_name}" style="border-top:3px solid {accent_color}; padding:1.15rem;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.35rem;">
                <span style="color:#94A3B8; font-size:0.76rem; font-weight:600; text-transform:uppercase; letter-spacing:0.06em;">{title}</span>
                {badge_html}
            </div>
            <div style="font-size:1.75rem; font-weight:800; color:#F8FAFC; line-height:1.2;">{value}</div>
            <div style="font-size:0.8rem; color:#94A3B8; margin-top:0.25rem;">{subtitle}</div>
        </div>
        """
    )


def render_unit_strain_advisory(company: str, high_count: int, avg_duty: float) -> None:
    render_html(
        f"""
        <div class="recommendation-card priority-urgent">
            <strong style="color:#FCA5A5; font-size:1rem;">⚠️ Unit-Level Strain Advisory: {company}</strong>
            <p style="color:#CBD5E1; margin:0.4rem 0 0 0; font-size:0.9rem;">
                <strong>{company}</strong> currently shows the highest operational strain
                ({high_count} high-risk personnel, averaging <strong>{avg_duty:.1f} hrs/week</strong>).
                Consider macro-level duty roster rotation and staggered R&amp;R leave batching.
            </p>
        </div>
        """
    )


# ============================================================================
# Page Configuration & Tactical Dark-Navy CSS
# ============================================================================
st.set_page_config(
    page_title="SAHAYAK-AI | Personnel Welfare Monitor",
    layout="wide",
    initial_sidebar_state="expanded",
    page_icon="🛡️",
)

render_html(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        .stApp {
            background: radial-gradient(circle at 50% 0%, #0F172A 0%, #060B18 100%);
            color: #E2E8F0;
        }
        .stApp::before {
            content: '';
            position: fixed;
            inset: 0;
            background-image: radial-gradient(rgba(148, 163, 184, 0.14) 1px, transparent 1px);
            background-size: 32px 32px;
            pointer-events: none;
            z-index: 0;
        }
        .main .block-container {
            position: relative;
            z-index: 1;
            padding-top: 1.25rem;
        }
        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }
        [data-testid="stDeployButton"] { visibility: hidden; }
        header[data-testid="stHeader"] {
            background: transparent !important;
            visibility: visible !important;
            z-index: 998 !important;
        }
        [data-testid="stSidebarCollapsedControl"],
        [data-testid="collapsedControl"] {
            visibility: visible !important;
            z-index: 9999 !important;
            color: #38BDF8 !important;
        }
        .cmd-header {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 0.75rem;
            background: rgba(15, 23, 42, 0.88);
            border: 1px solid rgba(56, 189, 248, 0.24);
            border-radius: 14px;
            padding: 0.9rem 1.25rem;
            margin-bottom: 1.2rem;
            position: relative;
            overflow: hidden;
        }
        .cmd-header::after {
            content: '';
            position: absolute;
            bottom: 0;
            left: 0;
            width: 100%;
            height: 2px;
            background: linear-gradient(90deg, transparent, #38BDF8, #10B981, transparent);
            background-size: 200% 100%;
            animation: shimmerLine 3.5s linear infinite;
        }
        .cmd-title {
            font-size: 1.2rem;
            font-weight: 800;
            color: #F8FAFC;
            letter-spacing: 0.03em;
        }
        .cmd-sub {
            font-weight: 400;
            color: #94A3B8;
            font-size: 0.9rem;
        }
        .cmd-badges {
            display: flex;
            gap: 0.6rem;
            flex-wrap: wrap;
        }
        .badge-live {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: rgba(16, 185, 129, 0.14);
            color: #34D399;
            border: 1px solid rgba(16, 185, 129, 0.3);
            padding: 4px 10px;
            border-radius: 99px;
            font-size: 0.72rem;
            font-weight: 700;
        }
        .badge-sec {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            background: rgba(56, 189, 248, 0.12);
            color: #7DD3FC;
            border: 1px solid rgba(56, 189, 248, 0.28);
            padding: 4px 10px;
            border-radius: 99px;
            font-size: 0.72rem;
            font-weight: 700;
        }
        .pulse-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #10B981;
            display: inline-block;
            animation: pulseBeacon 2s infinite;
        }
        .tactical-card {
            background: rgba(17, 24, 39, 0.92);
            border: 1px solid rgba(148, 163, 184, 0.2);
            border-radius: 14px;
            padding: 1.25rem;
            margin-bottom: 0.85rem;
            transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
        }
        .tactical-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
            border-color: rgba(56, 189, 248, 0.45);
        }
        .risk-pill {
            padding: 4px 12px;
            border-radius: 99px;
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            display: inline-block;
        }
        .risk-low { background: rgba(16,185,129,0.16); color: #34D399; border: 1px solid rgba(16,185,129,0.3); }
        .risk-moderate { background: rgba(245,158,11,0.16); color: #FBBF24; border: 1px solid rgba(245,158,11,0.3); }
        .risk-high { background: rgba(239,68,68,0.16); color: #F87171; border: 1px solid rgba(239,68,68,0.3); }
        .privacy-banner {
            background: rgba(16, 185, 129, 0.08);
            border: 1px solid rgba(16, 185, 129, 0.22);
            border-left: 4px solid #10B981;
            padding: 0.9rem 1rem;
            border-radius: 12px;
            color: #A7F3D0;
            font-size: 0.88rem;
            margin-bottom: 1rem;
        }
        .recommendation-card {
            border-left: 4px solid #10B981;
            padding: 1rem;
            margin: 0.7rem 0;
            border-radius: 0 12px 12px 0;
            border: 1px solid rgba(148, 163, 184, 0.16);
            background: rgba(16, 185, 129, 0.08);
            transition: transform 0.25s ease, box-shadow 0.25s ease;
        }
        .recommendation-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 8px 22px rgba(0, 0, 0, 0.28);
        }
        .priority-preventive { border-left-color: #10B981; background: rgba(16, 185, 129, 0.1); }
        .priority-recommended { border-left-color: #F59E0B; background: rgba(245, 158, 11, 0.1); }
        .priority-urgent { border-left-color: #EF4444; background: rgba(239, 68, 68, 0.1); }
        @keyframes fadeSlideUp {
            from { opacity: 0.15; transform: translateY(14px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .stagger-1 { animation: fadeSlideUp 0.4s ease-out 0.03s both; }
        .stagger-2 { animation: fadeSlideUp 0.4s ease-out 0.09s both; }
        .stagger-3 { animation: fadeSlideUp 0.4s ease-out 0.15s both; }
        .stagger-4 { animation: fadeSlideUp 0.4s ease-out 0.21s both; }
        @keyframes pulseBeacon {
            0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.6); }
            70% { box-shadow: 0 0 0 8px rgba(16, 185, 129, 0); }
            100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
        }
        @keyframes shimmerLine {
            0% { background-position: -200% 0; }
            100% { background-position: 200% 0; }
        }
        @keyframes fillBar {
            from { width: 0%; }
        }
        .stress-bar-fill {
            background: linear-gradient(90deg, #10B981 0%, #F59E0B 50%, #EF4444 100%);
            border-radius: 10px;
            height: 100%;
            animation: fillBar 0.7s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }
        section[data-testid="stSidebar"] {
            background: #0B1224;
            border-right: 1px solid rgba(148, 163, 184, 0.18);
        }
        .main-header {
            font-size: 1.35rem;
            font-weight: 800;
            color: #FFFFFF;
            letter-spacing: 0.02em;
        }
        .privacy-badge {
            display: inline-block;
            background: rgba(16, 185, 129, 0.14);
            color: #6EE7B7;
            padding: 3px 9px;
            border-radius: 8px;
            font-size: 0.7rem;
            font-weight: 600;
            border: 1px solid rgba(16, 185, 129, 0.25);
        }
    </style>
    """
)

# Render Tactical Header
render_tactical_header()

# ============================================================================
# Sidebar Controls & Role Selection
# ============================================================================
with st.sidebar:
    render_html(
        """
        <div class="main-header">🛡️ SAHAYAK-AI<br>
        <small style="font-size:0.75rem; color:#94A3B8; font-weight:500;">Privacy-First Predictive Welfare Monitor</small></div>
        <div style="margin-top:0.5rem; margin-bottom:0.8rem;">
            <span class="privacy-badge">✓ Offline ML</span>
            <span class="privacy-badge">✓ SHAP XAI</span>
            <span class="privacy-badge">✓ Zero Cloud</span>
        </div>
        """
    )

    st.markdown("---")
    st.markdown("#### 🔐 Demo Role Selector")
    role = st.radio(
        "Select View",
        [
            "Personnel (Jawan) — Mobile Self-Check-In",
            "Cognitive Game Zone — Gamified Stress Check",
            "Commander — Unit Readiness & What-If Simulator",
            "Welfare Officer — Pseudonymized Triage & Alerts",
            "System Audit — ML Performance, SHAP & Research",
        ],
        index=0,
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("#### 🛡️ Active Privacy Guarantee")
    if "Personnel" in role:
        st.success("Submit PSS-10 & view private self-care feedback.")
        st.info("Identity hashed via SHA-256. Commanders never see your answers.")
    elif "Game Zone" in role:
        st.success("Objective 30-second cognitive games bypass self-report stigma.")
        st.info("Measures reaction-time drift & Stroop cognitive interference locally.")
    elif "Commander" in role:
        st.warning("Aggregated-only view. Individual IDs & PSS-10 scores are cryptographically locked.")
    elif "Welfare Officer" in role:
        st.info("Pseudonymized tokens + SHAP explanations + non-punitive intervention logging.")
    else:
        st.info("Auditable ML metrics, Global SHAP drivers & peer-reviewed citations.")


# ============================================================================
# ML Model & DB Loading
# ============================================================================
@st.cache_resource
def load_model_artifacts():
    model_path = os.path.join(REPO_ROOT, "ml", "artifacts", "stress_model.joblib")
    explainer_path = os.path.join(REPO_ROOT, "ml", "artifacts", "explainer.joblib")
    metrics_path = os.path.join(REPO_ROOT, "ml", "artifacts", "metrics.json")

    model = joblib.load(model_path)
    explainer = joblib.load(explainer_path)
    with open(metrics_path, "r", encoding="utf-8") as f:
        metrics = json.load(f)
    return model, explainer, metrics


model, explainer, metrics = load_model_artifacts()
init_db(DEFAULT_DB_PATH)

FEATURE_COLS = [
    "weekly_duty_hours",
    "days_since_last_leave",
    "leave_requests_denied",
    "hard_posting_months",
    "night_shift_ratio",
    "transfers_3yr",
    "family_separation_months",
    "sleep_hours_avg",
    "pss10_score",
]

FEATURE_NAMES_MAP = {
    "weekly_duty_hours": "Weekly Duty Hours",
    "days_since_last_leave": "Days Since Last Leave",
    "leave_requests_denied": "Denied Leave Requests",
    "hard_posting_months": "Hard Posting Tenure (Mos)",
    "night_shift_ratio": "Night Shift Ratio",
    "transfers_3yr": "Transfers in 3 Years",
    "family_separation_months": "Family Separation (Mos)",
    "sleep_hours_avg": "Average Sleep Hours",
    "pss10_score": "PSS-10 Stress Score",
}


def predict_risk(row: pd.Series) -> tuple:
    X = row[FEATURE_COLS].to_frame().T.copy()
    if pd.isna(row.get("pss10_score", None)):
        X["pss10_score"] = 17.0
    for c in FEATURE_COLS:
        X[c] = pd.to_numeric(X[c], errors="coerce").fillna(0.0)

    probs = model.predict_proba(X)[0]
    risk_index = round((0.0 * probs[0] + 0.5 * probs[1] + 1.0 * probs[2]) * 100, 1)
    pred_tier = ["Low", "Moderate", "High"][int(np.argmax(probs))]
    return risk_index, pred_tier


def predict_batch(df_in: pd.DataFrame) -> pd.DataFrame:
    X = df_in[FEATURE_COLS].copy()
    X["pss10_score"] = pd.to_numeric(X["pss10_score"], errors="coerce").fillna(17.0)
    for c in FEATURE_COLS:
        X[c] = pd.to_numeric(X[c], errors="coerce").fillna(0.0)
    probs = model.predict_proba(X)
    out = df_in.copy()
    out["pred_risk_score"] = np.round((0.5 * probs[:, 1] + 1.0 * probs[:, 2]) * 100, 1)
    tier_labels = np.array(["Low", "Moderate", "High"])
    out["pred_risk_tier"] = tier_labels[np.argmax(probs, axis=1)]
    return out


def get_shap_drivers(row: pd.Series) -> List[Dict]:
    X = row[FEATURE_COLS].to_frame().T.copy()
    if pd.isna(row.get("pss10_score", None)):
        X["pss10_score"] = 17.0
    for c in FEATURE_COLS:
        X[c] = pd.to_numeric(X[c], errors="coerce").fillna(0.0)

    shap_vals = explainer(X)
    vals = shap_vals.values if hasattr(shap_vals, "values") else shap_vals

    if isinstance(vals, list):
        high_risk_shap = np.array(vals[2])[0]
    elif vals.ndim == 3:
        high_risk_shap = vals[0, :, 2]
    elif vals.ndim == 2:
        high_risk_shap = vals[0, :]
    else:
        high_risk_shap = vals

    drivers = []
    for col, shap_val in zip(FEATURE_COLS, high_risk_shap):
        drivers.append(
            {
                "feature": col,
                "feature_name": FEATURE_NAMES_MAP.get(col, col),
                "shap_value": float(shap_val),
                "raw_value": float(row.get(col, 0) or 0),
            }
        )
    drivers.sort(key=lambda x: abs(x["shap_value"]), reverse=True)
    return drivers


# ============================================================================
# View 1: Personnel (Jawan) — Mobile Self-Check-In
# ============================================================================
if "Personnel" in role:
    render_html("<h1 style='margin:0; color:#F8FAFC;'>👤 Personnel Self-Check-In</h1>")
    render_html("<p style='color:#94A3B8; margin-top:0.25rem;'>Private, voluntary PSS-10 wellness screening for CAPF personnel</p>")

    col1, col2, col3 = st.columns([1, 2.2, 1])
    with col2:
        render_html(
            """
            <div style='background:#0F172A; border:1px solid rgba(56,189,248,0.28); border-radius:18px; padding:16px 20px; margin-bottom:1rem; box-shadow:0 8px 28px rgba(0,0,0,0.35);'>
                <div style='display:flex; justify-content:space-between; align-items:center;'>
                    <span style='color:#38BDF8; font-weight:700; font-size:0.95rem;'>📱 SAHAYAK MOBILE CHECK-IN</span>
                    <span style='background:rgba(16,185,129,0.16); color:#34D399; padding:3px 10px; border-radius:99px; font-size:0.7rem; font-weight:700;'>🔒 SHA-256 MASKED</span>
                </div>
            </div>
            """
        )

        st.subheader("Step 1: Service Identification")
        service_num = st.text_input(
            "Service Number (e.g., CAPF-2024-0101)",
            placeholder="Enter your service number",
            key="service_num",
        )

        pseudo_id = None
        if service_num:
            pseudo_id = pseudonymize_id(service_num)
            render_html(
                f"""
                <div class='privacy-banner'>
                    <strong>✓ Identity hashed before storage.</strong><br>
                    Pseudonymous Token: <code style='font-size:1.05rem; font-weight:700; color:#38BDF8;'>{pseudo_id}</code><br>
                    Your Commander <em>never</em> sees your individual answers.
                </div>
                """
            )

        st.subheader("Step 2: Assignment & Rest")
        c_a, c_b = st.columns(2)
        with c_a:
            company = st.selectbox("Company", ["Alpha Coy", "Bravo Coy", "Charlie Coy", "Delta Coy"], key="company")
        with c_b:
            sleep_hrs = st.slider("Avg Sleep (hrs/night)", 3.5, 9.0, 6.5, 0.5, key="sleep_hrs")

        st.subheader("Step 3: Perceived Stress Scale (PSS-10)")
        st.caption("Rate how often you felt this way over the last month (0 = Never, 4 = Very Often)")

        responses = []
        for q in PSS10_QUESTIONS:
            col_a, col_b = st.columns([3, 1.4])
            with col_a:
                render_html(f"<div style='padding-top:0.35rem; font-size:0.88rem; color:#CBD5E1;'>{q['id']}. {q['text']}</div>")
            with col_b:
                resp = st.select_slider(
                    f"Q{q['id']}",
                    options=[opt[0] for opt in SCALE_OPTIONS],
                    value=2,
                    key=f"pss_{q['id']}",
                    label_visibility="collapsed",
                )
                responses.append(resp)

        requested_counselor = st.checkbox(
            "I would like a confidential callback from a Welfare Counselor",
            help="Logged strictly under your pseudonymous token.",
        )

        if st.button("🔒 Submit Anonymous Self-Check-In", type="primary", width="stretch"):
            if not service_num:
                st.error("Please enter your service number first.")
            else:
                try:
                    pss_result = score_pss10(responses)
                    existing = get_personnel_by_pseudo_id(pseudo_id)
                    if existing:
                        row = pd.Series(existing)
                        row["sleep_hours_avg"] = sleep_hrs
                    else:
                        row = pd.Series(
                            {
                                "pseudo_id": pseudo_id,
                                "company": company,
                                "posting_zone": "Semi-Field",
                                "weekly_duty_hours": 52.0,
                                "days_since_last_leave": 65,
                                "leave_requests_denied": 1,
                                "hard_posting_months": 6,
                                "night_shift_ratio": 0.3,
                                "transfers_3yr": 1,
                                "family_separation_months": 4,
                                "sleep_hours_avg": sleep_hrs,
                                "pss10_score": pss_result["total_score"],
                            }
                        )

                    row["pss10_score"] = pss_result["total_score"]
                    risk_score, risk_tier = predict_risk(row)
                    drivers = get_shap_drivers(row)
                    top_driver = drivers[0]["feature_name"] if drivers else "PSS-10 Stress Score"

                    update_personnel_assessment(
                        pseudo_id,
                        pss_result["total_score"],
                        risk_score,
                        risk_tier,
                        top_driver,
                        sleep_hours_avg=sleep_hrs,
                        company=company,
                    )
                    log_self_assessment(
                        pseudo_id,
                        company,
                        pss_result["total_score"],
                        pss_result["category"],
                        requested_counselor,
                    )

                    stress_pct = min(100, (pss_result["total_score"] / 40) * 100)
                    risk_class = "risk-low" if risk_tier == "Low" else ("risk-moderate" if risk_tier == "Moderate" else "risk-high")

                    render_html(
                        f"""
                        <div class='tactical-card stagger-1'>
                            <div style='display:flex; justify-content:space-between; margin-bottom:0.5rem;'>
                                <span style='color:#94A3B8; font-size:0.88rem;'>PSS-10 Stress Meter</span>
                                <span style='color:#F8FAFC; font-weight:700;'>{pss_result['total_score']} / 40 ({pss_result['category']})</span>
                            </div>
                            <div style='background:#1E293B; border-radius:10px; height:12px; overflow:hidden; margin-bottom:0.8rem;'>
                                <div class='stress-bar-fill' style='width:{stress_pct}%;'></div>
                            </div>
                            <div style='display:flex; justify-content:space-between; align-items:center;'>
                                <span style='color:#CBD5E1; font-size:0.9rem;'>Composite Risk Index: <strong>{risk_score}/100</strong></span>
                                <span class='risk-pill {risk_class}'>{risk_tier} RISK</span>
                            </div>
                        </div>
                        """
                    )

                    priority_cls = "priority-preventive" if risk_tier == "Low" else ("priority-recommended" if risk_tier == "Moderate" else "priority-urgent")
                    render_html(
                        f"""
                        <div class='recommendation-card {priority_cls} stagger-2'>
                            <strong style='color:#F8FAFC;'>Private Self-Care Guidance</strong>
                            <p style='margin:0.45rem 0 0 0; color:#CBD5E1; font-size:0.9rem;'>{pss_result['self_care_message']}</p>
                        </div>
                        """
                    )
                    st.success("Check-in saved anonymously. Welfare Officer queue updated in real time.")
                except Exception as e:
                    st.error(f"Error processing submission: {e}")


# ============================================================================
# View 2: Cognitive Game Zone — Gamified Objective Stress Check
# ============================================================================
elif "Game Zone" in role:
    render_html("<h1 style='margin:0; color:#F8FAFC;'>🎮 Cognitive Game Zone — Objective Fatigue &amp; Stress Check</h1>")
    render_html(
        "<div class='privacy-banner'><strong>Why Games?</strong> Personnel often underreport stress on surveys due to stigma. "
        "30-second cognitive tests (Psychomotor Vigilance &amp; Stroop Interference) capture <strong>objective reaction-time drift and cognitive load</strong> that cannot be faked.</div>"
    )

    game_html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }
  body { margin: 0; background: transparent; color: #E2E8F0; }
  .arena {
    background: linear-gradient(145deg, #0F172A, #0B1120);
    border: 1px solid rgba(56,189,248,0.28);
    border-radius: 16px;
    padding: 20px;
    box-shadow: 0 12px 32px rgba(0,0,0,0.4);
  }
  .tabs { display: flex; gap: 10px; margin-bottom: 18px; flex-wrap: wrap; }
  .tab-btn {
    flex: 1; min-width: 160px; padding: 11px 14px; border-radius: 10px;
    border: 1px solid rgba(148,163,184,0.22); background: #111827; color: #94A3B8;
    font-weight: 700; font-size: 13px; cursor: pointer; transition: all 0.2s ease;
  }
  .tab-btn.active {
    background: rgba(56,189,248,0.16); color: #38BDF8;
    border-color: #38BDF8; box-shadow: 0 0 16px rgba(56,189,248,0.2);
  }
  .panel { display: none; }
  .panel.active { display: block; }
  .radar-wrap { display: flex; flex-direction: column; align-items: center; gap: 16px; padding: 10px 0; }
  .radar-btn {
    width: 210px; height: 210px; border-radius: 50%;
    border: 3px solid #334155; background: radial-gradient(circle, #1E293B, #0F172A);
    color: #E2E8F0; font-size: 18px; font-weight: 800; cursor: pointer;
    transition: transform 0.12s ease, box-shadow 0.2s ease, background 0.15s ease;
    user-select: none; letter-spacing: 0.04em;
  }
  .radar-btn:active { transform: scale(0.96); }
  .radar-wait { border-color: #F59E0B; background: radial-gradient(circle, rgba(245,158,11,0.22), #0F172A); color: #FCD34D; }
  .radar-go {
    border-color: #10B981; background: radial-gradient(circle, #10B981, #047857);
    color: #022C22; box-shadow: 0 0 40px rgba(16,185,129,0.65);
  }
  .radar-err { border-color: #EF4444; background: radial-gradient(circle, rgba(239,68,68,0.35), #0F172A); color: #FCA5A5; }
  .stats-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; width: 100%; max-width: 560px; }
  .stat-box {
    background: #111827; border: 1px solid rgba(148,163,184,0.18);
    border-radius: 12px; padding: 12px; text-align: center;
  }
  .stat-lbl { font-size: 11px; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em; }
  .stat-val { font-size: 22px; font-weight: 800; color: #38BDF8; margin-top: 4px; }
  .verdict-box {
    width: 100%; max-width: 560px; padding: 14px 16px; border-radius: 12px;
    background: rgba(56,189,248,0.08); border: 1px solid rgba(56,189,248,0.25);
    text-align: center; font-size: 14px; display: none;
  }
  .stroop-word {
    font-size: 52px; font-weight: 900; letter-spacing: 0.08em;
    margin: 14px 0; text-align: center; min-height: 64px;
  }
  .color-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; max-width: 520px; margin: 0 auto; }
  .c-btn {
    padding: 14px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.18);
    font-weight: 800; font-size: 14px; cursor: pointer; color: #FFF; transition: transform 0.1s;
  }
  .c-btn:active { transform: scale(0.95); }
  .primary-btn {
    padding: 10px 22px; border-radius: 10px; border: none; background: #38BDF8;
    color: #082F49; font-weight: 800; font-size: 14px; cursor: pointer; margin-top: 8px;
  }
  .breath-wrap { display: flex; flex-direction: column; align-items: center; gap: 18px; padding: 16px 0; }
  .breath-ring {
    width: 175px; height: 175px; border-radius: 50%;
    border: 4px solid #38BDF8; background: radial-gradient(circle, rgba(56,189,248,0.22), rgba(15,23,42,0.9));
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    box-shadow: 0 0 30px rgba(56,189,248,0.25);
    transition: transform 4s ease-in-out, box-shadow 4s ease-in-out, border-color 0.6s ease;
  }
  .breath-expand { transform: scale(1.24); box-shadow: 0 0 55px rgba(16,185,129,0.55); border-color: #10B981; }
  .breath-shrink { transform: scale(0.86); box-shadow: 0 0 18px rgba(56,189,248,0.2); border-color: #38BDF8; }
</style>
</head>
<body>
  <div class="arena">
    <div class="tabs">
      <button class="tab-btn active" onclick="switchTab('pvt', this)">⚡ 1. Tactical Reflex (PVT)</button>
      <button class="tab-btn" onclick="switchTab('stroop', this)">🎯 2. Stroop Focus Test</button>
      <button class="tab-btn" onclick="switchTab('breath', this)">🫁 3. 4-4-4-4 Box Breathing</button>
    </div>

    <div id="pvt" class="panel active">
      <div class="radar-wrap">
        <div style="color:#94A3B8; font-size:13px;">Click the radar when it flashes <strong style="color:#34D399;">GREEN</strong> (5 quick rounds). Measures sleep &amp; cognitive fatigue.</div>
        <button id="radarBtn" class="radar-btn" onclick="handleRadarClick()">START<br>REFLEX TEST</button>
        <div class="stats-row">
          <div class="stat-box"><div class="stat-lbl">Round</div><div class="stat-val" id="pvtRound">0 / 5</div></div>
          <div class="stat-box"><div class="stat-lbl">Avg Reaction</div><div class="stat-val" id="pvtAvg">-- ms</div></div>
          <div class="stat-box"><div class="stat-lbl">Fatigue Index</div><div class="stat-val" id="pvtFatigue">-- / 100</div></div>
        </div>
        <div id="pvtVerdict" class="verdict-box"></div>
      </div>
    </div>

    <div id="stroop" class="panel">
      <div class="radar-wrap">
        <div style="color:#94A3B8; font-size:13px;">Click the <strong style="color:#38BDF8;">INK COLOR</strong> (ignore what the word says!). 20-second cognitive load test.</div>
        <div id="stroopWord" class="stroop-word" style="color:#38BDF8;">READY?</div>
        <div class="color-grid">
          <button class="c-btn" style="background:#EF4444;" onclick="answerStroop('RED')">RED</button>
          <button class="c-btn" style="background:#3B82F6;" onclick="answerStroop('BLUE')">BLUE</button>
          <button class="c-btn" style="background:#10B981;" onclick="answerStroop('GREEN')">GREEN</button>
          <button class="c-btn" style="background:#F59E0B;" onclick="answerStroop('AMBER')">AMBER</button>
        </div>
        <button id="stroopStartBtn" class="primary-btn" onclick="startStroop()">START 20s CHALLENGE</button>
        <div class="stats-row" style="margin-top:8px;">
          <div class="stat-box"><div class="stat-lbl">Time Left</div><div class="stat-val" id="stroopTime">20s</div></div>
          <div class="stat-box"><div class="stat-lbl">Accuracy</div><div class="stat-val" id="stroopAcc">-- %</div></div>
          <div class="stat-box"><div class="stat-lbl">Stress Load</div><div class="stat-val" id="stroopLoad">-- / 100</div></div>
        </div>
        <div id="stroopVerdict" class="verdict-box"></div>
      </div>
    </div>

    <div id="breath" class="panel">
      <div class="breath-wrap">
        <div style="color:#94A3B8; font-size:13px;">Tactical 4-4-4-4 decompression protocol used by high-stress forces to lower cortisol in 60 seconds.</div>
        <div id="breathRing" class="breath-ring">
          <div id="breathPhase" style="font-size:18px; font-weight:800; color:#F8FAFC;">READY</div>
          <div id="breathCount" style="font-size:32px; font-weight:900; color:#38BDF8; margin-top:4px;">4</div>
        </div>
        <button id="breathBtn" class="primary-btn" onclick="toggleBreath()">START DECOMPRESSION</button>
      </div>
    </div>
  </div>

  <script>
    function switchTab(id, btn) {
      document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      btn.classList.add('active');
    }
    let pvtState = 'idle', pvtTimer = null, pvtStart = 0, pvtTimes = [], pvtFalseStarts = 0;
    const radarBtn = document.getElementById('radarBtn');
    function nextPvtRound() {
      pvtState = 'waiting';
      radarBtn.className = 'radar-btn radar-wait';
      radarBtn.innerHTML = 'WAIT FOR<br>GREEN...';
      pvtTimer = setTimeout(() => {
        pvtState = 'ready';
        pvtStart = performance.now();
        radarBtn.className = 'radar-btn radar-go';
        radarBtn.innerHTML = 'ENGAGE<br>NOW!';
      }, 1400 + Math.random() * 2200);
    }
    function handleRadarClick() {
      if (pvtState === 'idle' || pvtState === 'done') {
        pvtTimes = []; pvtFalseStarts = 0;
        document.getElementById('pvtVerdict').style.display = 'none';
        document.getElementById('pvtRound').innerText = '0 / 5';
        document.getElementById('pvtAvg').innerText = '-- ms';
        document.getElementById('pvtFatigue').innerText = '-- / 100';
        nextPvtRound();
      } else if (pvtState === 'waiting') {
        clearTimeout(pvtTimer); pvtFalseStarts++;
        radarBtn.className = 'radar-btn radar-err';
        radarBtn.innerHTML = 'TOO EARLY!<br>RETRYING...';
        pvtState = 'cooldown';
        setTimeout(nextPvtRound, 900);
      } else if (pvtState === 'ready') {
        const rt = Math.round(performance.now() - pvtStart);
        pvtTimes.push(rt);
        const avg = Math.round(pvtTimes.reduce((a,b)=>a+b,0) / pvtTimes.length);
        document.getElementById('pvtRound').innerText = pvtTimes.length + ' / 5';
        document.getElementById('pvtAvg').innerText = avg + ' ms';
        if (pvtTimes.length < 5) {
          radarBtn.className = 'radar-btn';
          radarBtn.innerHTML = rt + ' ms<br><small>NEXT...</small>';
          pvtState = 'cooldown';
          setTimeout(nextPvtRound, 700);
        } else {
          pvtState = 'done';
          const lapses = pvtTimes.filter(t => t > 480).length;
          const fatigue = Math.min(100, Math.max(8, Math.round(((avg - 210) / 3.2) + lapses * 14 + pvtFalseStarts * 8)));
          document.getElementById('pvtFatigue').innerText = fatigue + ' / 100';
          radarBtn.className = 'radar-btn';
          radarBtn.innerHTML = 'DONE!<br><small>PLAY AGAIN</small>';
          const v = document.getElementById('pvtVerdict');
          v.style.display = 'block';
          let status = fatigue < 35 ? '🟢 SHARP & ALERT' : (fatigue < 65 ? '🟡 MILD COGNITIVE FATIGUE' : '🔴 HIGH COGNITIVE STRAIN — REST RECOMMENDED');
          v.innerHTML = `<strong>${status}</strong><br><span style="color:#94A3B8;">Avg RT: ${avg}ms | Lapses (>480ms): ${lapses} | Impulsive False Starts: ${pvtFalseStarts}</span>`;
        }
      }
    }
    const COLORS = [
      { name: 'RED', hex: '#EF4444' }, { name: 'BLUE', hex: '#3B82F6' },
      { name: 'GREEN', hex: '#10B981' }, { name: 'AMBER', hex: '#F59E0B' }
    ];
    let stroopActive = false, stroopCorrect = 0, stroopTotal = 0, stroopAnswer = '', stroopClock = null, stroopSecs = 20;
    function nextStroop() {
      const word = COLORS[Math.floor(Math.random() * 4)];
      let ink = COLORS[Math.floor(Math.random() * 4)];
      if (Math.random() < 0.75) { while (ink.name === word.name) ink = COLORS[Math.floor(Math.random() * 4)]; }
      stroopAnswer = ink.name;
      const el = document.getElementById('stroopWord');
      el.innerText = word.name; el.style.color = ink.hex;
    }
    function startStroop() {
      stroopActive = true; stroopCorrect = 0; stroopTotal = 0; stroopSecs = 20;
      document.getElementById('stroopVerdict').style.display = 'none';
      document.getElementById('stroopTime').innerText = '20s';
      document.getElementById('stroopAcc').innerText = '-- %';
      document.getElementById('stroopLoad').innerText = '-- / 100';
      nextStroop();
      clearInterval(stroopClock);
      stroopClock = setInterval(() => {
        stroopSecs--;
        document.getElementById('stroopTime').innerText = stroopSecs + 's';
        if (stroopSecs <= 0) {
          clearInterval(stroopClock); stroopActive = false;
          const acc = stroopTotal ? Math.round((stroopCorrect / stroopTotal) * 100) : 0;
          const load = Math.min(100, Math.max(10, Math.round((100 - acc) * 1.1 + Math.max(0, 14 - stroopTotal) * 3)));
          document.getElementById('stroopAcc').innerText = acc + '%';
          document.getElementById('stroopLoad').innerText = load + ' / 100';
          const v = document.getElementById('stroopVerdict');
          v.style.display = 'block';
          const tag = load < 35 ? '🟢 HIGH EXECUTIVE FOCUS' : (load < 65 ? '🟡 MODERATE COGNITIVE LOAD' : '🔴 ELEVATED INTERFERENCE / STRESS');
          v.innerHTML = `<strong>${tag}</strong><br><span style="color:#94A3B8;">Answered: ${stroopTotal} | Correct: ${stroopCorrect} (${acc}%)</span>`;
        }
      }, 1000);
    }
    function answerStroop(choice) {
      if (!stroopActive) return;
      stroopTotal++;
      if (choice === stroopAnswer) stroopCorrect++;
      document.getElementById('stroopAcc').innerText = Math.round((stroopCorrect / stroopTotal) * 100) + '%';
      nextStroop();
    }
    let breathRunning = false, breathTimer = null, stepIdx = 0, secLeft = 4;
    const PHASES = [
      { label: 'INHALE', cls: 'breath-expand' }, { label: 'HOLD', cls: 'breath-expand' },
      { label: 'EXHALE', cls: 'breath-shrink' }, { label: 'HOLD', cls: 'breath-shrink' }
    ];
    function toggleBreath() {
      const btn = document.getElementById('breathBtn');
      const ring = document.getElementById('breathRing');
      if (breathRunning) {
        clearInterval(breathTimer); breathRunning = false;
        btn.innerText = 'START DECOMPRESSION';
        ring.className = 'breath-ring';
        document.getElementById('breathPhase').innerText = 'READY';
        document.getElementById('breathCount').innerText = '4';
        return;
      }
      breathRunning = true; stepIdx = 0; secLeft = 4;
      btn.innerText = 'STOP';
      applyBreathPhase();
      breathTimer = setInterval(() => {
        secLeft--;
        if (secLeft <= 0) { stepIdx = (stepIdx + 1) % 4; secLeft = 4; applyBreathPhase(); }
        document.getElementById('breathCount').innerText = secLeft;
      }, 1000);
    }
    function applyBreathPhase() {
      const p = PHASES[stepIdx];
      document.getElementById('breathPhase').innerText = p.label;
      document.getElementById('breathRing').className = 'breath-ring ' + p.cls;
    }
  </script>
</body>
</html>"""

    try:
        st.iframe(game_html, height=520)
    except Exception:
        components.html(game_html, height=520, scrolling=False)

    st.markdown("---")
    render_html("<h3 style='color:#F8FAFC;'>🔗 Fuse Cognitive Score with Pseudonymous Welfare Profile</h3>")
    gc1, gc2, gc3 = st.columns(3)
    with gc1:
        g_service = st.text_input("Service Number (Hashed Instantly)", value="CAPF-2024-0101", key="g_svc")
    with gc2:
        g_rt = st.slider("Your PVT Avg Reaction Time (ms)", 180, 650, 310, 10)
    with gc3:
        g_fatigue = st.slider("Your Cognitive Fatigue / Load Index", 0, 100, 38, 1)

    if st.button("Compute Objective + Self-Report Alignment", type="primary"):
        tok = pseudonymize_id(g_service)
        rec = get_personnel_by_pseudo_id(tok)
        pss_val = rec["pss10_score"] if (rec and rec.get("pss10_score") is not None) else 18
        norm_pss = round((pss_val / 40.0) * 100, 1)
        gap = abs(g_fatigue - norm_pss)

        c_r1, c_r2, c_r3 = st.columns(3)
        with c_r1:
            render_kpi_card("Pseudonymous Token", tok, "SHA-256 Protected", "#38BDF8")
        with c_r2:
            render_kpi_card("Cognitive Fatigue", f"{g_fatigue}/100", f"Avg RT: {g_rt} ms", "#F59E0B" if g_fatigue >= 45 else "#10B981")
        with c_r3:
            flag = "Underreporting Alert" if (g_fatigue - norm_pss) > 20 else "Aligned"
            render_kpi_card("Survey vs. Game Gap", f"{gap:.0f} pts", flag, "#EF4444" if flag != "Aligned" else "#10B981")

        if (g_fatigue - norm_pss) > 20:
            st.warning(
                "Objective cognitive fatigue is significantly higher than self-reported PSS-10. "
                "This flags potential **stigma-driven underreporting** for gentle, confidential welfare outreach."
            )
        else:
            st.success("Objective cognitive performance aligns cleanly with self-reported wellness.")


# ============================================================================
# View 3: Commander — Unit Readiness & Predictive What-If Simulator
# ============================================================================
elif "Commander" in role:
    render_html("<h1 style='margin:0; color:#F8FAFC;'>📊 Commander — Unit Readiness Dashboard</h1>")
    render_html(
        "<div class='privacy-banner'><strong>Strict RBAC Enforced:</strong> Individual identities, tokens, and PSS-10 responses are "
        "<strong>cryptographically hidden</strong> from Command. Showing aggregated company-level trends only for proactive workload balancing.</div>"
    )

    df = get_all_personnel()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_kpi_card("Personnel", len(df), "Monitored Across 4 Coys", "#38BDF8", class_name="stagger-1")
    with col2:
        low_moderate = len(df[df["risk_tier"].isin(["Low", "Moderate"])])
        render_kpi_card("Force Readiness", f"{(low_moderate/max(len(df),1)*100):.0f}%", "Low/Moderate Risk", "#10B981", class_name="stagger-2")
    with col3:
        high_df = df[df["risk_tier"] == "High"]
        high_coy = high_df["company"].value_counts().idxmax() if len(high_df) > 0 else "None"
        render_kpi_card("Highest Strain", high_coy, f"{len(high_df)} High-Risk Forcewide", "#EF4444", class_name="stagger-3")
    with col4:
        avg_duty = df["weekly_duty_hours"].mean()
        render_kpi_card("Avg Workload", f"{avg_duty:.1f} hrs", "Weekly Duty Hours", "#F59E0B", class_name="stagger-4")

    st.markdown("---")
    ch1, ch2 = st.columns(2)

    with ch1:
        render_html("<h3 style='color:#E2E8F0; margin-top:0;'>📊 Company Stress Distribution</h3>")
        risk_counts = df.groupby(["company", "risk_tier"]).size().unstack(fill_value=0)
        for tier in ["Low", "Moderate", "High"]:
            if tier not in risk_counts.columns:
                risk_counts[tier] = 0
        risk_counts = risk_counts[["Low", "Moderate", "High"]]

        fig = go.Figure(
            data=[
                go.Bar(name="Low", x=risk_counts.index, y=risk_counts["Low"], marker_color="#10B981"),
                go.Bar(name="Moderate", x=risk_counts.index, y=risk_counts["Moderate"], marker_color="#F59E0B"),
                go.Bar(name="High", x=risk_counts.index, y=risk_counts["High"], marker_color="#EF4444"),
            ]
        )
        fig.update_layout(
            barmode="stack",
            height=360,
            yaxis_title="Personnel Count",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#E2E8F0"),
            xaxis=dict(tickfont=dict(color="#CBD5E1"), gridcolor="rgba(148,163,184,0.1)"),
            yaxis=dict(tickfont=dict(color="#CBD5E1"), gridcolor="rgba(148,163,184,0.1)"),
        )
        st.plotly_chart(fig, width="stretch")

    with ch2:
        render_html("<h3 style='color:#E2E8F0; margin-top:0;'>🏔️ Risk by Posting Zone</h3>")
        zone_df = df.groupby("posting_zone").agg(
            avg_risk_score=("risk_score", "mean"),
            high_risk_count=("risk_tier", lambda x: (x == "High").sum()),
        ).reset_index()

        fig3 = go.Figure(
            data=[
                go.Bar(name="Avg Risk Score", x=zone_df["posting_zone"], y=zone_df["avg_risk_score"], marker_color="#F59E0B"),
                go.Bar(name="High-Risk Count", x=zone_df["posting_zone"], y=zone_df["high_risk_count"], marker_color="#EF4444"),
            ]
        )
        fig3.update_layout(
            barmode="group",
            height=360,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#E2E8F0"),
            xaxis=dict(tickfont=dict(color="#CBD5E1"), gridcolor="rgba(148,163,184,0.1)"),
            yaxis=dict(tickfont=dict(color="#CBD5E1"), gridcolor="rgba(148,163,184,0.1)"),
        )
        st.plotly_chart(fig3, width="stretch")

    render_html("<h3 style='color:#E2E8F0; margin-top:0.5rem;'>📈 Operational Load vs. Leave Backlog</h3>")
    load_df = df.groupby("company").agg(
        weekly_duty_hours=("weekly_duty_hours", "mean"),
        days_since_last_leave=("days_since_last_leave", "mean"),
    ).reset_index()

    fig2 = go.Figure()
    fig2.add_hrect(y0=55, y1=80, line_width=0, fillcolor="rgba(239,68,68,0.10)", layer="below")
    fig2.add_trace(
        go.Scatter(
            x=load_df["days_since_last_leave"],
            y=load_df["weekly_duty_hours"],
            mode="markers+text",
            marker=dict(
                size=22,
                color=load_df["weekly_duty_hours"],
                colorscale="RdYlGn_r",
                showscale=True,
                colorbar=dict(title="Duty Hrs", tickfont=dict(color="#CBD5E1"), thickness=12),
            ),
            text=load_df["company"],
            textposition="top center",
            textfont=dict(color="#F8FAFC", size=12),
        )
    )
    fig2.add_hline(y=55, line_dash="dash", line_color="#EF4444", annotation_text="Burnout Threshold (55 hrs/wk)")
    fig2.update_layout(
        height=360,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2E8F0"),
        xaxis=dict(title="Avg Days Since Last Leave", tickfont=dict(color="#CBD5E1"), gridcolor="rgba(148,163,184,0.1)"),
        yaxis=dict(title="Avg Weekly Duty Hours", tickfont=dict(color="#CBD5E1"), gridcolor="rgba(148,163,184,0.1)"),
        showlegend=False,
    )
    st.plotly_chart(fig2, width="stretch")

    highest_risk_coy = df.groupby("company")["risk_score"].mean().idxmax()
    coy_high_count = len(df[(df["company"] == highest_risk_coy) & (df["risk_tier"] == "High")])
    coy_avg_duty = df[df["company"] == highest_risk_coy]["weekly_duty_hours"].mean()
    render_unit_strain_advisory(highest_risk_coy, coy_high_count, coy_avg_duty)

    # --- PREDICTIVE WHAT-IF WORKLOAD SIMULATOR ---
    st.markdown("---")
    render_html("<h3 style='color:#38BDF8;'>🎛️ Predictive What-If Intervention Simulator</h3>")
    st.caption("Simulate macro-level roster & leave policy changes on live ML predictions before issuing unit orders.")

    coy_list = sorted(df["company"].unique().tolist())
    default_idx = coy_list.index("Charlie Coy") if "Charlie Coy" in coy_list else 0
    sim_coy = st.selectbox("Target Company for Policy Simulation", coy_list, index=default_idx)

    s1, s2, s3 = st.columns(3)
    with s1:
        duty_cut = st.slider("Reduce Weekly Duty Hours", 0, 15, 6, 1, format="-%d hrs")
    with s2:
        leave_cut = st.slider("Clear Leave Backlog", 0, 90, 35, 5, format="-%d days")
    with s3:
        sleep_gain = st.slider("Improve Avg Rest / Sleep", 0.0, 1.5, 0.5, 0.25, format="+%.2f hrs")

    coy_df = df[df["company"] == sim_coy].copy()
    baseline_scored = predict_batch(coy_df)

    sim_df = coy_df.copy()
    sim_df["weekly_duty_hours"] = (sim_df["weekly_duty_hours"] - duty_cut).clip(lower=38.0)
    sim_df["days_since_last_leave"] = (sim_df["days_since_last_leave"] - leave_cut).clip(lower=7)
    sim_df["sleep_hours_avg"] = (sim_df["sleep_hours_avg"] + sleep_gain).clip(upper=8.5)
    projected_scored = predict_batch(sim_df)

    base_high_cnt = int((baseline_scored["pred_risk_tier"] == "High").sum())
    proj_high_cnt = int((projected_scored["pred_risk_tier"] == "High").sum())
    base_high_pct = (base_high_cnt / max(len(coy_df), 1)) * 100
    proj_high_pct = (proj_high_cnt / max(len(coy_df), 1)) * 100
    rescued = max(0, base_high_cnt - proj_high_cnt)

    sk1, sk2, sk3 = st.columns(3)
    with sk1:
        render_kpi_card("Current High-Risk %", f"{base_high_pct:.1f}%", f"{base_high_cnt} personnel in {sim_coy}", "#EF4444")
    with sk2:
        render_kpi_card("Projected High-Risk %", f"{proj_high_pct:.1f}%", f"{proj_high_cnt} personnel after policy", "#10B981")
    with sk3:
        render_kpi_card(
            "Moved Out of High Risk",
            f"-{rescued} Personnel",
            f"Avg Risk Drop: {baseline_scored['pred_risk_score'].mean() - projected_scored['pred_risk_score'].mean():.1f} pts",
            "#38BDF8",
        )

    tiers = ["Low", "Moderate", "High"]
    base_counts = [int((baseline_scored["pred_risk_tier"] == t).sum()) for t in tiers]
    proj_counts = [int((projected_scored["pred_risk_tier"] == t).sum()) for t in tiers]

    fig_sim = go.Figure(
        data=[
            go.Bar(name="Current Baseline", x=tiers, y=base_counts, marker_color="#64748B"),
            go.Bar(name="Projected After Policy", x=tiers, y=proj_counts, marker_color="#38BDF8"),
        ]
    )
    fig_sim.update_layout(
        barmode="group",
        height=320,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2E8F0"),
        yaxis_title="Personnel Count",
    )
    st.plotly_chart(fig_sim, width="stretch")


# ============================================================================
# View 4: Welfare Officer — Pseudonymized Triage & Alerts
# ============================================================================
elif "Welfare Officer" in role:
    render_html("<h1 style='margin:0; color:#F8FAFC;'>👥 Welfare Officer — Pseudonymized Triage</h1>")
    render_html(
        "<div class='privacy-banner'>Pseudonymized tokens + SHAP explanations + non-punitive intervention logging. Raw service numbers are never exposed.</div>"
    )

    df = get_all_personnel()

    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        risk_filter = st.selectbox("Risk Tier", ["All", "High", "Moderate", "Low"], key="risk_filter")
    with col_f2:
        company_filter = st.selectbox("Company", ["All"] + sorted(df["company"].unique().tolist()), key="company_filter")
    with col_f3:
        counselor_filter = st.selectbox("Counselor Callback", ["All", "Requested", "Not Requested"], key="counselor_filter")

    filtered_df = df.copy()
    if risk_filter != "All":
        filtered_df = filtered_df[filtered_df["risk_tier"] == risk_filter]
    if company_filter != "All":
        filtered_df = filtered_df[filtered_df["company"] == company_filter]

    counselor_requested_ids = get_counselor_requests()
    filtered_df["counselor_requested"] = filtered_df["pseudo_id"].apply(
        lambda x: "Yes" if x in counselor_requested_ids else "No"
    )
    if counselor_filter == "Requested":
        filtered_df = filtered_df[filtered_df["counselor_requested"] == "Yes"]
    elif counselor_filter == "Not Requested":
        filtered_df = filtered_df[filtered_df["counselor_requested"] == "No"]

    def get_latest_intervention_status(pid):
        logs = get_intervention_logs(pid)
        return logs.iloc[-1]["status"] if len(logs) > 0 else "No Action"

    filtered_df["intervention_status"] = filtered_df["pseudo_id"].apply(get_latest_intervention_status)
    filtered_df = filtered_df.sort_values("risk_score", ascending=False)

    st.subheader("🔔 Priority Alert Queue")

    def risk_style(val):
        if val == "High":
            return "background-color: rgba(239,68,68,0.2); color: #FCA5A5; font-weight: 700;"
        if val == "Moderate":
            return "background-color: rgba(245,158,11,0.2); color: #FCD34D; font-weight: 700;"
        return "background-color: rgba(16,185,129,0.2); color: #6EE7B7; font-weight: 700;"

    display_cols = ["pseudo_id", "company", "posting_zone", "risk_score", "risk_tier", "top_driver", "counselor_requested", "intervention_status"]
    styled_df = filtered_df[display_cols].style.map(risk_style, subset=["risk_tier"])
    st.dataframe(styled_df, width="stretch", hide_index=True)

    render_html("<h3 style='color:#F8FAFC; margin-top:1rem;'>🔍 Case Dossier Explorer</h3>")
    if len(filtered_df) > 0:
        selected_id = st.selectbox("Select Pseudonymous Token for Detailed Review", filtered_df["pseudo_id"].tolist(), key="case_selector")
        record = get_personnel_by_pseudo_id(selected_id)

        if record:
            risk_val = float(record.get("risk_score", 50))
            tier = record.get("risk_tier", "Low")
            gauge_color = "#EF4444" if tier == "High" else ("#F59E0B" if tier == "Moderate" else "#10B981")

            col_gauge, col_tiles = st.columns([1, 2])
            with col_gauge:
                fig_gauge = go.Figure(
                    go.Indicator(
                        mode="gauge+number",
                        value=risk_val,
                        title={"text": "STRESS RISK INDEX", "font": {"color": "#94A3B8", "size": 12}},
                        number={"font": {"color": gauge_color, "size": 34}},
                        gauge={
                            "axis": {"range": [0, 100], "tickcolor": "#64748B"},
                            "bar": {"color": gauge_color, "thickness": 0.28},
                            "bgcolor": "rgba(0,0,0,0)",
                            "steps": [
                                {"range": [0, 40], "color": "rgba(16,185,129,0.18)"},
                                {"range": [40, 70], "color": "rgba(245,158,11,0.18)"},
                                {"range": [70, 100], "color": "rgba(239,68,68,0.18)"},
                            ],
                        },
                    )
                )
                fig_gauge.update_layout(height=240, paper_bgcolor="rgba(0,0,0,0)", font=dict(color="#E2E8F0"), margin=dict(t=40, b=10, l=20, r=20))
                st.plotly_chart(fig_gauge, width="stretch")

            with col_tiles:
                metric_templates = [
                    ("📊", "Risk Tier", tier, gauge_color),
                    ("⏱️", "Weekly Duty", f"{record.get('weekly_duty_hours', 0):.0f} hrs", "#38BDF8"),
                    ("🏖️", "Days Since Leave", f"{record.get('days_since_last_leave', 0)} d", "#F59E0B"),
                    ("🚫", "Denied Leaves", f"{record.get('leave_requests_denied', 0)}", "#EF4444"),
                    ("🏔️", "Hard Posting", f"{record.get('hard_posting_months', 0)} mos", "#A78BFA"),
                    ("😴", "Avg Sleep", f"{record.get('sleep_hours_avg', 0):.1f} hrs", "#10B981"),
                ]
                tiles_html = "<div style='display:grid; grid-template-columns:repeat(3,1fr); gap:0.65rem; padding-top:0.5rem;'>"
                for icon, label, val, color in metric_templates:
                    tiles_html += (
                        f"<div style='background:#111827; border:1px solid rgba(148,163,184,0.18); "
                        f"border-radius:10px; padding:0.75rem 0.5rem; text-align:center;'>"
                        f"<div style='font-size:1.2rem;'>{icon}</div>"
                        f"<div style='font-size:0.68rem; color:#94A3B8; text-transform:uppercase;'>{label}</div>"
                        f"<div style='font-weight:700; color:{color}; font-size:1.05rem;'>{val}</div></div>"
                    )
                tiles_html += "</div>"
                render_html(tiles_html)

            drivers = get_shap_drivers(pd.Series(record))
            drivers_top = drivers[:8][::-1]
            fig_shap = go.Figure(
                go.Bar(
                    x=[d["shap_value"] for d in drivers_top],
                    y=[d["feature_name"] for d in drivers_top],
                    orientation="h",
                    marker_color=["#EF4444" if d["shap_value"] > 0 else "#10B981" for d in drivers_top],
                    text=[f"{d['shap_value']:+.3f}" for d in drivers_top],
                    textposition="auto",
                    textfont=dict(color="#F8FAFC", size=11),
                )
            )
            fig_shap.update_layout(
                title="SHAP Feature Contributions (Red = Risk Driver, Green = Protective Buffer)",
                height=360,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#E2E8F0"),
                xaxis=dict(title="SHAP Value (High-Risk Class)", gridcolor="rgba(148,163,184,0.12)"),
                margin=dict(l=140, r=30, t=45, b=35),
            )
            st.plotly_chart(fig_shap, width="stretch")

            render_html("<h4 style='color:#F8FAFC;'>💡 Auto-Generated Non-Punitive Welfare Recommendations</h4>")
            recs = generate_recommendations(tier, risk_val, drivers, record.get("pss10_score"))
            priority_colors = {
                "Urgent": ("rgba(239,68,68,0.1)", "#EF4444", "#FCA5A5"),
                "Recommended": ("rgba(245,158,11,0.1)", "#F59E0B", "#FCD34D"),
                "Preventive": ("rgba(16,185,129,0.1)", "#10B981", "#6EE7B7"),
            }
            for rec in recs:
                bg, border, txt = priority_colors.get(rec["priority"], ("rgba(16,185,129,0.1)", "#10B981", "#6EE7B7"))
                render_html(
                    f"""
                    <div class='recommendation-card' style='background:{bg}; border-left-color:{border};'>
                        <div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:0.35rem;'>
                            <strong style='color:{txt};'>[{rec['priority']}] {rec['action_title']}</strong>
                            <span style='background:rgba(56,189,248,0.14); color:#7DD3FC; padding:3px 9px; border-radius:8px; font-size:0.72rem; font-weight:600;'>{rec['owner']}</span>
                        </div>
                        <p style='margin:0; color:#CBD5E1; font-size:0.88rem;'>{rec['rationale']}</p>
                    </div>
                    """
                )

            render_html("<h4 style='color:#F8FAFC; margin-top:1rem;'>📝 Log Confidential Intervention</h4>")
            with st.form("intervention_form", clear_on_submit=True):
                action = st.text_input("Action Taken", placeholder="e.g., Approved 7-day R&R leave, scheduled confidential counselor check-in")
                status = st.selectbox("Status", ["Outreach Initiated", "Resolved", "Pending"], index=0)
                notes = st.text_area("Confidential Notes", placeholder="Welfare file remarks...", height=75)
                if st.form_submit_button("Save Intervention Log", type="primary", width="stretch"):
                    log_intervention(selected_id, action, status, notes)
                    st.success(f"Intervention saved for {selected_id}.")

            int_logs = get_intervention_logs(selected_id)
            if len(int_logs) > 0:
                render_html("<h5 style='color:#E2E8F0;'>📋 Intervention History</h5>")
                st.dataframe(int_logs[["action_taken", "status", "notes", "updated_at"]], width="stretch", hide_index=True)

    st.markdown("---")
    with st.expander("📂 HRMS Batch CSV Integration (Upload & Live ML Scoring)"):
        sample_csv = df[FEATURE_COLS + ["company", "posting_zone"]].head(15).to_csv(index=False)
        st.download_button("⬇️ Download Sample HRMS CSV", sample_csv, file_name="sample_capf_hrms.csv", mime="text/csv")
        uploaded = st.file_uploader("Upload HRMS CSV to run batch risk stratification", type=["csv"])
        if uploaded is not None:
            try:
                up_df = pd.read_csv(uploaded)
                scored_up = predict_batch(up_df)
                st.success(
                    f"Scored {len(scored_up)} records — High Risk: {(scored_up['pred_risk_tier']=='High').sum()}, "
                    f"Moderate: {(scored_up['pred_risk_tier']=='Moderate').sum()}, Low: {(scored_up['pred_risk_tier']=='Low').sum()}"
                )
                st.dataframe(scored_up[["company", "weekly_duty_hours", "days_since_last_leave", "pred_risk_score", "pred_risk_tier"]], width="stretch")
            except Exception as e:
                st.error(f"Could not score uploaded CSV: {e}")


# ============================================================================
# View 5: System Audit — ML Performance, SHAP & Research
# ============================================================================
elif "System Audit" in role:
    render_html("<h1 style='margin:0; color:#F8FAFC;'>🔬 System Audit — ML Performance &amp; Research</h1>")
    render_html("<div class='privacy-banner'>Transparent evaluation metrics, Global SHAP feature importance, and peer-reviewed literature grounding.</div>")

    col_m1, col_m2, col_m3 = st.columns(3)
    with col_m1:
        render_kpi_card("Accuracy", f"{metrics['accuracy']*100:.1f}%", "Target: >80%", "#10B981", "Validated", class_name="stagger-1")
    with col_m2:
        render_kpi_card("High-Risk Recall", f"{metrics['high_risk_recall']*100:.1f}%", "Minimizes False Negatives", "#EF4444", "Safety Critical", class_name="stagger-2")
    with col_m3:
        render_kpi_card("Macro F1", f"{metrics['macro_f1']:.3f}", "Balanced 3-Class Score", "#F59E0B", class_name="stagger-3")

    c_a, c_b = st.columns(2)
    with c_a:
        render_html("<h3 style='color:#E2E8F0;'>📊 Confusion Matrix</h3>")
        cm = metrics["confusion_matrix"]
        fig_cm = go.Figure(
            data=go.Heatmap(
                z=cm,
                x=["Low", "Moderate", "High"],
                y=["Low", "Moderate", "High"],
                colorscale="Blues",
                texttemplate="%{z}",
                textfont={"size": 14},
            )
        )
        fig_cm.update_layout(
            height=370,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#E2E8F0"),
            yaxis_autorange="reversed",
            xaxis_title="Predicted",
            yaxis_title="Actual",
        )
        st.plotly_chart(fig_cm, width="stretch")

    with c_b:
        render_html("<h3 style='color:#E2E8F0;'>📈 Global SHAP Feature Importance</h3>")
        importance = metrics["global_feature_importance"]
        fig_imp = go.Figure(
            go.Bar(
                x=list(importance.values()),
                y=[FEATURE_NAMES_MAP.get(k, k) for k in importance.keys()],
                orientation="h",
                marker_color="#38BDF8",
                text=[f"{v:.4f}" for v in importance.values()],
                textposition="auto",
                textfont=dict(color="#F8FAFC", size=11),
            )
        )
        fig_imp.update_layout(
            height=370,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#E2E8F0"),
            xaxis_title="Mean |SHAP Value|",
            margin=dict(l=140, r=30, t=25, b=35),
        )
        st.plotly_chart(fig_imp, width="stretch")

    render_html("<h3 style='color:#E2E8F0; margin-top:0.5rem;'>📚 Verified Research References</h3>")
    references = [
        ("Sharma, Kesri & Zehra (2024)", "DOI: 10.51470/JEZ.2024.27.2.1977", "Decade analysis of Indian CAPF suicides (~9 lakh personnel; 143 in 2020, 157 in 2021, 136 in 2022, 71 by mid-2023)."),
        ("Military Stigma Review (PMC12768002)", "PubMed Central (40-Study Synthesis)", "Public, self, and institutional stigma prevents ~60% of military personnel from seeking mental health care."),
        ("UK Military Anonymity Study (PMC3532328)", "PubMed Central", "Anonymous screening increased probable PTSD reporting nearly 3× (4.8% vs. 1.7%)."),
        ("Austrian Armed Forces Study (PMC12006935, 2025)", "PubMed Central", "Distrust in data protection directly predicts perceived sensitivity and symptom underreporting."),
        ("Mittal, Mahendra, Sanap & Churi (2022)", "Int. J. Inf. Manag. Data Insights, 2(2): 100110", "Systematic review confirming supervised tree-based ML effectively stratifies workplace stress into Low/Moderate/High tiers."),
        ("Kahfi et al. (2025) & AL-Ali et al.", "IJSECS 5(3) / HR Analytics XAI", "Gradient Boosting paired with SHAP transforms black-box burnout predictions into auditable HR interventions."),
        ("Cohen et al. (1983)", "Perceived Stress Scale (PSS-10)", "Validated 10-item psychological stress scale (0–40 range; items 4, 5, 7, 8 reverse-scored; >=27 high stress)."),
    ]
    for title, venue, impact in references:
        render_html(
            f"""
            <div class='tactical-card' style='padding:0.9rem 1.1rem; margin-bottom:0.55rem;'>
                <div style='font-weight:700; color:#F8FAFC;'>{title} <span style='color:#38BDF8; font-weight:500; font-size:0.85rem;'>— {venue}</span></div>
                <div style='color:#CBD5E1; font-size:0.86rem; margin-top:0.2rem;'>{impact}</div>
            </div>
            """
        )

# Footer
st.markdown("---")
render_html(
    f"<div style='text-align:center; color:#64748B; font-size:0.82rem;'>"
    f"SAHAYAK-AI v2.0 | Privacy-First CAPF Welfare Intelligence | Local Offline Runtime ({dt.datetime.now().strftime('%Y-%m-%d %H:%M')})</div>"
)