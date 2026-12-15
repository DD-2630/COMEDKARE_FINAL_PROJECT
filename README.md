# SAHAYAK-AI: Predictive Personnel Stress & Welfare Monitoring System

**A Privacy-First, Explainable ML Dashboard for CAPF Welfare Officers**

> Run with: `streamlit run app.py`

---

## 🎯 Mission

Uniformed personnel (CRPF, BSF, CISF, ITBP, SSB, Assam Rifles, Armed Forces) face high occupational stress from extended deployments, long duty hours, leave backlogs, and family separation. Current welfare systems fail due to:

1. **Reactive Blindness** – Distress detected only after crises (143 CAPF suicides reported in Sharma et al. 2024)
2. **Stigma & Underreporting** – ~60% of military personnel avoid care due to stigma
3. **Black-Box Distrust** – Welfare officers won’t act on opaque AI scores
4. **Disconnected Workflows** – HR workload logs siloed from mental wellness check-ins

SAHAYAK-AI solves all four via four tightly coupled modules.

---

## 🧩 Architecture

```
sahayak-ai/
├── app.py                    # Main Streamlit dashboard
├── CLAUDE.md                 # Development instructions
├── README.md                 # This file
├── DEMO_SCRIPT.md            # 5-minute demo presentation
├── requirements.txt          # Python dependencies
├── data/
│   ├── generate_data.py      # Synthetic CAPF HRMS generator
│   ├── synthetic_hrms.csv    # 240 personnel records (auto-generated)
│   └── welfare.db            # SQLite database (auto-initialized)
├── ml/
│   ├── train_model.py        # XGBoost/SHAP training script
│   └── artifacts/
│       ├── stress_model.joblib   # Trained classifier
│       ├── explainer.joblib      # SHAP explainer
│       └── metrics.json          # Model performance metrics
├── core/
│   ├── __init__.py
│   ├── privacy.py              # SHA-256 pseudonymization + RBAC
│   ├── pss10.py                # Validated PSS-10 scale
│   ├── interventions.py        # SHAP-to-welfare recommendation engine
│   └── database.py             # SQLite CRUD layer
└── tests/
    └── test_smoke.py           # Automated verification suite
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- pip

### Installation

```bash
pip install -r requirements.txt
```

### Data Generation

```bash
python data/generate_data.py
```

### Model Training

```bash
python ml/train_model.py
```

### Run the Dashboard

```bash
streamlit run app.py
```

---

## 👥 Four Role Views

### 1. Personnel (Jawan) — Mobile Self-Check-In
- Enter service number → generates **SHA-256 pseudonymized token**
- Complete 10-item PSS-10 stress scale
- View private feedback and risk score
- Request confidential counselor callback

### 2. Commander — Unit Readiness Dashboard (Aggregated Only)
- **Privacy Lock Banner** ensures individual identities hidden
- 4 KPI cards: Total Personnel, Force Readiness %, High-Risk Unit, Avg Duty Hours
- Company stress distribution heatmap
- Operational load vs. leave backlog chart
- Posting zone risk comparison
- Actionable insights for roster rotation

### 3. Welfare Officer — Pseudonymized Triage & Alerts
- Filter by risk tier, company, counselor request
- Priority alert queue table
- Interactive case inspector with:
  - Risk index gauge (0-100)
  - HR workload snapshot
  - **SHAP explanation bar chart** (red = risk factors, green = protective)
  - Auto-generated recommendations
  - Intervention logging

### 4. System Audit — ML Performance & Research
- Model accuracy, macro F1, **high-risk recall**
- Confusion matrix visualization
- Global SHAP feature importance
- Verified research references

---

## 🔐 Privacy Design

| Feature | Implementation |
|---------|---------------|
| Identity Protection | SHA-256 hash with domain salt → `CAPF-XXXXXXXX` format |
| RBAC Enforcement | `ROLE_PERMISSIONS` dictionary controls view access |
| No Raw IDs in Analytics | All ML tables use `pseudo_id` only |
| Aggregated Commander View | Individual tokens hidden; only company-level stats |

---

## 📊 Model Performance

| Metric | Value | Target |
|--------|-------|--------|
| Accuracy | 89.58% | >80% |
| Macro F1 | 0.897 | — |
| High-Risk Recall | 100% | >80% |
| High-Risk Precision | 90% | — |

---

## 🧪 Testing

```bash
pytest tests/test_smoke.py
```

---

## 📚 Research References

- Sharma, Kesar & Zehra (2024). DOI:10.51470/JEZ.2024.27.2.1977
- PMC12768002 – Military stigma & mental health care seeking
- PMC3532328 – Anonymous forms increase PTSD disclosure 3×
- PMC12006935 – Data protection distrust in military
- Mittal et al. (2022) – SHAP for explainable healthcare AI
- Cohen et al. (1983) – Original PSS-10 validation

---

## 🛡️ Scope Guardrails

This prototype intentionally does **NOT** include:
- Separate React/Node frontend
- FastAPI microservices
- External LLM APIs (OpenAI/Gemini)
- Clinical chatbots
- IoT/smartwatch connectors
- Docker/Kubernetes configurations

---

## 🤝 Attribution

Co-Authored-By: Claude Code <noreply@anthropic.com>