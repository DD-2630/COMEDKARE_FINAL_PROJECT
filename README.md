# SAHAYAK AI

**AI-Based Predictive Personnel Stress and Welfare Monitoring System for Uniformed Forces**

SAHAYAK AI uses an Indian Army scenario to demonstrate the uniformed forces welfare brief. A volunteer can ask to talk without taking a test. A welfare officer can review and track that request. A commander can rebalance a week of duty using company totals without accessing the volunteer's check-in.

## Version 2.0 downloads

[Android APK](dist/Sahayak.apk) · [APK checksum](dist/Sahayak.apk.sha256) · [PowerPoint with speaker notes](dist/SAHAYAK-AI.pptx) · [Complete offline booth kit](https://github.com/DD-2630/COMEDKARE_FINAL_PROJECT/raw/refs/heads/main/dist/Sahayak-Booth.zip)

For a two-person demo, use the same phone for Check-in and Welfare. Use a laptop for Commander. Devices work independently. The demo uses fictional personnel records and experimental sensor readings.

[Challenge mapping, architecture and gaps](FIELD_GUIDE.md) · [Master prompt](MASTER_PROMPT.md) · [Three-minute pitch and judge Q&A](DEMO_SCRIPT.md) · [Sample HR data](data/synthetic_hrms.csv) · [Checks and pilot plan](VERIFICATION.md)

## Run on a laptop

Use Node.js 22 or newer. From this directory run `node server.mjs` or double-click **Start Sahayak.cmd**. Open [Sahayak on localhost](http://127.0.0.1:4174). No npm install or internet connection is required to run the app. Use a recent Chrome browser. Wait for “Available offline” at the bottom before stopping the server and reloading. The server listens only on the laptop's loopback interface.

## Run on Android

The locally built **dist/Sahayak.apk** is a demonstration APK for Android 8 or later with a current Android System WebView. It is signed with a local test key. No store account, pairing or running laptop is required after installation.

1. Copy the APK to your own phone over USB and open it in Files. Alternatively, on a trusted private network, double-click **Send APK to phone.cmd** and scan the QR or use the printed address. The helper serves only the APK for ten minutes over local HTTP. Use USB if the hotspot, firewall or browser blocks it. Avoid public networks.
2. Confirm that the package is your local build. If Android asks, allow this file source only for this installation. Restore the setting afterward. This build is for demonstration on your own device.
3. Open Sahayak in airplane mode. Android starts on Check-in and the laptop starts on Commander. Try **Check-in → Camera check → Open check**. Grant camera or microphone access only when testing that feature. Permission denial, a dim room or a slow device can prevent measurements. **Use sample** runs visibly labeled simulated signals.
4. Use **Welfare** on the same device to see a request. Each device is independent. The laptop can show the same sample battalion while the phone handles the check-in.

The browser edition includes an installable manifest and local service worker. Phone browser installation would require a trusted HTTPS origin. Use the APK for an offline booth.

## Hand the phone to a judge

Open **Try a role** and swipe or use the arrows to select a scenario. The sun or moon toggles light and dark mode. **Demo → Replay intro** repeats the two-second introduction, which respects reduced motion. For the full walkthrough use [the three-minute script](DEMO_SCRIPT.md) and [the presentation](dist/SAHAYAK-AI.pptx).

**Check-in → Colour focus → My report** shows eight real response times and accuracy. Signal memory, the reaction test and a breathing break are also available. Choose **Request a conversation → Add to demo inbox → Hand to welfare officer** to switch roles on the same phone. This removes private results from the check-in screen. The officer can record outreach. The separate laptop runs the company-level planning exercise.

**Check demo ID** verifies a signed sample and its link to the active profile. It cannot verify the holder. Only fictional values are accepted. The public key and example cards ship in the app. Run `node scripts/issue-demo.mjs` only when reissuing the demo pair, then refresh the offline assets and rebuild Android.

## What to show

| View | Demonstration | What the result means |
| --- | --- | --- |
| Commander | Rebalance roster, change the nightly cap, lock a company, undo and export daily CSV | A constrained company-level allocation, subject to review |
| Check-in | Optional monthly PSS-10, camera pulse estimate, eye closure, voice features and five-target reaction task | Personal observations, with a separate opt-in to share a survey total |
| Welfare | Requests, risk alerts, 30-day sparklines, 14-day changes, SHAP explanations and logged actions | A demonstration queue for follow-up, with simulated history |
| Audit | Confusion matrix, precision, recall, macro F1 and limits | Errors on a small synthetic evaluation |

The starting roster has 9,272 patrol hours, 390 night assignments and 139 leave person-days. In the default proposal Charlie goes from 159 to 117 night assignments and 15 to 36 leave slots. Review the extra shifts taken by the other companies. No clinical benefit or readiness improvement is inferred.

## Data flow and limitations

- **HRMS.** The Python pipeline reads the repository's 240 synthetic HR rows. Training hours and previous trajectory points are illustrative. Commander → HRMS data → Download sample CSV provides a four-company template. Paste the edited averages back into this dialog to change the local planning scenario. It rejects extra fields, identifiers and unexpected sizes. No live government HRMS is connected.
- **Model.** `scripts/prepare.py` splits before imputing missing survey totals with the training median. It trains three-class XGBoost and checks that high-class TreeSHAP contributions plus bias reconstruct its raw margin. The app ships only the resulting sample data, signed contributions and predictions for all 41 survey totals of one fixed booth profile. A shared total updates that profile by lookup. Other profiles display the original sample. The weighted index is 50 × P(moderate) + 100 × P(high). The current tier uses the most likely class. Synthetic labels derive from overlapping input features, so the evaluation cannot establish real-world accuracy. Earlier model points use 29 fixed generated schedules. A separate sustained-workload flag counts how often rolling weekly hours exceeded 55 in the last 14 snapshots. There is no validated burnout forecast.
- **Roster.** `web/engine.mjs` assigns leave by relative leave gap, then distributes nights against workload-adjusted targets. Within each stage it assigns integer units in increasing marginal squared cost. It fixes day shifts and daily totals, respects headcount, locks and configured caps, and limits daily leave changes to three per company. An independent check verifies daily totals, caps, movement limits, company locks and headcounts before preview. Failure leaves the original roster intact. Skills, travel and individual rest intervals require a real scheduler and human review.
- **Signals.** The camera uses local MediaPipe landmarks, green forehead intensity, detrending and a timestamp-aware Fourier scan from 0.7 to 3 Hz. It rejects insufficient, unstable or low-quality input. Blink counts and a relative eye closure fraction describe the short sample. Voice uses autocorrelation, pitch spread, voiced fraction and RMS energy. No camera, microphone or reaction data is used for model scoring, roster allocation or inbox messages. No HRV, dishonesty, microsleep or stress diagnosis is inferred.
- **Privacy.** Use synthetic information only. The app does not record or upload raw media. Browser policy restricts connections to the app origin. The APK omits internet permission. No assertion is made about OS caches. The sample dataset is bundled and accessible to anyone with the package. Open demo roles are not enterprise access control. Unprotected requests and actions live in memory until reload. **Demo → Protect inbox** enables passphrase-protected local persistence. This uses Web Crypto RSA-OAEP for short submissions and PBKDF2-SHA256 with AES-GCM for the private key. The inbox locks on leaving Welfare or backgrounding. A local passphrase does not authenticate senders, prevent device tampering or replace managed authorization. Reset clears this app's local entries after unlocking. There is no remote service or real counselor callback.
- **Media library.** The offline build includes MediaPipe Tasks Vision 1.5.0 under Apache 2.0, its [face landmark model](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task), and Inter and Manrope under the OFL. License notices are in `web/vendor`. The local modification in `scripts/offline-vision.mjs` discards library diagnostics. Review and repeat that modification before any vendor update. Bump the cache version in `web/sw.js` after changing assets.

## Reproduce

- Run `node --test tests/field.test.mjs`. For Chrome integration testing, run `npm install --prefix .build playwright-core@1.66.1`, create the screenshot directory `.build/pitch`, start the server and run `node tests/browser.cjs`. Follow with `node tests/handoff.cjs` and `node tests/handoff.cjs --fast`. These tests use simulated media and touch input.
- To recreate the sample instead of using the included snapshot, install `python -m pip install -r requirements-field.txt` under Python 3.12 and run `python scripts/prepare.py`. This intentionally uses only synthetic data. Never point it at personal records because it packages its outputs into the app.
- To build the APK on Windows, use JDK 17 with JAVA_HOME and Android SDK Platform 35 plus Build Tools 35.0.0 with ANDROID_HOME. Run `.\android\build.ps1` in PowerShell. The script also recognizes the project-local tools in .build. It signs, verifies and compares every bundled asset. The local demo key stays outside Git. A different key requires uninstalling the old test build first, losing its local data.
- The previous Streamlit app, SQLite sample and training scripts remain available for reference. Their original entry point is `streamlit run app.py` using `requirements.txt`. The redesigned interface, offline model snapshot, APK and audit metrics above belong to the new field demo. The older prompts and metrics are historical.
