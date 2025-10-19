Specifications: Fake Profile Detection System
Goal
Detection and evaluation as to whether a profile in a dating app is real
or fake, with a scoring system (0–100).
Inputs (Inputs)
* Profile Image (URL or uploaded file)
* User Messages: list of (timestamp, content)
* Response Times: response times
* External Links Sent: boolean
* Device Fingerprint, Email Type, Phone Type

Diagnostic Criteria (Features)
1. Profile Image Check (with PimEyes & Reverse Search)
* If not detected in PimEyes or appears only on stock sites → +20
  fake points
* If detected on social networks with a consistent name/profile → -10 points
  (meaning more real)
* If detected with a mismatch (same person but different name/country) → +15
  fake points
2. Language Consistency
* Very general/typical answers → +10
* Inconsistencies in personal information → +10
3. Response Behavior
* Excessively fast responses (<3s) to large texts → +15
4. External Prompting
* Asks to transfer to email/WhatsApp quickly → +10
5. Metadata Irregularities
* Disposable email, virtual number, reused device → +30

Scoring Table
Category | Maximum Score
Profile Image (PimEyes + Reverse) | 0-25
Language Consistency | 0-20
Response Behavior | 0-15
External Prompting | 0-10
Metadata Irregularities | 0-30
Total | 0-100
Thresholds
* 0-35 → Fake
* 36-65 → Suspicious
* 66-100 → Likely Real

Processing Flow

* Data collection (image, chat, metadata)
* Analysis of each metric & score calculation
* Combination of scores → final fake_score (0–100)
* Decision (Fake / Suspicious / Likely Real)
* Trigger action (block / verify / pass)
* Logging to logs for analytics

Output
* fake_score (0-100)
* decision (Fake / Suspicious / Likely Real)
* trigger_action (block / verify / pass)
* logs for future improvement

Notes
* Modular weights: Should be adjustable
* Integration with PimEyes API: Reverse image search, with GDPR compliance
* Feedback from users → continuous improvement
