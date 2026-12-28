"""Compile reproducible, synthetic-only model results for offline phone use."""
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier, DMatrix
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.pss10 import PSS10_QUESTIONS
from ml.train_model import FEATURE_COLS, FEATURE_NAMES_MAP, TIER_MAP

out = ROOT / "web"
df = pd.read_csv(ROOT / "data/synthetic_hrms.csv")
assert len(df) == df.pseudo_id.nunique() == 240
y = df.risk_tier.map(TIER_MAP)
train, test = train_test_split(df.index, stratify=y, test_size=0.2, random_state=42)
median = float(df.loc[train, "pss10_score"].median())
features = df[FEATURE_COLS].fillna({"pss10_score": median})
model = XGBClassifier(n_estimators=300, max_depth=5, learning_rate=.05,
                      subsample=.85, colsample_bytree=.85, random_state=42, n_jobs=2)
model.fit(features.loc[train], y.loc[train])
pred = model.predict(features.loc[test])
cm = confusion_matrix(y[test], pred)
# Precompute the 41 possible survey totals only for the booth profile.
profile = df.index[df.pseudo_id == "CAPF-FC6E214C"][0]
variants = pd.concat([features.loc[[profile]]] * 41, ignore_index=True)
variants.pss10_score = np.arange(41)
batch = pd.concat([features, variants], ignore_index=True)
probs = model.predict_proba(batch)
dm = DMatrix(batch)
contrib = model.get_booster().predict(dm, pred_contribs=True)[:, 2, :]
margin = model.get_booster().predict(dm, output_margin=True)[:, 2]
assert np.allclose(contrib.sum(axis=1), margin, atol=0.0001)
def estimate(i):
    return dict(score=round(float(probs[i] @ [0, 50, 100])), tier=int(probs[i].argmax()),
                shap=contrib[i, :-1].astype(float).round(4).tolist())

# A retrospective scenario, separate from fitting and evaluation. Vary rolling
# weekly hours and nights, count back to the last leave, and keep the baseline
# monthly survey fixed. Never rebuild these points from a booth submission.
rng = np.random.default_rng(42)
change = rng.uniform(-9, 14, len(df))
phase = rng.uniform(0, 2*np.pi, len(df))
past = []
for age in range(29, 0, -1):
    frame = features.copy()
    delta = -change * age/29 + 2.5*(np.sin(phase+age/3)-np.sin(phase))
    frame["weekly_duty_hours"] = (features.weekly_duty_hours + delta).clip(38, 76).round(1)
    frame["night_shift_ratio"] = (features.night_shift_ratio + delta/100).clip(0, .85).round(2)
    # Where the synthetic leave date falls in the window, assume a 60-day
    # gap to the preceding leave. Rows before that date are illustrative too.
    frame["days_since_last_leave"] = features.days_since_last_leave - age
    frame.loc[frame.days_since_last_leave < 0, "days_since_last_leave"] += 60
    past.append(frame)
scenario = pd.concat(past, ignore_index=True)
indices = np.rint(model.predict_proba(scenario) @ [0, 50, 100]).astype(int).reshape(29, -1).T
hours = scenario.weekly_duty_hours.to_numpy().reshape(29, -1).T
assert indices.shape == hours.shape == (240, 29)
assert list(FEATURE_NAMES_MAP) == FEATURE_COLS
rows = [dict(id=r.pseudo_id, unit=r.company.split()[0], hours=r.weekly_duty_hours,
             leave=r.days_since_last_leave, denied=r.leave_requests_denied, sleep=r.sleep_hours_avg,
             night=r.night_shift_ratio, transfers=r.transfers_3yr, posting=r.hard_posting_months,
             separation=r.family_separation_months, training=(i * 7 % 6) * 2,
             priorScores=indices[i].tolist(), priorHours=hours[i].tolist(),
             split="test" if i in test else "train",
             pss=None if pd.isna(r.pss10_score) else int(r.pss10_score),
             **estimate(i)) for i,r in df.iterrows()]
data = dict(rows=rows, profile=rows[profile]['id'], variants=[estimate(len(rows)+i) for i in range(41)],
            questions=[q["text"] for q in PSS10_QUESTIONS], fields=list(FEATURE_NAMES_MAP.values()),
            median=median, matrix=cm.tolist(), f1=round(f1_score(y[test],pred,average="macro"),3))
(out / "sample.json").write_text(json.dumps(data, separators=(',',':')), encoding="utf-8")
print(cm, data["f1"], median)
for size in (192,512):
    icon = Image.new("RGB", (size,size), "#173e34")
    draw = ImageDraw.Draw(icon)
    for y0,fill in [(24,"#fbf5de"),(46,"#eac46a")]:
        draw.polygon([(int(x*size/100),int((y0+dy)*size/100)) for x,dy in
                      [(18,17),(50,0),(82,17),(82,31),(50,14),(18,31)]],fill)
    icon.save(out/f"icon-{size}.png")
