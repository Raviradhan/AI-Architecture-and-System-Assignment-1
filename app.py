import streamlit as st
from quality_demo import (
    REQUIRED_DOCUMENTS, SYNTHETIC_CASES, run_quality_checks,
    validate_case, make_corrected_copy,
)

st.set_page_config(
    page_title="Learning pathway review",
    page_icon="◦",
    layout="wide",
    initial_sidebar_state="expanded",
)

SUMMARY = {"synthetic_fixtures": 5, "passed": 3, "quarantined": 2, "draft_plans": 3}

st.markdown(
    """
    <style>
      :root { --ink: #243247; --muted: #66758a; --line: #e4e9ef; }
      .stApp { background: #f7f8fa; color: var(--ink); }
      [data-testid="stSidebar"] { background: #f0f3f6; border-right: 1px solid var(--line); }
      .eyebrow { color: #52748c; font-size: .76rem; font-weight: 700;
                 letter-spacing: .09em; text-transform: uppercase; margin-bottom: .35rem; }
      .subtle { color: #66758a; }
      .status-pill { display: inline-block; border: 1px solid #d6e0e7; border-radius: 999px;
                     padding: .22rem .62rem; color: #42667c; background: #edf3f6;
                     font-size: .78rem; font-weight: 600; }
      .section-note { border-left: 3px solid #8aa3b4; padding: .55rem .85rem;
                      background: #f0f4f7; color: #405266; border-radius: 0 5px 5px 0; }
      h1, h2, h3 { color: #243247; }
    </style>
    """,
    unsafe_allow_html=True,
)


def overview_page():
    st.markdown('<div class="eyebrow">AI-enabled learning & development · prototype</div>', unsafe_allow_html=True)
    st.title("Overview")
    st.markdown(
        '<div class="subtle">A review workspace for synthetic learning journeys, '
        'quality checks, draft plans, and schedule scenarios.</div>',
        unsafe_allow_html=True,
    )
    st.write("")
    st.markdown('<span class="status-pill">Synthetic demo snapshot · not live data</span>', unsafe_allow_html=True)
    st.write("")

    metric_cols = st.columns(4)
    metric_cols[0].metric("Synthetic fixtures", SUMMARY["synthetic_fixtures"])
    metric_cols[1].metric("Passed checks", SUMMARY["passed"])
    metric_cols[2].metric("Quarantined", SUMMARY["quarantined"])
    metric_cols[3].metric("Draft plans", SUMMARY["draft_plans"])
    st.markdown(
        '<div class="section-note">Every plan is a draft for human review. '
        'This prototype does not automate promotion, probation, or other employment decisions.</div>',
        unsafe_allow_html=True,
    )
    st.write("")

    st.subheader("Prototype snapshot")
    left, middle, right = st.columns(3)
    with left:
        with st.container(border=True):
            st.markdown("**Data checks**")
            st.markdown("Three synthetic source categories are checked. A schedule-source timeout is simulated, then succeeds on retry.")
            st.caption("No real HR, calendar, LMS, or document source is connected.")
    with middle:
        with st.container(border=True):
            st.markdown("**Quality queue**")
            st.markdown("Three fixtures pass. Two are quarantined: one for a missing JD version and one for an email-pattern match.")
            st.caption("The email-pattern check is illustrative, not comprehensive PII detection.")
    with right:
        with st.container(border=True):
            st.markdown("**Drafting & schedules**")
            st.markdown("Three valid cases produce draft plans and in-memory revised schedules for a synthetic capacity change.")
            st.caption("No approval is recorded; the integrated demo does not write to SQLite.")

    st.subheader("Journeys represented")
    journey_cols = st.columns(3)
    journeys = [
        ("01", "Onboarding", "Role expectations, Week-1 notes, and foundational learning."),
        ("02", "Promotion development", "Current-to-target competencies and leadership practice."),
        ("03", "Temporary PoC assignment", "A short-term platform shift with prerequisite-aware learning."),
    ]
    for col, (number, title, description) in zip(journey_cols, journeys):
        with col:
            with st.container(border=True):
                st.caption(number)
                st.markdown(f"**{title}**")
                st.write(description)
    st.divider()
    st.caption("Overview is a snapshot; the quality page runs checks on local synthetic fixtures in this session. No database is read or written.")


