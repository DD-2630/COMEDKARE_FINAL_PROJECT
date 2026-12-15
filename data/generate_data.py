"""Synthetic CAPF HRMS & Wellness Data Generator for SAHAYAK-AI.

Generates 240 realistic personnel records across 4 companies (Alpha, Bravo, Charlie, Delta)
and 3 posting zones (Peace, Semi-Field, Hard / High-Altitude).
Charlie Coy is calibrated to exhibit higher operational strain than Alpha Coy.
Produces data/synthetic_hrms.csv and populates data/welfare.db.
"""

import os
import sys
import numpy as np
import pandas as pd

# Add repo root to Python path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from core.privacy import pseudonymize_id
from core.database import save_personnel_records, init_db

DATA_DIR = os.path.join(REPO_ROOT, "data")
CSV_PATH = os.path.join(DATA_DIR, "synthetic_hrms.csv")
DB_PATH = os.path.join(DATA_DIR, "welfare.db")


def generate_capf_dataset(n_samples: int = 240, random_seed: int = 42) -> pd.DataFrame:
    """Generate 240 realistic synthetic CAPF personnel records."""
    np.random.seed(random_seed)

    records = []
    companies = ["Alpha Coy", "Bravo Coy", "Charlie Coy", "Delta Coy"]
    samples_per_coy = n_samples // len(companies)

    for coy_idx, company in enumerate(companies):
        for i in range(samples_per_coy):
            global_id_num = coy_idx * samples_per_coy + i + 1
            raw_service_num = f"CAPF-2024-{global_id_num:04d}"
            pseudo_id = pseudonymize_id(raw_service_num)

            if company == "Alpha Coy":
                # Peace deployment: lower duty, good rest, low stress
                posting_zone = "Peace"
                duty_hours = float(np.clip(np.random.normal(43.0, 2.5), 38.0, 50.0))
                days_leave = int(np.clip(np.random.normal(32, 12), 10, 75))
                denied_leaves = int(np.clip(np.random.poisson(0.15), 0, 1))
                hard_months = int(np.clip(np.random.uniform(0, 4), 0, 6))
                night_ratio = float(np.clip(np.random.normal(0.12, 0.04), 0.0, 0.25))
                transfers = int(np.clip(np.random.poisson(0.7), 0, 2))
                family_sep = int(np.clip(np.random.normal(2.0, 1.5), 0, 6))
                sleep_hours = float(np.clip(np.random.normal(7.3, 0.4), 6.5, 8.5))
                pss10_raw = int(np.clip(np.random.normal(10.5, 3.0), 4, 18))

            elif company == "Bravo Coy":
                # Semi-Field deployment: moderate workload
                posting_zone = "Semi-Field"
                duty_hours = float(np.clip(np.random.normal(51.5, 3.5), 44.0, 60.0))
                days_leave = int(np.clip(np.random.normal(78, 22), 25, 135))
                denied_leaves = int(np.clip(np.random.poisson(0.7), 0, 3))
                hard_months = int(np.clip(np.random.normal(9, 4), 0, 18))
                night_ratio = float(np.clip(np.random.normal(0.32, 0.08), 0.12, 0.50))
                transfers = int(np.clip(np.random.poisson(1.5), 0, 3))
                family_sep = int(np.clip(np.random.normal(7.0, 2.5), 1, 14))
                sleep_hours = float(np.clip(np.random.normal(6.3, 0.5), 5.2, 7.4))
                pss10_raw = int(np.clip(np.random.normal(17.5, 3.5), 10, 26))

            elif company == "Charlie Coy":
                # Hard / High-Altitude deployment: intense duty, high fatigue, long separation
                posting_zone = "Hard / High-Altitude"
                duty_hours = float(np.clip(np.random.normal(66.5, 3.8), 56.0, 76.0))
                days_leave = int(np.clip(np.random.normal(168, 30), 95, 260))
                denied_leaves = int(np.clip(np.random.poisson(2.1), 1, 5))
                hard_months = int(np.clip(np.random.normal(25, 5), 12, 36))
                night_ratio = float(np.clip(np.random.normal(0.58, 0.10), 0.35, 0.85))
                transfers = int(np.clip(np.random.poisson(2.6), 1, 5))
                family_sep = int(np.clip(np.random.normal(16.5, 3.5), 8, 24))
                sleep_hours = float(np.clip(np.random.normal(4.7, 0.45), 4.0, 5.8))
                pss10_raw = int(np.clip(np.random.normal(29.5, 3.8), 21, 38))

            else:  # Delta Coy
                # Mixed Semi-Field / Peace rotation
                posting_zone = "Semi-Field" if (i % 2 == 0) else "Peace"
                duty_hours = float(np.clip(np.random.normal(49.0, 5.0), 38.0, 64.0))
                days_leave = int(np.clip(np.random.normal(62, 28), 15, 150))
                denied_leaves = int(np.clip(np.random.poisson(0.5), 0, 2))
                hard_months = int(np.clip(np.random.normal(6, 5), 0, 20))
                night_ratio = float(np.clip(np.random.normal(0.26, 0.10), 0.05, 0.55))
                transfers = int(np.clip(np.random.poisson(1.2), 0, 4))
                family_sep = int(np.clip(np.random.normal(5.5, 3.5), 0, 15))
                sleep_hours = float(np.clip(np.random.normal(6.5, 0.6), 4.8, 8.0))
                pss10_raw = int(np.clip(np.random.normal(15.0, 4.5), 6, 27))

            # ~85% response rate for voluntary PSS-10
            has_pss10 = (np.random.rand() < 0.85)
            pss10_val = pss10_raw if has_pss10 else None

            # Calculate continuous latent risk components (0.0 to 1.0 each)
            norm_duty = (duty_hours - 38.0) / (76.0 - 38.0)
            norm_leave = (days_leave - 10.0) / (260.0 - 10.0)
            norm_denied = denied_leaves / 5.0
            norm_hard = hard_months / 36.0
            norm_night = night_ratio / 0.85
            norm_transfers = transfers / 5.0
            norm_sep = family_sep / 24.0
            norm_sleep = (8.5 - sleep_hours) / (8.5 - 4.0)
            effective_pss = float(pss10_raw) if pss10_val is not None else 16.0
            norm_pss = (effective_pss - 4.0) / (38.0 - 4.0)

            # Weighted linear composite score - stronger weights on key stressors
            composite = (
                0.25 * norm_duty +
                0.20 * norm_leave +
                0.15 * norm_denied +
                0.15 * norm_hard +
                0.12 * norm_sleep +
                0.08 * norm_pss +
                0.05 * norm_night
            )

            # Add minimal Gaussian noise for realism
            noise = np.random.normal(0.0, 0.01)
            raw_risk = np.clip(composite + noise, 0.0, 1.0) * 100.0

            # Determine dominant stress driver for personnel record
            driver_dict = {
                "Excessive Duty Hours": norm_duty,
                "Leave Backlog": norm_leave,
                "Denied Leave Requests": norm_denied,
                "Hard Posting Duration": norm_hard,
                "Severe Sleep Deficit": norm_sleep,
                "Elevated PSS-10 Score": norm_pss,
                "High Night Shift Burden": norm_night,
                "Extended Family Separation": norm_sep,
            }
            top_driver = max(driver_dict, key=driver_dict.get)

            records.append({
                "pseudo_id": pseudo_id,
                "company": company,
                "posting_zone": posting_zone,
                "weekly_duty_hours": round(duty_hours, 1),
                "days_since_last_leave": int(days_leave),
                "leave_requests_denied": int(denied_leaves),
                "hard_posting_months": int(hard_months),
                "night_shift_ratio": round(night_ratio, 2),
                "transfers_3yr": int(transfers),
                "family_separation_months": int(family_sep),
                "sleep_hours_avg": round(sleep_hours, 1),
                "pss10_score": pss10_val,
                "_raw_risk": raw_risk,
                "top_driver": top_driver,
            })

    df = pd.DataFrame(records)

    # Calibrate risk_tier to roughly 50% Low, 32% Moderate, 18% High
    # 50th percentile threshold = Low/Moderate cutoff
    # 82nd percentile threshold = Moderate/High cutoff
    p50 = float(np.percentile(df["_raw_risk"], 50.0))
    p82 = float(np.percentile(df["_raw_risk"], 82.0))

    def assign_tier_and_rescaled_score(row):
        raw = row["_raw_risk"]
        if raw < p50:
            tier = "Low"
            # Map [min_val, p50] -> [5.0, 34.9]
            score = 5.0 + (raw / p50) * 29.9
        elif raw < p82:
            tier = "Moderate"
            # Map [p50, p82] -> [35.0, 64.9]
            score = 35.0 + ((raw - p50) / (p82 - p50)) * 29.9
        else:
            tier = "High"
            # Map [p82, max_val] -> [65.0, 96.0]
            max_raw = max(df["_raw_risk"])
            ratio = (raw - p82) / max(max_raw - p82, 0.001)
            score = 65.0 + ratio * 31.0
        return pd.Series([round(score, 1), tier], index=["risk_score", "risk_tier"])

    score_tier_df = df.apply(assign_tier_and_rescaled_score, axis=1)
    df["risk_score"] = score_tier_df["risk_score"]
    df["risk_tier"] = score_tier_df["risk_tier"]
    df = df.drop(columns=["_raw_risk"])

    return df


