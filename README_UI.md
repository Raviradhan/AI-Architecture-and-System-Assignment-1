# Local L&D prototype UI

The app is being built in increments. Current pages: **Overview**, **Case intake & quality**, and **Quarantined-record review**, and **Plan & rubric review**, and **Schedule what-if**, and **Audit & history**. The Overview is a static snapshot; the quality page runs a compact, notebook-aligned gate against five fictional fixtures. All checks run in memory and are session-only. The quarantine page stores dispositions/notes in session state and can recheck two predefined corrected copies without changing the original fixtures. The plan page generates deterministic template-based drafts for the three quality-passed journeys, with ordered modules, measurable evaluation tasks, weighted rubrics, thresholds, and reviewer roles. The schedule page simulates a weekly capacity loss and saves relative-week revisions in session state while preserving prerequisites. Audit & history shows high-level session actions only and is not a persistent or compliance-grade audit trail.

## Requirements

- Python 3.11–3.15 (the supplied notebook environment was recorded as Python 3.14.4)
- `streamlit>=1.36,<2` (only added direct dependency)

The quality-gate module and tests use the Python standard library. The current UI does not read or write the supplied SQLite database and has no external system connections.

## Run locally

From the folder containing `app.py`, `quality_demo.py`, `plan_demo.py`, `schedule_demo.py`, and `requirements.txt`:

1. Create and activate a virtual environment:
   - macOS/Linux: `python -m venv .venv` then `source .venv/bin/activate`
   - Windows PowerShell: `python -m venv .venv` then `.venv\Scripts\Activate.ps1`
2. Install dependencies: `python -m pip install -r requirements.txt`
3. Start on the local machine only: `streamlit run app.py --server.address 127.0.0.1`

Optional standard-library tests: `python -m unittest test_quality_demo.py test_plan_demo.py test_schedule_demo.py test_audit_demo.py`.

## Safety / scope

- Only prebuilt synthetic fixtures are available; the app does not accept real employee records.
- The email-pattern fixture uses a fictional test address. Its value is never displayed or written to results.
- Results, reviewer notes, dispositions, and corrected-copy checks live only in the current browser session; no database writes occur.
- A corrected copy passing the illustrative gate does not create a plan or change the original quarantine status.
- Plan templates are deterministic synthetic examples, not model-generated or production learning recommendations; draft review state is session-only.
- Schedule what-if scenarios are relative-week simulations only; they do not create calendar events or alter the original plan.
- Activity history is session-only and excludes reviewer note text and source document contents.
- The email-pattern rule is illustrative, not comprehensive PII detection.
