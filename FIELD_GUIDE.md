# SAHAYAK AI | Decision, evidence and deployment gaps

**Can a unit make time for recovery without disclosing a volunteer’s answers to command or reducing scheduled coverage?** In this prototype the decision is whether a supervisor should review a different distribution of company shifts. A welfare conversation is always a separate choice.

The supplied challenge is *AI-Based Predictive Personnel Stress and Welfare Monitoring System for Uniformed Forces*. The submission includes the problem statement, but no point weights. We assume the judges will look for a working intervention, individual dignity, verifiable constraints and honest evidence. The table below maps the brief to demonstrations rather than predicting a competition score.

## Challenge mapping

| Requirement | What the judge can verify | Remaining gap |
| --- | --- | --- |
| Voluntary mobile assessment | Skip all checks, request a conversation, leave sharing unchecked, clear private results | One fixed booth profile. No identity enrollment or real contact channel |
| Authorized biometrics | Camera and voice ask first, reject weak input and offer a labeled sample. Reaction timing stays local | No clinical thresholds, calibrated sensor accuracy or field authorization |
| Organizational indicators | Inspect leave, hard posting, transfers, sleep, separation, training and hours. Import four company averages into the planner | Training hours are simulated context. The model never uses them. No live HRMS |
| Behavioral analytics | Compare the 30 model points and 14-day change with a separate sustained-duty flag | Earlier workloads are simulated. There are no observed future outcomes or validated burnout labels |
| Transparent triage | Inspect a missing survey, a high-tier prediction, signed SHAP values and the alert rationale | SHAP explains model behavior. Correlated inputs prevent causal interpretation |
| Human intervention | A request remains visible even at a low score. Mark outreach, filter follow-ups, close and reopen via a new request | The log records a simulation. Staffing, deadlines and escalation require an actual welfare service |
| Commander planning | Change the cap or lock a company. Check seven daily balances, review added workload, export and undo | Aggregates cannot verify individual rest, qualifications or travel time |
| Privacy and access | Set a passphrase, leave Welfare and try to return. Inspect the exported aggregate CSV | Anyone can switch demo roles. The protected inbox is local, with no organization-backed authentication, origin verification or tamper-resistant audit trail |
| Audit and reliability | Inspect the confusion matrix, generation assumptions and rejection thresholds, then reload offline | No external validation, device certification or security accreditation |

## Changes after the first build

The original chart generated earlier scores from the latest prediction. Sharing a new survey could consequently rewrite apparent history. The current snapshot holds 29 prior predictions fixed. The initial roster screen asserted coverage in text. A separate check now recomputes daily totals and limits before any proposal is shown. The first inbox recorded actions without updating the visible queue for planned or started work. The queue now distinguishes follow-ups, closed cases and fresh requests. The initial test log did not verify track termination or keyboard-only responses. See the [verification log](VERIFICATION.md) for the updated checks.

## Architecture and data flow

| Stage | Input and processing | Where it goes |
| --- | --- | --- |
| Offline preparation | [Synthetic generator](data/generate_data.py) → [240-row CSV](data/synthetic_hrms.csv) → [Python model and TreeSHAP](scripts/prepare.py) | The static sample and model outputs ship inside the app. Never package actual personnel records |
| Laptop and phone | [Loopback server](server.mjs) with [browser cache](web/sw.js), or [Android asset host](android/MainActivity.java) | Both use the same local interface. No cross-device synchronization |
| Private session | [Sensor processing](web/signal.mjs), optional questionnaire and reaction task | Captures are transient. Results live in the current view. Closing Check-in or clearing the session removes the private summaries. A previously submitted request remains in the inbox |
| Handoff | A token, request flag, timestamp and optional survey total with sample marker | [Local inbox](web/vault.mjs) holds events in memory or encrypted device storage. The officer sees prior synthetic context even if no new total is shared |
| Triage | A shared total selects a precomputed variant. Workload persistence uses only duty hours | [Case logic](web/engine.mjs) and the Welfare screen. Separate log entries contain the token, chosen action, status and time |
| Planning | Company counts, mean hours, leave gaps, limits and the sample roster | [Planner and independent checks](web/engine.mjs) → review table → aggregate CSV. Training is context. The planner does not read survey, sensor or case data |

The Android build contains all synthetic records even when a role hides them on screen. In a field architecture, separate the command reporting service from the protected welfare service. Authenticate every request, exchange only approved aggregates and refuse small cohorts. Manage identity linkage in a separate authorized service. Document data ownership, purpose, consent withdrawal, access review and deletion before accepting real data.

## How to challenge the model

The generator adds noise to seven normalized components. The weights are 25% duty, 20% leave interval, 15% denied leave, 15% hard posting, 12% sleep, 8% survey and 5% night duty. The tiers use the full synthetic sample’s 50th and 82nd percentiles. This creates a dependency across the test and training labels. The model also sees the component inputs and the generator clusters posting conditions by company. A random profile split therefore tests how closely the classifier reproduces this generator. It cannot measure early detection on a new unit.

The classifier uses nine features, adding transfer count and family separation to the seven above. The split is stratified with seed 42. The generator treats an absent survey as 16 when assigning labels. The classifier substitutes 18, the training median, for missing scores. Of 240 records, 37 lack a survey. SHAP values are signed high-tier margin contributions and are not percentage points. The index weights predicted class probabilities at 0, 50 and 100.

