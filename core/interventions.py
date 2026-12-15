"""Driver-Mapped Welfare Recommendation Engine.

Translates top SHAP workload and wellness drivers into concrete,
non-punitive CAPF welfare interventions with assigned owners and priorities.
"""

from typing import Any, Dict, List, Optional, Tuple, Union


def _extract_driver_info(
    driver: Union[Dict[str, Any], Tuple[Any, ...], str]
) -> Tuple[str, float, Optional[float]]:
    """Extract (feature_name, shap_value, raw_value) from various driver representations."""
    if isinstance(driver, dict):
        feat = str(driver.get("feature", driver.get("feature_name", "")))
        shap_val = float(driver.get("shap_value", 0.0))
        raw_val = driver.get("raw_value")
        return feat, shap_val, float(raw_val) if raw_val is not None else None
    elif isinstance(driver, (tuple, list)):
        feat = str(driver[0])
        shap_val = float(driver[1]) if len(driver) > 1 else 0.0
        raw_val = float(driver[2]) if len(driver) > 2 and driver[2] is not None else None
        return feat, shap_val, raw_val
    else:
        return str(driver), 0.0, None


def generate_recommendations(
    risk_tier: str,
    risk_score: float,
    top_shap_drivers: Optional[List[Any]] = None,
    pss10_score: Optional[float] = None,
) -> List[Dict[str, str]]:
    """Generate 2-4 prioritized non-punitive welfare recommendations.

    Args:
        risk_tier: "Low", "Moderate", or "High"
        risk_score: 0.0 to 100.0 continuous risk index
        top_shap_drivers: list of top drivers (tuples, dicts, or strings)
        pss10_score: optional Cohen PSS-10 score (0-40)

    Returns:
        List of dicts with keys: priority, action_title, rationale, owner
    """
    recommendations: List[Dict[str, str]] = []
    seen_titles = set()

    drivers_parsed = []
    if top_shap_drivers:
        for d in top_shap_drivers:
            drivers_parsed.append(_extract_driver_info(d))

    # Drivers that push risk higher (positive SHAP contribution)
    positive_driver_names = {
        name for name, shap_val, _ in drivers_parsed if shap_val > 0
    }
    # If all shap values are 0 or not provided, treat top 3 drivers as positive drivers
    if not positive_driver_names and drivers_parsed:
        positive_driver_names = {name for name, _, _ in drivers_parsed[:3]}

    # Map raw values for quick checks
    raw_val_map = {name: raw for name, _, raw in drivers_parsed if raw is not None}

    def add_rec(priority: str, action_title: str, rationale: str, owner: str):
        if action_title not in seen_titles:
            seen_titles.add(action_title)
            recommendations.append({
                "priority": priority,
                "action_title": action_title,
                "rationale": rationale,
                "owner": owner,
            })

    is_high = (risk_tier == "High") or (risk_score >= 65.0)
    is_mod = (risk_tier == "Moderate") or (35.0 <= risk_score < 65.0)

    # Rule 1: Leave backlogs
    if "days_since_last_leave" in positive_driver_names or "leave_requests_denied" in positive_driver_names:
        leave_days = raw_val_map.get("days_since_last_leave")
        denied = raw_val_map.get("leave_requests_denied")
        detail = []
        if leave_days:
            detail.append(f"{int(leave_days)} days since last leave")
        if denied:
            detail.append(f"{int(denied)} denied leave requests")
        detail_str = f" ({', '.join(detail)})" if detail else ""

        priority = "Urgent" if is_high else ("Recommended" if is_mod else "Preventive")
        add_rec(
            priority=priority,
            action_title="Priority R&R / Earned Leave Sanction",
            rationale=f"Prolonged operational continuity without sanctioned leave{detail_str} is a primary fatigue multiplier. Expedite pending leave clearance without penalty.",
            owner="Company Commander (Unit-Level)",
        )

    # Rule 2: Excessive duty hours / Night shifts
    if "weekly_duty_hours" in positive_driver_names or "night_shift_ratio" in positive_driver_names:
        hours = raw_val_map.get("weekly_duty_hours")
        night_ratio = raw_val_map.get("night_shift_ratio")
        detail = []
        if hours:
            detail.append(f"{hours:.1f} hrs/week")
        if night_ratio:
            detail.append(f"{int(night_ratio*100)}% night duty")
        detail_str = f" ({', '.join(detail)})" if detail else ""

        priority = "Urgent" if is_high else "Recommended"
        add_rec(
            priority=priority,
            action_title="Duty Roster Rotation & Shift Rebalancing",
            rationale=f"Sustained duty tempo{detail_str} impairs vigilance and cognitive readiness. Adjust company roster to provide consecutive 8-hour circadian rest intervals.",
            owner="Company Commander (Unit-Level)",
        )

    # Rule 3: PSS-10 psychological distress
    has_high_pss = (pss10_score is not None and pss10_score >= 27)
    if has_high_pss or "pss10_score" in positive_driver_names:
        score_str = f" (PSS-10: {int(pss10_score)})" if pss10_score is not None else ""
        priority = "Urgent" if is_high or has_high_pss else "Recommended"
        add_rec(
            priority=priority,
            action_title="Confidential 1-on-1 Psychological Counselor Outreach",
            rationale=f"Elevated voluntary perceived stress{score_str} indicates cumulative distress. Schedule private, confidential counseling outreach focusing on stress inoculation.",
            owner="Unit Counselor",
        )

    # Rule 4: Hard posting / Family separation
    if "hard_posting_months" in positive_driver_names or "family_separation_months" in positive_driver_names:
        hard_m = raw_val_map.get("hard_posting_months")
        fam_m = raw_val_map.get("family_separation_months")
        detail = []
        if hard_m:
            detail.append(f"{int(hard_m)} mos hard tenure")
        if fam_m:
            detail.append(f"{int(fam_m)} mos family separation")
        detail_str = f" ({', '.join(detail)})" if detail else ""

        priority = "Recommended" if (is_high or is_mod) else "Preventive"
        add_rec(
            priority=priority,
            action_title="Compassionate Posting / Family Communication Support Review",
            rationale=f"Extended deployment in challenging terrain or prolonged family separation{detail_str} erodes resilience. Facilitate dedicated video calling facilities and review rotation tenure.",
            owner="Welfare Officer",
        )

    # Rule 5: Sleep deficit
    sleep_val = raw_val_map.get("sleep_hours_avg")
    if (sleep_val is not None and sleep_val < 5.8) or "sleep_hours_avg" in positive_driver_names:
        sleep_str = f" ({sleep_val:.1f} hrs/day avg)" if sleep_val is not None else ""
        priority = "Urgent" if is_high else "Recommended"
        add_rec(
            priority=priority,
            action_title="Rest Cycle & Sleep Hygiene Intervention",
            rationale=f"Critical sleep deficit{sleep_str} severely elevates operational hazard risk. Enforce mandatory barrack quiet hours and conduct sleep hygiene briefing.",
            owner="Welfare Officer",
        )

    # Rule 6: Low risk tier defaults or fallback
    if risk_tier == "Low" or (not is_high and not is_mod):
        add_rec(
            priority="Preventive",
            action_title="Maintain Routine Wellness & Preventive Peer Check-in",
            rationale="Current operational workload and subjective stress are balanced. Maintain routine physical training, sports, and informal Buddy-System peer check-ins.",
            owner="Welfare Officer",
        )
        add_rec(
            priority="Preventive",
            action_title="Periodic Wellness Survey & Leave Planning",
            rationale="Ensure timely advance planning for upcoming annual leave cycle to prevent accumulated burnout.",
            owner="Company Commander (Unit-Level)",
        )

    # Ensure at least 2 recommendations for any tier
    if len(recommendations) < 2:
        if is_high:
            add_rec(
                priority="Urgent",
                action_title="Comprehensive Multi-Disciplinary Welfare Review",
                rationale="Individual exhibits composite high-risk profile across multiple operational indicators. Convene Welfare Officer and Counselor case conference.",
                owner="Welfare Officer",
            )
            add_rec(
                priority="Recommended",
                action_title="Temporary Duty De-escalation",
                rationale="Temporarily reassign from high-intensity armed sentinel duty to administrative or support functions pending rest recovery.",
                owner="Company Commander (Unit-Level)",
            )
        elif is_mod:
            add_rec(
                priority="Recommended",
                action_title="Proactive Counselor Check-In & Workload Audit",
                rationale="Moderate stress accumulation detected. Schedule proactive informal welfare interview before chronic strain manifests.",
                owner="Unit Counselor",
            )
            add_rec(
                priority="Preventive",
                action_title="Buddy-System Peer Monitoring",
                rationale="Activate designated peer buddy support to ensure daily social connection and monitor behavioral indicators.",
                owner="Welfare Officer",
            )

    return recommendations[:4]
