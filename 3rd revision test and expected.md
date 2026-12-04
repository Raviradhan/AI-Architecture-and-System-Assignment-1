| Page / action | What to do | Expected result |
| --- | --- | --- |
| Overview | Open the app. | Snapshot shows 5 synthetic fixtures, 3 passed, 2 quarantined, and 3 draft plans. It is labelled as synthetic and not live. |
| Case intake &amp; quality | Select EMP001, EMP002, EMP003, EMP004, and PII_TEST in turn. | You can inspect each fixture’s journey, JD version, and required-document checklist. No document text is shown. |
| Run checks | Click Run checks on all fixtures. | Queue shows 3 passed and 2 quarantined. EMP004 shows “Missing JD version”; PII_TEST shows a generic email-like-value warning. |
| Privacy check | Look through the page and queue for the PII_TEST email value. | The value itself should not appear—only a generic warning. |
| Clear results | Click Clear this session’s results on the quality page. | Its queue clears for that page session; running the checks again produces the same 3/2 results. |
| Quarantine review: EMP004 | Open the page, select EMP004, save a disposition and a fictional note, then apply the correction. | The missing-JD reason is shown. The copied fixture is rechecked with synthetic JD version 1.0; it should pass. The original remains quarantined. |
| Quarantine review: PII_TEST | Select PII_TEST, save a disposition, then apply the masking correction. | The email-like value stays hidden. The copied fixture should pass after masking; the original remains quarantined. |
| Session-only behavior | Navigate between pages after saving a review. | Your note/disposition and correction result should remain during the active session. They are not saved to SQLite. |