def quality_page():
    st.markdown('<div class="eyebrow">Synthetic fixture workspace</div>', unsafe_allow_html=True)
    st.title("Case intake & data quality")
    st.markdown(
        "Select a prebuilt fictional fixture, inspect its non-sensitive metadata, and run the quality gate. "
        "This page accepts no real employee data."
    )
    st.info("Checks run locally in memory. The email-like test value is never displayed or copied into the result log.")

    case_by_id = {case["employee_id"]: case for case in SYNTHETIC_CASES}
    selected_id = st.selectbox(
        "Synthetic fixture",
        options=list(case_by_id),
        format_func=lambda key: f"{key} · {case_by_id[key]['journey'].replace('_', ' ').title()}",
    )
    selected = case_by_id[selected_id]
    required_docs = REQUIRED_DOCUMENTS.get(selected.get("journey"), [])
    docs = selected.get("documents", {}) if isinstance(selected.get("documents"), dict) else {}
    present = sum(bool(docs.get(name)) for name in required_docs)

    c1, c2, c3 = st.columns(3)
    c1.metric("Journey", selected["journey"].replace("_", " ").title())
    c2.metric("JD version", selected.get("jd_version") or "Missing")
    c3.metric("Required documents", f"{present} / {len(required_docs)}")
    st.markdown("**Required document checks**")
    if required_docs:
        st.markdown("\n".join(f"- {'Present' if docs.get(name) else 'Missing'} · `{name}`" for name in required_docs))
    else:
        st.caption("No document checklist is available for this fixture.")
    if selected_id == "PII_TEST":
        st.caption("Privacy fixture: contains a synthetic email-like value. The value itself is intentionally hidden.")

    run_col, clear_col = st.columns([1, 1])
    with run_col:
        run_all = st.button("Run checks on all fixtures", type="primary")
    with clear_col:
        clear = st.button("Clear this session’s results")

    if run_all:
        st.session_state["quality_results"] = run_quality_checks()
        st.session_state["quality_run_complete"] = True
    if clear:
        st.session_state.pop("quality_results", None)
        st.session_state.pop("quality_run_complete", None)
        st.rerun()

    results = st.session_state.get("quality_results")
    if not results:
        st.markdown("### Data-quality queue")
        st.caption("Run the checks to populate a session-only queue. Nothing is saved.")
        return

    st.markdown("### Data-quality queue")
    passed_count = sum(result["status"] == "PASSED" for result in results)
    quarantine_count = sum(result["status"] == "QUARANTINED" for result in results)
    summary_cols = st.columns(2)
    summary_cols[0].metric("Passed", passed_count)
    summary_cols[1].metric("Quarantined", quarantine_count)
    for result in results:
        with st.container(border=True):
            left, right = st.columns([1, 3])
            left.markdown(f"**{result['employee_id']}**")
            if result["status"] == "PASSED":
                left.success("Passed")
                right.write("Synthetic quality checks passed.")
            else:
                left.warning("Quarantined")
                right.write("; ".join(result["reasons"]))
    st.caption("Queue and run status exist only in this browser session. No source text is shown; no database writes occur.")



