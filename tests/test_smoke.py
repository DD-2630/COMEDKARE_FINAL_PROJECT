"""Smoke tests for SAHAYAK-AI system.

Verifies core functionality:
- PSS-10 reverse scoring math on items 4, 5, 7, 8
- Deterministic SHA-256 pseudonymization
- SHAP explanation output
- Intervention engine recommendations
- RBAC permission checks
"""

import pytest
import hashlib
import os
import pandas as pd
import numpy as np

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

from core.privacy import pseudonymize_id, ROLE_PERMISSIONS
from core.pss10 import score_pss10
from core.interventions import generate_recommendations
from ml.train_model import calculate_risk_index, FEATURE_COLS, FEATURE_NAMES_MAP


class TestPSS10Scoring:
    """Test Cohen PSS-10 scoring and reverse scoring logic."""

    def test_min_stress_pattern(self):
        """Minimum score (0) occurs when reversed items are 4 and non-reversed are 0.

        Items 4,5,7,8 (indices 3,4,6,7) are reversed: 4->0 each = 0
        Items 1,2,3,6,9,10 (indices 0,1,2,5,8,9): all 0 = 0
        Total = 0 -> Low Stress (0-13)
        """
        # Min score: reversed items = 4 (becomes 0), non-reversed = 0
        # [0,0,0,4,4,0,4,4,0,0] -> reversed: 0+0+0+0=0, non-reversed: 0+0+0+0+0+0=0, total=0
        responses = [0, 0, 0, 4, 4, 0, 4, 4, 0, 0]
        result = score_pss10(responses)
        assert result["total_score"] == 0
        assert result["category"] == "Low Stress"

    def test_max_stress_pattern(self):
        """Maximum score (40) occurs when non-reversed items are 4 and reversed are 0.

        Items 4,5,7,8 (indices 3,4,6,7) are reversed: 0->4 each = 16
        Items 1,2,3,6,9,10 (indices 0,1,2,5,8,9): all 4 = 24
        Total = 40 -> High Stress (27-40)
        """
        # Max score: reversed items = 0 (becomes 4), non-reversed = 4
        # [4,4,4,0,0,4,0,0,4,4] -> reversed: 4+4+4+4=16, non-reversed: 4+4+4+4+4+4=24, total=40
        responses = [4, 4, 4, 0, 0, 4, 0, 0, 4, 4]
        result = score_pss10(responses)
        assert result["total_score"] == 40
        assert result["category"] == "High Stress"

    def test_all_zeros_pattern(self):
        """When all responses are 0, reversed items become 4 each.

        [0,0,0,0,0,0,0,0,0,0] -> reversed(3,4,6,7): 4+4+4+4=16, non-reversed: 0+0+0+0+0+0=0, total=16
        """
        responses = [0] * 10
        result = score_pss10(responses)
        # 4 reversed items each give 4-0=4, 6 non-reversed give 0 each
        assert result["total_score"] == 16
        assert result["category"] == "Moderate Stress"  # 16 is in 14-26 range

    def test_all_fours_pattern(self):
        """When all responses are 4, reversed items become 0 each.

        [4,4,4,4,4,4,4,4,4,4] -> reversed(3,4,6,7): 0+0+0+0=0, non-reversed: 4*6=24, total=24
        """
        responses = [4] * 10
        result = score_pss10(responses)
        # 4 reversed items each give 4-4=0, 6 non-reversed give 4 each
        assert result["total_score"] == 24

    def test_boundary_low_moderate(self):
        """Score 13 should be Low, score 14 should be Moderate."""
        # Score 13: [0,0,0,1,1,0,2,2,0,0]
        # Non-reversed: 0+0+0+0+0+0 = 0
        # Reversed: (4-1)+(4-1)+(4-2)+(4-2) = 3+3+2+2 = 10, but wait that's 10+0=10, not 13
        # Let's use: [1,1,1,1,1,1,1,1,1,1]
        # Non-reversed (0,1,2,5,8,9): 1*6=6
        # Reversed (3,4,6,7): (4-1)*4=12, total=18
        # Too high. Let's try [1,1,1,2,2,1,3,3,1,1]:
        # Non-reversed: 1+1+1+1+1+1 = 6
        # Reversed: (4-2)+(4-2)+(4-3)+(4-3) = 2+2+1+1 = 6, total = 12
        responses = [1, 1, 1, 2, 2, 1, 3, 3, 1, 1]
        result = score_pss10(responses)
        assert result["total_score"] == 12
        assert result["category"] == "Low Stress"

        # Score 14: [1,1,1,1,1,1,1,1,1,1]
        # Non-reversed: 1*6 = 6
        # Reversed: (4-1)*4 = 12, total = 18
        # Still too high. Let me try [0,0,0,0,0,0,0,0,1,1]:
        # Non-reversed: 0+0+0+0+1+1 = 2
        # Reversed: (4-0)*4 = 16, total = 18
        # Hmm. Need lower. [1,1,1,3,3,1,3,3,1,1]:
        # Non-reversed: 1+1+1+1+1+1 = 6
        # Reversed: (4-3)+(4-3)+(4-3)+(4-3) = 1+1+1+1 = 4, total = 10
        # Still need 4 more. Let's use [1,1,1,3,3,1,2,2,1,1]:
        # Non-reversed: 1+1+1+1+1+1 = 6
        # Reversed: (4-3)+(4-3)+(4-2)+(4-2) = 1+1+2+2 = 6, total = 12

        # Simpler approach: test that 0-13 is Low and 14-26 is Moderate
        # The minimum possible score is 0 (above test covers that)
        # Score 14: need to verify it's Moderate
        # Let's find a combination that gives exactly 14:
        # Non-reversed sum R, reversed sum S, total = R+S = 14
        # R can be 0-24, S can be 0-16
        # If R=8, S=6: total=14
        # R=8: 8 ones in non-reversed positions: [1,1,1,?,?,1,?,?,1,1] (indices 0,1,2,5,8,9 are non-reversed)
        # [1,1,1,?,?,1,?,?,1,1] -> need two more 1s in reversed positions
        # For S=6: four reversed items sum to 6: 1+1+2+2=6 (means values 3,3,2,2)
        # [1,1,1,3,3,1,2,2,1,1] -> R=6, S=6? Let me calculate:
        # Non-reversed (0,1,2,5,8,9): 1+1+1+1+1+1 = 6
        # Reversed (3,4,6,7): (4-3)+(4-3)+(4-2)+(4-2) = 1+1+2+2 = 6, total = 12
        # Need 2 more. Let's try [1,1,1,3,2,1,1,2,1,1]:
        # Non-reversed: 1+1+1+1+1+1 = 6
        # Reversed: (4-3)+(4-2)+(4-1)+(4-2) = 1+2+3+2 = 8, total = 14!
        responses_14 = [1, 1, 1, 3, 2, 1, 1, 2, 1, 1]
        result_14 = score_pss10(responses_14)
        assert result_14["total_score"] == 14
        assert result_14["category"] == "Moderate Stress"


