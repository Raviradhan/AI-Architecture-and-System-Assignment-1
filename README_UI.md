# Local L&D prototype UI

The app is being built in increments. Current pages: **Overview**, **Synthetic case intake**, **Case intake & quality**, and **Quarantined-record review**, and **Plan & rubric review**, and **Schedule what-if**, and **Audit & history**. The Overview is a static snapshot; Synthetic case intake accepts new fictional cases for this browser session, validates them, and makes passing cases available for draft plan and schedule review. The synthetic intake page also provides a downloadable CSV template and a preview-before-load batch path (three passing fictional cases plus one intentionally malformed row). The quality page runs a compact, notebook-aligned gate against the five prebuilt fixtures plus submitted session cases. All checks run in memory and are session-only. The quarantine page stores dispositions/notes in session state and can recheck two predefined corrected copies without changing the original fixtures. The plan page generates deterministic template-based drafts for the three quality-passed journeys, with ordered modules, measurable evaluation tasks, weighted rubrics, thresholds, and reviewer roles. The schedule page simulates a weekly capacity loss and saves relative-week revisions in session state while preserving prerequisites. Audit & history shows high-level session actions only and is not a persistent or compliance-grade audit trail.

## Requirements

- Python 3.11–3.15 (the supplied notebook environment was recorded as Python 3.14.4)
- `streamlit>=1.36,<2` (only added direct dependency)

The quality-gate module and tests use the Python standard library. The current UI does not read or write the supplied SQLite database and has no external system connections.

## Run locally

From the folder containing `app.py`, `quality_demo.py`, `plan_demo.py`, `schedule_demo.py`, `audit_demo.py`, and `requirements.txt`:

1. Create and activate a virtual environment:
   - macOS/Linux: `python -m venv .venv` then `source .venv/bin/activate`
   - Windows PowerShell: `python -m venv .venv` then `.venv\Scripts\Activate.ps1`
2. Install dependencies: `python -m pip install -r requirements.txt`
3. Start on the local machine only: `streamlit run app.py --server.address 127.0.0.1`

Optional standard-library tests: `python -m unittest test_quality_demo.py test_plan_demo.py test_schedule_demo.py test_audit_demo.py`.

## Safety / scope

- Intake skill keys are limited to the current demo templates (onboarding: reporting/handoffs; promotion: leadership/stakeholder communication; PoC: cloud fundamentals). The intake form and CSV importer accept new fictional cases only; CSV uploads are limited to 1 MB and 20 rows, with a fixed header template; it rejects personal-style record IDs and checks for a limited email pattern. Do not enter real employee records or sensitive information.
- The email-pattern fixture uses a fictional test address. Its value is never displayed or written to results.
- Uploaded CSV bytes are parsed in memory and are not saved; submitted synthetic cases, results, reviewer notes, dispositions, draft plans, and schedule scenarios live only in the current browser session; no database writes occur.
- A corrected copy passing the illustrative gate does not create a plan or change the original quarantine status.
- Plan templates are deterministic synthetic examples, not model-generated or production learning recommendations. New cases show their skill gaps but use the same fixed journey template; the prototype does not parse free text into new courses. Draft review state is session-only.
- Schedule what-if scenarios are relative-week simulations only; they do not create calendar events or alter the original plan.
- Activity history is session-only and excludes reviewer note text and source document contents.
- The email-pattern rule is illustrative, not comprehensive PII detection. CSV row failures are previewed before loading; valid synthetic IDs with data-quality issues enter quarantine, while invalid or duplicate IDs are skipped.


## Integrated synthetic vertical slice

The **End-to-end pipeline demo** page runs source-envelope simulation, quality gate, skill-gap features, draft plan/rubric, and a capacity-event what-if through the existing demo modules in one in-memory path. It logs generic stage outcomes and one bounded simulated source retry. This remains synthetic-only; it does not connect the notebook SQLite database or live systems. Run the expanded tests with `python -m unittest test_quality_demo.py test_plan_demo.py test_schedule_demo.py test_audit_demo.py test_intake_io.py test_pipeline_demo.py`.


Integrated pipeline schedule note: the end-to-end page applies a synthetic two-week release crunch (Weeks 1 and 2 at 1.5 available learning hours). Modules move as whole units in this UI demo; it does not split hours across weeks or create calendar events.
