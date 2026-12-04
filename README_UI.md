# Local L&D prototype UI

The app is being built in increments. Current pages: **Overview** and **Case intake & quality**. The Overview is a static snapshot; the quality page runs a compact, notebook-aligned gate against five fictional fixtures. All checks run in memory and are session-only.

## Requirements

- Python 3.11–3.15 (the supplied notebook environment was recorded as Python 3.14.4)
- `streamlit>=1.36,<2` (only added direct dependency)

The quality-gate module and tests use the Python standard library. The current UI does not read or write the supplied SQLite database and has no external system connections.

## Run locally

From the folder containing `app.py`, `quality_demo.py`, and `requirements.txt`:

1. Create and activate a virtual environment:
   - macOS/Linux: `python -m venv .venv` then `source .venv/bin/activate`
   - Windows PowerShell: `python -m venv .venv` then `.venv\Scripts\Activate.ps1`
2. Install dependencies: `python -m pip install -r requirements.txt`
3. Start on the local machine only: `streamlit run app.py --server.address 127.0.0.1`

Optional standard-library quality-gate tests: `python -m unittest test_quality_demo.py`.

## Safety / scope

- Only prebuilt synthetic fixtures are available; the app does not accept real employee records.
- The email-pattern fixture uses a fictional test address. Its value is never displayed or written to results.
- Results and queue status live only in the current browser session; no database writes occur.
- The email-pattern rule is illustrative, not comprehensive PII detection.