def quarantine_page():
    st.markdown('<div class="eyebrow">Human review · synthetic records only</div>', unsafe_allow_html=True)
    st.title("Quarantined-record review")
    st.markdown(
        "Inspect why a synthetic fixture was held, record a data-quality disposition, "
        "and optionally test a correction on a separate in-memory copy."
    )
    st.warning("Do not enter real employee information. Notes and corrected copies exist only in this browser session; the original fixture remains unchanged.")

    results = st.session_state.get("quality_results")
    if results is None:
        results = run_quality_checks()
        st.session_state["quality_results"] = results
    quarantined = [item for item in results if item["status"] == "QUARANTINED"]
    if not quarantined:
        st.success("No synthetic records are currently quarantined.")
        return

    case_by_id = {case["employee_id"]: case for case in SYNTHETIC_CASES}
    result_by_id = {item["employee_id"]: item for item in quarantined}
    selected_id = st.selectbox(
        "Choose a quarantined synthetic fixture",
        options=[item["employee_id"] for item in quarantined],
        key="quarantine_selected",
    )
    case = case_by_id[selected_id]
    result = result_by_id[selected_id]

    left, right = st.columns([1, 2])
    left.metric("Original gate status", "Quarantined")
    right.metric("Journey", case["journey"].replace("_", " ").title())
    st.markdown("**Reason(s) for quarantine**")
    st.warning("; ".join(result["reasons"]))
    st.caption("No source document text or matched email-like value is displayed.")

    st.subheader("Record a review disposition")
    st.caption("This is a data-quality review, not an employment decision. Keep notes fictional and concise.")
    dispositions = [
        "Needs source correction",
        "Possible false positive — keep quarantined",
        "Hold for further review",
    ]
    reviews = st.session_state.setdefault("quarantine_reviews", {})
    saved = reviews.get(selected_id, {})
    disposition_key = f"quarantine_disposition_{selected_id}"
    note_key = f"quarantine_note_{selected_id}"
    if disposition_key not in st.session_state:
        st.session_state[disposition_key] = saved.get("disposition", dispositions[0])
    if note_key not in st.session_state:
        st.session_state[note_key] = saved.get("note", "")
    with st.form(f"review_form_{selected_id}"):
        disposition = st.selectbox("Disposition", dispositions, key=disposition_key)
        note = st.text_area("Reviewer note (synthetic only)", key=note_key, max_chars=500)
        save_review = st.form_submit_button("Save review to this session")
    if save_review:
        reviews[selected_id] = {"disposition": disposition, "note": note}
        st.success("Review recorded for this session only. The original record remains quarantined.")
    elif selected_id in reviews:
        st.caption(f"Session review on file: {reviews[selected_id]['disposition']}")

    st.subheader("Test a correction on a copied fixture")
    if selected_id == "EMP004":
        st.write("Demonstration: supply the missing synthetic JD version. No source record is edited.")
        action_label = "Set JD version to synthetic 1.0 and recheck"
    else:
        st.write("Demonstration: mask the synthetic email-like value in a copy. The value stays hidden.")
        action_label = "Mask value in copied fixture and recheck"

    correction_results = st.session_state.setdefault("quarantine_correction_results", {})
    existing_correction = correction_results.get(selected_id)
    if st.button(action_label, type="primary", key=f"correct_{selected_id}"):
        corrected, correction_description = make_corrected_copy(selected_id)
        corrected_reasons = validate_case(corrected)
        correction_results[selected_id] = {
            "description": correction_description,
            "status": "QUARANTINED" if corrected_reasons else "PASSED",
            "reasons": corrected_reasons,
        }
        st.rerun()

    if existing_correction:
        st.markdown("**Copied-record recheck**")
        st.caption(existing_correction["description"])
        if existing_correction["status"] == "PASSED":
            st.success("Copied fixture passes this illustrative quality gate.")
        else:
            st.warning("Copied fixture remains quarantined: " + "; ".join(existing_correction["reasons"]))
        st.info("The original fixture remains quarantined. No plan is generated, no employment decision is made, and nothing is written to SQLite.")
        if st.button("Clear copied-record recheck", key=f"clear_correction_{selected_id}"):
            correction_results.pop(selected_id, None)
            st.rerun()


pages = st.navigation(
    {
        "Review workspace": [
            st.Page(overview_page, title="Overview", default=True),
            st.Page(quality_page, title="Case intake & quality", url_path="intake-quality"),
            st.Page(quarantine_page, title="Quarantine review", url_path="quarantine-review"),
        ]
    }
)
with st.sidebar:
    st.markdown("### Learning pathway review")
    st.caption("Local prototype · synthetic data")
    st.divider()
    st.caption("Next planned: plan & rubric review · schedule what-if · audit/history")
    st.divider()
    st.caption("No external systems. Current UI pages use synthetic fixtures and session state only.")
pages.run()
