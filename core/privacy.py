"""Privacy and Role-Based Access Control (RBAC) Governance.

Enforces cryptographic SHA-256 pseudonymization of military service IDs
and RBAC permission boundaries across Personnel, Commander, and Welfare Officer roles.
"""

import hashlib
from typing import Dict

DEFAULT_SALT = "CAPF_WELFARE_SALT_2026"

ROLE_PERMISSIONS: Dict[str, Dict[str, bool]] = {
    "PERSONNEL": {
        "can_submit_pss10": True,
        "can_view_own_feedback": True,
        "can_view_unit_stats": False,
        "can_view_individual_alerts": False,
    },
    "COMMANDER": {
        "can_submit_pss10": False,
        "can_view_own_feedback": False,
        "can_view_unit_stats": True,
        "can_view_individual_alerts": False,
    },
    "WELFARE_OFFICER": {
        "can_submit_pss10": False,
        "can_view_own_feedback": False,
        "can_view_unit_stats": True,
        "can_view_individual_alerts": True,
    },
}


def pseudonymize_id(service_number: str, salt: str = DEFAULT_SALT) -> str:
    """Generate a deterministic, privacy-preserving pseudonym token from a service number.

    Format: CAPF-XXXXXXXX (8-character uppercase hex digest).
    Raw service numbers are never stored in analytics/ML tables.
    """
    clean_id = str(service_number).strip().upper()
    payload = f"{salt}:{clean_id}".encode("utf-8")
    hash_digest = hashlib.sha256(payload).hexdigest()
    token_suffix = hash_digest[:8].upper()
    return f"CAPF-{token_suffix}"


def has_permission(role: str, permission: str) -> bool:
    """Check if the given role has permission to perform an action."""
    perms = ROLE_PERMISSIONS.get(role, {})
    return perms.get(permission, False)