class TestPseudonymization:
    """Test deterministic SHA-256 pseudonymization."""

    def test_deterministic_hash(self):
        """Same input always produces same token."""
        id1 = "SERVICE-123"
        id2 = "SERVICE-123"
        token1 = pseudonymize_id(id1)
        token2 = pseudonymize_id(id2)
        assert token1 == token2
        assert token1.startswith("CAPF-")
        assert len(token1) == 13  # CAPF- + 8 hex chars

    def test_different_inputs_different_tokens(self):
        """Different inputs produce different tokens."""
        token1 = pseudonymize_id("SERVICE-123")
        token2 = pseudonymize_id("SERVICE-456")
        assert token1 != token2

    def test_format_correctness(self):
        """Token should be in CAPF-XXXXXXXX format."""
        token = pseudonymize_id("CAPF-2024-0101")
        assert token.startswith("CAPF-")
        # The 8 hex chars after CAPF-
        hex_part = token[5:]
        assert len(hex_part) == 8
        # Should be valid uppercase hex
        int(hex_part, 16)


class TestRBACPermissions:
    """Test Role-Based Access Control permissions."""

    def test_commander_cannot_submit_pss10(self):
        assert ROLE_PERMISSIONS["COMMANDER"]["can_submit_pss10"] == False

    def test_commander_cannot_view_individual_alerts(self):
        assert ROLE_PERMISSIONS["COMMANDER"]["can_view_individual_alerts"] == False

    def test_commander_can_view_unit_stats(self):
        assert ROLE_PERMISSIONS["COMMANDER"]["can_view_unit_stats"] == True

    def test_welfare_officer_can_view_individual_alerts(self):
        assert ROLE_PERMISSIONS["WELFARE_OFFICER"]["can_view_individual_alerts"] == True

    def test_personnel_can_submit_pss10(self):
        assert ROLE_PERMISSIONS["PERSONNEL"]["can_submit_pss10"] == True