def main():
    """Generate synthetic HRMS data, save to CSV, and seed SQLite database."""
    print("=" * 60)
    print("SAHAYAK-AI: Generating Realistic Synthetic CAPF Dataset")
    print("=" * 60)

    os.makedirs(DATA_DIR, exist_ok=True)
    df = generate_capf_dataset(n_samples=240, random_seed=42)

    # Save to CSV
    df.to_csv(CSV_PATH, index=False)
    print(f" Saved {len(df)} records to: {CSV_PATH}")

    # Seed SQLite Database
    init_db(DB_PATH)
    count = save_personnel_records(df, DB_PATH)
    print(f" Seeded {count} records into SQLite: {DB_PATH}")

    # Print summary statistics
    tier_counts = df["risk_tier"].value_counts(normalize=True) * 100
    print("\nRisk Tier Distribution:")
    for tier in ["Low", "Moderate", "High"]:
        pct = tier_counts.get(tier, 0.0)
        cnt = (df["risk_tier"] == tier).sum()
        print(f"  - {tier:8s}: {cnt:3d} ({pct:.1f}%)")

    print("\nCompany vs Risk Tier Breakdown:")
    ct = pd.crosstab(df["company"], df["risk_tier"])
    print(ct)

    print("\nDataset generation completed successfully.")


if __name__ == "__main__":
    main()