The [preparation script](scripts/prepare.py) simulates 29 earlier rolling-duty snapshots for each token using a fixed seed, changing duty, night share and leave interval. A 60-day preceding leave cycle is assumed where needed. The other baseline features remain fixed. Earlier predictions are computed with the fitted classifier, outside training and test metrics. A new check-in can change only today’s endpoint. The distinct sustained-load flag counts at least ten of the last fourteen daily estimates over 55 weekly hours. These overlapping windows are correlated. Neither that threshold nor the survey review threshold is clinical.

## Ranked next work for a CAPF pilot

These are design priorities, with qualitative feasibility and privacy estimates. No benefits have yet been measured. Real-data testing requires ethics, legal, clinical and information-security approval, managed identities, independent complaint handling and a non-digital support option.

| Rank | Proposed work | Benefit to measure | Feasibility | Privacy exposure |
| --- | --- | --- | --- | --- |
| 1 | Rehearse a staffed, confidential handoff with synthetic requests and multilingual volunteers | Missed requests, time to first offer, understanding of consent | High | Low with synthetic cases |
| 2 | Compare proposed rosters with supervisor plans in shadow mode | Repeat nights, leave fulfillment, individual rest violations and coverage gaps | Medium | Moderate with staff scheduling records |
| 3 | Pilot authenticated, separated services with one consenting unit after approvals | Unauthorized visibility, withdrawal completion, loss of requests across shifts | Medium | High with real welfare records |
| 4 | Compare simple workload rules and the classifier prospectively across time and units | Misses, false alarms, calibration, officer capacity and disparities | Medium to low | High |
| 5 | Validate optional sensors independently against references on representative devices | Rejection rates and errors across lighting, skin tones, glasses, noise and languages | Low | High |

Start with a CAPF welfare lead, a scheduling supervisor, a participant representative and an independent reviewer. Predefine outcomes and a review period. Compare against usual practice without allowing experimental predictions to affect duty. Pause on privacy incidents, missed requests or signs of coercion. Only consider additional workforces after independent review of the CAPF pilot.

## How to explain the evidence

| What a judge sees | Where it comes from |
| --- | --- |
| 2,500 personnel and 12 stations in Audit | Published Indian Army campaign figures. No individual records from that campaign enter this app. |
| A tap time or memory score | This device in this session. Screen latency and practice matter. |
| Camera and voice metrics | Local capture when allowed, or an explicitly simulated sample. No saved audio or video. |
| Bravo’s duty history and the trend | A synthetic HR row and generated history. The model and explanatory values were calculated offline. |
| A button that changes Charlie's shifts | A company scheduling proposal based on aggregate constraints, independent of the volunteer’s results. |

## How a real unit could verify identity

The app has two fictional signed cards. **Check demo ID** verifies an ECDSA signature and compares the selected number and active profile with the signed fields. A copied card could pass. The test issuer and cards are bundled together for the exercise. There is no outside trust anchor or personnel directory.

In a pilot, an authorised officer would verify the individual in person against their service ID and an approved current unit register. Enrol a passkey against the verified account and verify a fresh challenge with user verification at sign-in. Separately authorise the officer, location and purpose of each access. Keep the service number mapping in a restricted directory. Use a random welfare token elsewhere. Support loss reporting, revocation, supervised recovery and role expiry on transfer. This is a design proposal. See [NIST guidance on identity proofing and verification](https://pages.nist.gov/800-63-4/sp800-63a/proofing/).

## Source notes for the panel

The [Ministry of Defence response to Lok Sabha question 4199](https://sansad.in/getFile/lsapps/loksabhaquestions/annex/183/AU4199_Yk707e.pdf?source=lsapps) describes an Indian Army wellness campaign from August to December 2023 and existing support measures. The sample battalion is wholly fictional.

The opening uses the [Indian Army insignia](https://commons.wikimedia.org/wiki/File:Indian_Army_Insignia.svg) via Wikimedia Commons. The US Army images show a [9th Assam Regiment briefing](https://commons.wikimedia.org/wiki/File:An_Indian_Soldier_from_9th_Assam_Regiment_explains_HADR,_humanitarian_assistance_and_disaster_relief,_operations_in_a_high-altitude_environment_during_Exercise_Yudh_Abhyas_22.jpg) and [participants in Auli](https://commons.wikimedia.org/wiki/File:US_and_Indian_Soldiers_spend_time_together_during_the_opening_ceremony_of_Exercise_Yudh_Abhyas_22_in_Auli,_India.jpg) at Exercise Yudh Abhyas 2022. The people pictured have no connection to any assessment. This is an independent student prototype with no official endorsement.

The [Ministry of Home Affairs response to Lok Sabha question 2647](https://sansad.in/getFile/lsapps/loksabhaquestions/annex/186/AU2647_7gfb5z.pdf?source=lsapps#page=3) provides context and force-level counts, without establishing causes. [Carnegie Mellon’s scale guidance](https://www.cmu.edu/dietrich/psychology/stress-immunity-disease-lab/scales/) describes the limits of PSS interpretation and the permission request process. The project uses the questionnaire already supplied in the repository. Confirm permissions for the intended use. [Research on rPPG measurement conditions](https://pubmed.ncbi.nlm.nih.gov/34960451/) and [voice-based judgments](https://pubmed.ncbi.nlm.nih.gov/33302780/) motivate caution. Neither study validates this app.

**What the prototype demonstrates** is a reviewable redistribution of night duty that preserves all seven daily shift and leave totals while keeping personal check-ins out of the scheduling calculation.