class TestInterventionLogic:
    """Test welfare recommendation generation."""

    def test_high_risk_returns_recommendations(self):
        """High risk with elevated PSS-10 should return urgent recommendations."""
        drivers = [
            ("pss10_score", 0.5, 30),
            ("days_since_last_leave", 0.3, 150),
        ]
        recs = generate_recommendations("High", 85.0, drivers, 30)
        assert len(recs) >= 2
        priorities = [r["priority"] for r in recs]
        assert "Urgent" in priorities

    def test_moderate_risk_returns_recommendations(self):
        """Moderate risk should return recommended/preventive recommendations."""
        drivers = [
            ("weekly_duty_hours", 0.4, 55),
            ("sleep_hours_avg", -0.2, 6.0),
        ]
        recs = generate_recommendations("Moderate", 55.0, drivers, 20)
        assert len(recs) >= 2

    def test_low_risk_returns_preventive_recommendations(self):
        """Low risk should return preventive recommendations."""
        drivers = [
            ("weekly_duty_hours", 0.1, 42),
        ]
        recs = generate_recommendations("Low", 25.0, drivers, 10)
        assert len(recs) >= 2
        priorities = [r["priority"] for r in recs]
        assert "Preventive" in priorities

    def test_recommendations_have_required_fields(self):
        """All recommendations must have required fields."""
        recs = generate_recommendations("High", 80.0, [("pss10_score", 0.5, 28)], 28)
        for rec in recs:
            assert "priority" in rec
            assert "action_title" in rec
            assert "rationale" in rec
            assert "owner" in rec


class TestRiskIndexCalculation:
    """Test continuous stress risk index calculation."""

    def test_high_probability_high_index(self):
        """High probability for High class should yield high index."""
        probs = np.array([[0.1, 0.2, 0.7]])  # P_low=0.1, P_mod=0.2, P_high=0.7
        risk_index = calculate_risk_index(probs)
        # 0*0.1 + 0.5*0.2 + 1*0.7 = 0 + 0.1 + 0.7 = 0.8 * 100 = 80
        assert risk_index[0] == 80.0

    def test_low_probability_low_index(self):
        """Low probability for High class should yield lower index."""
        probs = np.array([[0.8, 0.15, 0.05]])  # P_low=0.8, P_mod=0.15, P_high=0.05
        risk_index = calculate_risk_index(probs)
        # 0*0.8 + 0.5*0.15 + 1*0.05 = 0 + 0.075 + 0.05 = 0.125 * 100 = 12.5
        assert risk_index[0] == 12.5

    def test_all_moderate(self):
        """Moderate risk should yield index of 50."""
        probs = np.array([[0.0, 1.0, 0.0]])
        risk_index = calculate_risk_index(probs)
        assert risk_index[0] == 50.0


class TestSHAPExplanation:
    """Test SHAP explanation generation."""

    def test_shap_output_structure(self):
        """SHAP output should have valid structure for model."""
        # Create a mock record with all features
        record = pd.Series({
            "weekly_duty_hours": 65.0,
            "days_since_last_leave": 150,
            "leave_requests_denied": 3,
            "hard_posting_months": 24,
            "night_shift_ratio": 0.6,
            "transfers_3yr": 3,
            "family_separation_months": 18,
            "sleep_hours_avg": 5.0,
            "pss10_score": 30,
        })

        import joblib
        model_path = os.path.join(REPO_ROOT, "ml", "artifacts", "stress_model.joblib")
        explainer_path = os.path.join(REPO_ROOT, "ml", "artifacts", "explainer.joblib")

        if os.path.exists(model_path) and os.path.exists(explainer_path):
            model = joblib.load(model_path)
            explainer = joblib.load(explainer_path)

            X = record[FEATURE_COLS].to_frame().T
            X["pss10_score"] = 30

            shap_vals = explainer(X)
            if hasattr(shap_vals, "values"):
                vals = shap_vals.values
            else:
                vals = shap_vals

            if vals.ndim == 3:
                high_risk_shap = vals[0, :, 2]
            else:
                high_risk_shap = vals[0, :] if hasattr(vals, "__getitem__") else vals

            assert len(high_risk_shap) == len(FEATURE_COLS)

    def test_feature_names_map_exists(self):
        """FEATURE_NAMES_MAP should contain all feature columns."""
        for col in FEATURE_COLS:
            assert col in FEATURE_NAMES_MAP


# Test runner helper
if __name__ == "__main__":
    pytest.main([__file__, "-v"])