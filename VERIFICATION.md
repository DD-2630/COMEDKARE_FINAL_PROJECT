# SAHAYAK AI | Verification and pilot plan

## Version 2.0 checks

| Check | Observed result |
| --- | --- |
| Python 3.12, prior repository smoke suite | 22 passed. The historical pickled model emits a cross-version XGBoost warning. The Android build never loads this pickle. |
| Node 26, field suite | Nine passed. Covers signed demo card match, mismatch and modified claims, aggregate CSV schema rejection, survey extremes and omissions, 41 possible totals with unchanged historical points, synthetic profiles, SHAP arrays, 448 constraint combinations, coverage checks, pulse and pitch. |
| Browser | Chrome with simulated devices, no external requests observed during the final integration test. Cached reload worked after switching Chrome to offline mode. |
| Keyboard | Used Tab, Enter, Space and Escape to switch view, complete all ten answers, check the default sharing choice and clear results. |
| Layout | Loaded all four views at 320, 390, 768 and 1280 CSS pixels without page-level horizontal overflow. Inspected phone and desktop screenshots. |
| Booth sequence | The aggregate CSV matched the template. Preview, daily checks, undo, impossible cap, fixed-company conflict, no-change case, export, simulated signals, sharing, outreach, close, missing survey, passphrase setup, wrong passphrase rejection, encrypted reload, reset and a five-target reaction test with an early tap passed. |
| Camera and microphone | Local camera model initialized offline. The fake camera lacked a face and correctly withheld a pulse. Mock permission denial displayed a fallback. The test checked native track states after timeouts, cancel, delayed permission, simulated disconnect, background and pagehide. The Android entry view was tested in Chrome with a stub bridge. A generated 1.2 Hz signal produced 72 BPM and a 185 Hz sine recovered pitch within 1 Hz. |
| Android | Built for API 26+ targeting 35. Android signature verification passed v2 and v3. All 28 bundled web files matched the tested sources by SHA-256. Manifest requests camera and microphone, with no Internet permission. |
| Interactive checks | Chrome automation confirmed role arrows, theme toggling, a valid and mismatched card, all eight colour responses, all three memory rounds, a full 30-second breathing cycle, chart rendering, session clearing and the handoff. |
| Touch | The 360 px touch emulator exposed a lost tap after a fast swipe. After the horizontal gesture fix, fast and normal swipes both passed. The same test confirmed theme persistence, reduced motion and removal of private sample readings after an unshared handoff. Physical Android gestures remain untested. |
| PowerPoint | All ten slides have speaker notes. Native package and layout checks passed. The exported slides were reopened, rendered and visually reviewed. No test in desktop PowerPoint. |
| APK transfer | The helper returned an identical APK on loopback and rejected a request for a different file. No LAN listener is started by the laptop app. |

A real handset, a real face or voice, OS-level airplane mode, shooting conditions at the venue and actual Wi-Fi transfer were not tested. Rehearse once on your target device. The camera results are engineering estimates. Do not promise HRV, clinical stress or concealment detection. No third-party privacy, security or clinical validation has been performed.

## What was measured

Two Python rebuilds produced identical sample files, including 6,960 simulated prior predictions. The held-out split has 48 generated records. The model got 42 correct (87.5%), with macro F1 of 0.869. High-tier precision and recall were both 8/9. Only nine high-tier test profiles exist. Label generation and model inputs overlap. The result describes the synthetic distribution.

| Actual synthetic tier | Predicted low | Predicted moderate | Predicted high |
| --- | ---: | ---: | ---: |
| Low | 22 | 2 | 0 |
| Moderate | 2 | 12 | 1 |
| High | 0 | 1 | 8 |

The default proposal preserves daily day shift, night shift and leave totals. The duty table shows person-hours. Each block represents eight hours.

| Company | Nights before → after | Leave before → after | Hours before → after |
| --- | ---: | ---: | ---: |
| Alpha | 55 → 95 | 48 → 27 | 2,056 → 2,376 |
| Bravo | 99 → 87 | 35 → 44 | 2,360 → 2,264 |
| Charlie | 159 → 117 | 15 → 36 | 2,736 → 2,400 |
| Delta | 77 → 91 | 41 → 32 | 2,120 → 2,232 |
| Total | 390 → 390 | 139 → 139 | 9,272 → 9,272 |

**The defensible claim** is that a human reviewer can inspect a redistribution of concentrated night duty while preserving aggregate shift counts. It does not prove a change in psychological outcomes, individual scheduling feasibility or combat readiness.

See the [architecture, challenge mapping and ranked CAPF pilot priorities](FIELD_GUIDE.md) for the data assumptions and engineering gaps.

## Before real use

1. **Protect the participant.** Obtain independent ethics, clinical, legal and security review. Define consent, withdrawal, access review, retention, deletion and escalation pathways. Provide an equally accessible route to a human without assessment. Separate health records from command. Never use these scores in discipline, promotion or postings.
2. **Test a real workflow in shadow mode.** Provision authenticated personnel and officer roles. Use secure managed keys, device controls, role checks on every request, protected transport, audit logging and provenance checks for authorized HRMS feeds. Keep subject-to-token linkage in a separate trusted service. Do not place real records in the bundled dataset.
3. **Validate with volunteers.** Compare pulse estimates against a reference sensor under varied light, skin tones, movement, glasses and phone models. Measure rejection as well as error. Independently assess accessibility, language, device latency and sensor opt-out. Drop modalities that do not add reliable benefit.
4. **Evaluate longitudinally.** Define outcomes with welfare professionals, separate units and time periods across training and evaluation, compare against simple workload rules, and assess calibration, missed cases, false alarms and subgroup performance. Disable automated model-based triage if it adds harm or overloads officers.
5. **Measure the service.** Track time to first support offer, missed voluntary requests, officer workload, leave fulfillment and repeat night assignments. Require a supervisor to check qualifications, geography, rest periods and minimum staffing before considering any operational schedule.
