# SAHAYAK-AI Demo Script: 5-Minute Mentor Presentation Flow

## Minute 0-1: The CAPF Crisis & Why Reactive Systems Fail
- **Problem:** Uniformed personnel face high occupational stress (extended deployments, long hours, family separation). Current welfare systems fail because they're **reactive** - only detecting crises after they occur.
- **Data Point:** 143 CAPF suicides in 2020, 157 in 2021, 136 in 2022, 71 by mid-2023 (Sharma et al., DOI `10.51470/JEZ.2024.27.2.1977`).
- **Root Cause:** 
  1. **Reactive Blindness:** Distress detected only after crises
  2. **Stigma & Underreporting:** 60% of personnel avoid care due to stigma (PMC12768002)
  3. **Black-Box Distrust:** Welfare officers won't act on opaque AI scores
  4. **Disconnected Workflows:** HR workload data siloed from mental wellness check-ins

## Minute 1-2: Live Jawan PSS-10 Self-Check-In
- **Mobile Interface:** Secure 3-column layout simulating smartphone screen
- **Privacy First:** Service number → instantly shows **SHA-256 Pseudonymous Token** (`CAPF-XXXXXXXX`)
  - *Critical reassurance:* "Your identity is hashed before storage. Your Commander never sees your individual answers."
- **Action:** Jawan submits 10-question PSS-10 scale (0-4 Likert)
- **Outcome:** Instant ML prediction + self-care guidance with animated stress meter

## Minute 2-3: Commander View - Aggregated Readiness Dashboard
- **Privacy Lock Banner:** "Strict RBAC Enforced: Individual identities, tokens, and PSS-10 responses are hidden from Command. Showing aggregated company-level trends only for proactive workload balancing."
- **KPI Cards:** Total Personnel Monitored, Force Readiness (%), High-Risk Unit Concentration, Avg Weekly Duty Hours
- **Visuals:**
  1. **Company Stress Heatmap:** Alpha (Peace) vs. Charlie (Hard/High-Altitude) stress distribution
  2. **Operational Load Chart:** Duty hours vs. days since last leave
  3. **Posting Zone Comparison:** Peace vs. Semi-Field vs. Hard/High-Altitude risk
- **Actionable Insight:** Auto-flags highest-strain company (Charlie Coy) for macro-level roster rotation

## Minute 3-4: Welfare Officer Triage & Intervention
- **Alert Queue:** Filter by risk tier, company, and counselor request
- **Case Inspector:** 
  - Left: Risk Index gauge + HR snapshot (duty hours, leave gap, PSS-10 score)
  - Right: **SHAP Explanation Bar Chart** (red = risk-pushing, green = protective factors)
  - Below: **Non-Punitive Recommendations** with priority/rationale/owner cards
- **Action:** Log intervention (e.g., "Scheduled counseling session") → status updates to "Outreach Initiated" in SQLite

## Minute 4-5: System Audit & Research Validation
- **Metrics Dashboard:** 
  - **Accuracy > 80%** 
  - **High-Risk Recall > 80%** (critical for safety)
  - Confusion Matrix with smooth transitions
  - Global SHAP Feature Importance (red/green diverging colors)
- **Research References:** 
  - Sharma et al. 2024 (suicide statistics)
  - PMC12768002 (stigma data)
  - PMC3532328 (anonymous disclosure)
  - Cohen et al. 1983 (PSS-10 validation)
  - SHAP explanations (Mittal et al. 2022; Kahfi et al. 2025)
- **Q&A Prep:** Handle common questions about privacy, false negatives, and deployment readiness

**Demo Tip:** Use `st.plotly_chart(..., transition={'duration': 500, 'easing': 'cubic-in-out'})` for smooth visual transitions. All animations use CSS `fadeSlideUp` with staggered delays (0.05s-0.24s) for professional polish.