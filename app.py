import hashlib
import json
import streamlit as st
from quality_demo import (
    REQUIRED_DOCUMENTS, SYNTHETIC_CASES, run_quality_checks,
    validate_case, make_corrected_copy, is_valid_synthetic_id, is_valid_jd_version,
    SUPPORTED_SKILLS_BY_JOURNEY,
)
from plan_demo import build_plan, build_plan_for_case
from schedule_demo import calculate_what_if
from audit_demo import append_audit_event
from intake_io import make_sample_csv, parse_synthetic_cases_csv
from pipeline_demo import run_pipeline_demo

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


def record_ui_event(action, item, result):
    """Record only a brief, non-sensitive action summary in session memory."""
    events = st.session_state.setdefault("audit_events", [])
    append_audit_event(events, action, item, result)



def available_cases():
    """Return fixed fixtures plus user-submitted synthetic cases in this session."""
    custom = st.session_state.get("intake_cases", {})
    safe_custom = [
        custom[key] for key in sorted(custom)
        if is_valid_synthetic_id(key)
        and is_valid_synthetic_id(custom[key].get("employee_id"))
    ]
    return list(SYNTHETIC_CASES) + safe_custom


def case_label(case):
    journey = case.get("journey", "unknown").replace("_", " ").title()
    suffix = " · Added this session" if case.get("employee_id") not in {item["employee_id"] for item in SYNTHETIC_CASES} else ""
    return f"{case.get('employee_id', 'UNKNOWN')} · {journey}{suffix}"


def synthetic_intake_page():
    st.markdown('<div class="eyebrow">On-demand demo · fictional inputs only</div>', unsafe_allow_html=True)
    st.title("Synthetic case intake")
    st.markdown(
        "Enter a new **fictional** case and run it through the existing quality gate. "
        "Passing cases become draft plans for human review; failed cases are quarantined."
    )
    st.warning(
        "Do not enter real employee data, names, contact details, confidential notes, or actual HR records. "
        "Submitted cases stay in this browser session only; this page does not write to SQLite or external systems."
    )
    st.caption(
        "The email-pattern scan is illustrative, not comprehensive PII detection. "
        "Use only fictional text. A passing case uses a fixed journey template; the demo does not parse documents or invent courses."
    )

    journeys = {
        "New-hire onboarding": "onboarding",
        "Internal promotion development": "promotion",
        "Temporary PoC assignment": "poc_assignment",
    }
    journey_label = st.selectbox("Synthetic journey", list(journeys), key="intake_journey")
    journey = journeys[journey_label]
    skill_defaults = {
        "onboarding": ('{"reporting": 2, "handoffs": 1}', '{"reporting": 4, "handoffs": 3}'),
        "promotion": ('{"leadership": 2}', '{"leadership": 4}'),
        "poc_assignment": ('{"cloud_fundamentals": 1}', '{"cloud_fundamentals": 3}'),
    }
    current_default, target_default = skill_defaults[journey]
    allowed_skills = ", ".join(sorted(SUPPORTED_SKILLS_BY_JOURNEY[journey]))
    st.caption(f"Supported synthetic skill keys for this journey: {allowed_skills}.")

    with st.form("synthetic_intake_form"):
        record_id = st.text_input(
            "Synthetic record ID (no names or emails)",
            placeholder="CASE101",
            help="Use 2–32 uppercase letters, digits, underscores, or hyphens; start with a letter.",
        ).strip().upper()
        jd_version = st.text_input("JD / role reference version", value="1.0")
        weekly_hours = st.number_input(
            "Available learning hours per week", min_value=0.0, max_value=40.0,
            value=6.0, step=0.5,
        )
        st.markdown("**Required fictional evidence**")
        documents = {}
        for name in REQUIRED_DOCUMENTS[journey]:
            documents[name] = st.text_area(
                name.replace("_", " ").title(),
                key=f"intake_doc_{journey}_{name}",
                height=80,
                help="Use fictional summary text only; do not paste real employee or confidential content.",
            )
        st.markdown("**Skill levels as JSON objects (0–5)**")
        current_json = st.text_area(
            "Current skill levels", value=current_default,
            help='Example: {"reporting": 2, "handoffs": 1}',
        )
        target_json = st.text_area(
            "Target skill levels", value=target_default,
            help='Use matching skill keys where known. Example: {"reporting": 4, "handoffs": 3}',
        )
        submitted = st.form_submit_button("Validate and process synthetic case", type="primary")

    if submitted:
        try:
            current_skills = json.loads(current_json)
            target_skills = json.loads(target_json)
        except (json.JSONDecodeError, TypeError):
            st.error("Skill levels must be valid JSON objects. No case was submitted.")
            return

        case = {
            "employee_id": record_id,
            "journey": journey,
            "jd_version": jd_version,
            "documents": documents,
            "current_skills": current_skills,
            "target_skills": target_skills,
            "weekly_learning_hours": weekly_hours,
        }
        if not is_valid_synthetic_id(record_id):
            st.error("Use a synthetic ID in the displayed format. No case was stored, and the submitted identifier is not echoed.")
            record_ui_event("Synthetic case rejected", "unvalidated synthetic ID", "Rejected before storage")
            return
        if record_id in {item["employee_id"] for item in SYNTHETIC_CASES}:
            st.error("That ID belongs to a preloaded fixture. Choose a new synthetic ID; fixtures cannot be overwritten.")
            return

        st.session_state.pop("last_csv_load_result", None)
        intake_cases = st.session_state.setdefault("intake_cases", {})
        replacing = record_id in intake_cases
        intake_cases[record_id] = case
        # Invalidate any previous outputs for this ID so an edited resubmission
        # cannot leave a stale plan or schedule visible.
        st.session_state.setdefault("generated_plans", {}).pop(record_id, None)
        st.session_state.setdefault("plan_reviews", {}).pop(record_id, None)
        st.session_state.setdefault("schedule_scenarios", {}).pop(record_id, None)
        st.session_state.pop("quality_results", None)
        issues = validate_case(case)
        status = "QUARANTINED" if issues else "PASSED"
        st.session_state["last_intake_result"] = {
            "employee_id": record_id if is_valid_synthetic_id(record_id) else "Submitted synthetic record",
            "status": status,
            "reasons": issues,
            "replacing": replacing,
        }
        safe_item = record_id if is_valid_synthetic_id(record_id) else "unvalidated synthetic ID"
        record_ui_event("Synthetic case submitted", safe_item, status)

        if not issues:
            plan = build_plan_for_case(case)
            st.session_state.setdefault("generated_plans", {})[record_id] = plan
            st.session_state.setdefault("plan_review_epochs", {})[record_id] = 1
            record_ui_event("Draft plan generated", plan["plan_id"], "Template-based; draft")

    result = st.session_state.get("last_intake_result")
    if result:
        st.divider()
        st.subheader("Last submitted case")
        if result["replacing"]:
            st.caption("This submission replaced the earlier session-only copy with the same synthetic ID.")
        if result["status"] == "PASSED":
            st.success(f"{result['employee_id']} passed the illustrative quality gate. A draft plan is available on Plan & rubric review.")
            st.info("The draft remains subject to human review. Continue to Schedule what-if to test a synthetic capacity disruption.")
        else:
            st.warning(f"{result['employee_id']} is quarantined; no plan was generated.")
            st.write("; ".join(result["reasons"]))
            st.caption("Correct the fictional inputs above and resubmit using the same synthetic ID, or review the record on Quarantined-record review.")

    st.divider()
    st.subheader("Bulk load a few synthetic cases from CSV")
    st.markdown(
        "Download the sample, edit it in a spreadsheet, then preview and load the rows into this session. "
        "The sample contains three passing journeys and one deliberately incomplete row for quarantine practice."
    )
    st.caption(
        "Limit: 1 MB and 20 data rows. Required columns must match the template. "
        "Use skill pairs like `reporting=2;handoffs=1`; leave fields for other journeys blank. "
        "CSV values and case documents are kept in session memory only."
    )
    st.download_button(
        "Download sample synthetic cases CSV",
        data=make_sample_csv(),
        file_name="synthetic_case_template.csv",
        mime="text/csv",
        key="download_synthetic_csv_template",
    )
    uploaded_csv = st.file_uploader(
        "Choose an edited synthetic-cases CSV",
        type=["csv"],
        key="synthetic_case_csv_upload",
        help="Only fictional cases. The upload is parsed in memory and is not saved to disk or SQLite.",
    )
    upload_bytes = uploaded_csv.getvalue() if uploaded_csv is not None else None
    fingerprint = hashlib.sha256(upload_bytes).hexdigest() if upload_bytes is not None else None
    prior_preview = st.session_state.get("csv_import_preview")
    if prior_preview and prior_preview.get("fingerprint") != fingerprint:
        st.session_state.pop("csv_import_preview", None)
        prior_preview = None

    if uploaded_csv is not None and st.button("Validate and preview CSV", key="preview_synthetic_csv"):
        protected_ids = {item["employee_id"] for item in SYNTHETIC_CASES}
        try:
            parsed = parse_synthetic_cases_csv(upload_bytes, existing_ids=protected_ids)
            st.session_state["csv_import_preview"] = {
                **parsed,
                "fingerprint": fingerprint,
                "error": None,
            }
        except ValueError as exc:
            st.session_state["csv_import_preview"] = {
                "records": [], "import_issues": [], "data_rows": 0,
                "fingerprint": fingerprint, "error": str(exc),
            }
        prior_preview = st.session_state.get("csv_import_preview")

    preview = st.session_state.get("csv_import_preview")
    if preview and preview.get("fingerprint") == fingerprint:
        if preview.get("error"):
            st.error(preview["error"])
        else:
            records = preview["records"]
            passed = sum(record["status"] == "PASSED" for record in records)
            quarantined = sum(record["status"] == "QUARANTINED" for record in records)
            st.write(f"Preview: {len(records)} rows ready · {passed} pass · {quarantined} quarantined · {len(preview['import_issues'])} skipped")
            if records:
                table_rows = []
                for record in records:
                    case = record["case"]
                    reasons = "; ".join(record["reasons"]) if record["reasons"] else "—"
                    table_rows.append(
                        f"| {record['row_number']} | {case['employee_id']} | {case['journey']} | {record['status']} | {reasons} |"
                    )
                st.markdown(
                    "| CSV row | Synthetic ID | Journey | Gate result | Reason(s) |\n| ---: | --- | --- | --- | --- |\n" + "\n".join(table_rows)
                )
            for issue in preview["import_issues"]:
                st.warning(issue)
            if records:
                st.caption("Loading will replace same-ID session cases, clear their old plans/reviews/schedule scenarios, and leave unrelated session cases unchanged.")
                if st.button("Load previewed cases into this session", type="primary", key="load_synthetic_csv"):
                    intake_cases = st.session_state.setdefault("intake_cases", {})
                    loaded_passed = loaded_quarantined = 0
                    generated = st.session_state.setdefault("generated_plans", {})
                    plan_reviews = st.session_state.setdefault("plan_reviews", {})
                    epochs = st.session_state.setdefault("plan_review_epochs", {})
                    scenarios = st.session_state.setdefault("schedule_scenarios", {})
                    for record in records:
                        case = record["case"]
                        case_id = case["employee_id"]
                        intake_cases[case_id] = case
                        generated.pop(case_id, None)
                        plan_reviews.pop(case_id, None)
                        scenarios.pop(case_id, None)
                        st.session_state.pop(f"schedule_revision_{case_id}", None)
                        st.session_state.pop(f"quarantine_disposition_{case_id}", None)
                        st.session_state.pop(f"quarantine_note_{case_id}", None)
                        epochs[case_id] = epochs.get(case_id, 0) + 1
                        if record["status"] == "PASSED":
                            generated[case_id] = build_plan_for_case(case)
                            loaded_passed += 1
                        else:
                            loaded_quarantined += 1
                    st.session_state.pop("quality_results", None)
                    st.session_state.pop("last_intake_result", None)
                    st.session_state["last_csv_load_result"] = {
                        "loaded": len(records),
                        "passed": loaded_passed,
                        "quarantined": loaded_quarantined,
                        "skipped": len(preview["import_issues"]),
                    }
                    record_ui_event(
                        "Synthetic CSV cases loaded", "CSV upload",
                        f"{len(records)} loaded; {loaded_passed} passed; {loaded_quarantined} quarantined; {len(preview['import_issues'])} skipped",
                    )
                    st.session_state.pop("csv_import_preview", None)
                    st.rerun()

    load_result = st.session_state.get("last_csv_load_result")
    if load_result:
        st.success(
            f"Last CSV load: {load_result['loaded']} loaded, {load_result['passed']} passed, "
            f"{load_result['quarantined']} quarantined, {load_result['skipped']} skipped. "
            "Passing cases are ready on Plan & rubric review and Schedule what-if."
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
    metric_cols[3].metric("Sample plan templates", SUMMARY["draft_plans"])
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
            st.markdown("Three valid synthetic journeys map to rule-based draft templates; generate/review them on the Plan & rubric page and simulate capacity disruptions on Schedule what-if.")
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
    st.caption("Overview is a snapshot. Use Synthetic case intake to submit a new fictional case; all UI data stays in session memory. No database is read or written.")


def quality_page():
    st.markdown('<div class="eyebrow">Synthetic fixture workspace</div>', unsafe_allow_html=True)
    st.title("Case intake & data quality")
    st.markdown(
        "Select a prebuilt fixture or a session-submitted fictional case, inspect non-sensitive metadata, and run the quality gate. "
        "This page accepts no real employee data."
    )
    st.info("Checks run locally in memory. The email-like test value is never displayed or copied into the result log.")

    case_by_id = {case["employee_id"]: case for case in available_cases()}
    selected_id = st.selectbox(
        "Synthetic fixture",
        options=list(case_by_id),
        format_func=lambda key: case_label(case_by_id[key]),
    )
    selected = case_by_id[selected_id]
    required_docs = REQUIRED_DOCUMENTS.get(selected.get("journey"), [])
    docs = selected.get("documents", {}) if isinstance(selected.get("documents"), dict) else {}
    present = sum(bool(docs.get(name)) for name in required_docs)

    c1, c2, c3 = st.columns(3)
    c1.metric("Journey", selected["journey"].replace("_", " ").title())
    version_value = selected.get("jd_version")
    version_display = version_value if is_valid_jd_version(version_value) else ("Missing" if not version_value else "Invalid / withheld")
    c2.metric("JD version", version_display)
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
        run_all = st.button("Run checks on all available synthetic cases", type="primary")
    with clear_col:
        clear = st.button("Clear this session’s results")

    if run_all:
        st.session_state["quality_results"] = run_quality_checks(available_cases())
        st.session_state["quality_run_complete"] = True
        passed = sum(item["status"] == "PASSED" for item in st.session_state["quality_results"])
        held = sum(item["status"] == "QUARANTINED" for item in st.session_state["quality_results"])
        record_ui_event("Quality checks run", f"{len(available_cases())} synthetic cases", f"{passed} passed; {held} quarantined")
    if clear:
        record_ui_event("Quality results cleared", "Session queue", "Cleared by user")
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
        results = run_quality_checks(available_cases())
        st.session_state["quality_results"] = results
    quarantined = [item for item in results if item["status"] == "QUARANTINED"]
    if not quarantined:
        st.success("No synthetic records are currently quarantined.")
        return

    case_by_id = {case["employee_id"]: case for case in available_cases()}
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
        record_ui_event("Quarantine disposition saved", selected_id, disposition)
        st.success("Review recorded for this session only. The original record remains quarantined.")
    elif selected_id in reviews:
        st.caption(f"Session review on file: {reviews[selected_id]['disposition']}")

    if selected_id in {"EMP004", "PII_TEST"}:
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
            record_ui_event("Corrected copy rechecked", selected_id, correction_results[selected_id]["status"])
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
                record_ui_event("Copied-record recheck cleared", selected_id, "Original fixture unchanged")
                st.rerun()
    else:
        st.subheader("Correct a submitted synthetic case")
        st.info("For a case added in this session, return to Synthetic case intake, correct the fictional fields, and resubmit using the same synthetic ID. The prior plan and schedule copy are cleared before rechecking.")


def plan_review_page():
    st.markdown('<div class="eyebrow">Draft plans · objective evaluation criteria</div>', unsafe_allow_html=True)
    st.title("Plan & rubric review")
    st.markdown("Generate a deterministic synthetic draft for a quality-passed journey, then inspect its prerequisite order, evaluation task, rubric weights, threshold, and reviewer role.")
    st.info("These are local template-based examples, not LLM outputs. Every plan remains a draft. A ‘criteria clear’ review does not approve a promotion, probation outcome, or employee progression.")

    all_cases = available_cases()
    outcomes = run_quality_checks(all_cases)
    passed_ids = [item["employee_id"] for item in outcomes if item["status"] == "PASSED"]
    case_by_id = {case["employee_id"]: case for case in all_cases}
    selected_id = st.selectbox(
        "Choose a quality-passed synthetic journey",
        options=passed_ids,
        format_func=lambda key: case_label(case_by_id[key]),
        key="plan_case_selection",
    )
    case = case_by_id[selected_id]
    cols = st.columns(3)
    cols[0].metric("Journey", case["journey"].replace("_", " ").title())
    cols[1].metric("Weekly capacity", f"{case['weekly_learning_hours']} h")
    current_skills = case.get("current_skills", {})
    target_skills = case.get("target_skills", {})
    gap_count = sum(1 for skill, target in target_skills.items() if current_skills.get(skill, 0) < target)
    cols[2].metric("Synthetic skill gaps", gap_count)

    generated_plans = st.session_state.setdefault("generated_plans", {})
    plan_reviews = st.session_state.setdefault("plan_reviews", {})
    review_epochs = st.session_state.setdefault("plan_review_epochs", {})
    plan = generated_plans.get(selected_id)
    button_label = "Regenerate draft (reset review)" if plan else "Generate draft plan"
    if st.button(button_label, type="primary", key=f"generate_plan_{selected_id}"):
        generated_plans[selected_id] = build_plan_for_case(case)
        plan_reviews.pop(selected_id, None)
        review_epochs[selected_id] = review_epochs.get(selected_id, 0) + 1
        record_ui_event("Draft plan generated", generated_plans[selected_id]["plan_id"], "Template-based; draft")
        st.rerun()

    if not plan:
        st.caption("No plan has been generated for this case in the current session yet.")
        return

    st.markdown("### Draft summary")
    a, b, c = st.columns(3)
    a.metric("Plan version", plan["version"])
    b.metric("Status", "Draft")
    c.metric("Modules", len(plan["modules"]))
    st.markdown(f"**Focus:** {plan['focus']}")
    st.caption(f"Plan ID: {plan['plan_id']} · {plan['generation_method']}")
    if plan["skill_gaps"]:
        gap_text = ", ".join(f"{gap['skill']}: {gap['current']} → {gap['target']}" for gap in plan["skill_gaps"])
        st.markdown(f"**Synthetic skill gaps addressed:** {gap_text}")

    st.markdown("### Ordered modules and evaluation rubrics")
    earlier_ids = set()
    for index, module in enumerate(plan["modules"], start=1):
        with st.expander(f"{index}. {module['title']} · {module['week_window']} · {module['hours']} hours", expanded=(index == 1)):
            st.markdown(f"**Objective:** {module['objective']}")
            st.markdown(f"**Skill focus:** `{module['skill_focus']}`")
            prereqs = ", ".join(module["prerequisites"]) if module["prerequisites"] else "None — starting module"
            st.markdown(f"**Prerequisites:** {prereqs}")
            st.markdown(f"**Hands-on evaluation task:** {module['evaluation_task']}")
            st.markdown(f"**Pass threshold:** {module['pass_threshold']} / 100 weighted points")
            st.markdown(f"**Designated reviewer:** {module['reviewer_role']}")
            st.markdown("**Rubric criteria**")
            rows = "\n".join(f"| {row['criterion']} | {row['weight_pct']}% | {row['evidence']} |" for row in module["rubric"])
            st.markdown("| Criterion | Weight | Observable evidence |\n| --- | ---: | --- |\n" + rows)
            st.caption("Rubric score: reviewer rates each criterion from 0–4; each rating is scaled by its weight to produce a 0–100 total. Passing requires at least 80/100. The reviewer records the result; the app does not make an employment decision.")
        if not set(module["prerequisites"]).issubset(earlier_ids):
            st.error("Template warning: a prerequisite appears after its dependent module.")
        earlier_ids.add(module["module_id"])

    st.subheader("Human review of draft criteria")
    st.caption("Record whether the rubric is clear or needs revision. This session-only review is not an employee sign-off.")
    review_options = ["Pending review", "Criteria clear", "Revision requested"]
    saved = plan_reviews.get(selected_id, {})
    epoch = review_epochs.get(selected_id, 0)
    state_key = f"plan_review_state_{selected_id}_{epoch}"
    note_key = f"plan_review_note_{selected_id}_{epoch}"
    if state_key not in st.session_state:
        st.session_state[state_key] = saved.get("status", review_options[0])
    if note_key not in st.session_state:
        st.session_state[note_key] = saved.get("note", "")
    with st.form(f"plan_review_form_{selected_id}"):
        review_status = st.selectbox("Review status", review_options, key=state_key)
        review_note = st.text_area("Reviewer note (synthetic only)", key=note_key, max_chars=500)
        save_review = st.form_submit_button("Save review to this session")
    if save_review:
        plan_reviews[selected_id] = {"status": review_status, "note": review_note}
        record_ui_event("Plan criteria review saved", plan["plan_id"], review_status)
        st.success(f"Draft review saved for this session: {review_status}.")
    elif selected_id in plan_reviews:
        st.caption(f"Current session review: {plan_reviews[selected_id]['status']}")

    if st.button("Clear this session’s generated plan", key=f"clear_plan_{selected_id}"):
        generated_plans.pop(selected_id, None)
        plan_reviews.pop(selected_id, None)
        review_epochs[selected_id] = epoch + 1
        record_ui_event("Session draft cleared", f"DEMO-{selected_id}-V1", "Session copy removed")
        st.rerun()



def schedule_what_if_page():
    st.markdown('<div class="eyebrow">Capacity simulation · synthetic schedules</div>', unsafe_allow_html=True)
    st.title("Schedule what-if")
    st.markdown("Test how a temporary reduction in weekly learning capacity affects a draft plan. The scenario is recalculated locally and saved only in this browser session.")
    st.info("This is a relative-week simulation, not a live calendar booking. It preserves prerequisite order; it does not update the original plan, calendar, or database.")

    all_cases = available_cases()
    outcomes = run_quality_checks(all_cases)
    passed_ids = [item["employee_id"] for item in outcomes if item["status"] == "PASSED"]
    case_by_id = {case["employee_id"]: case for case in all_cases}
    selected_id = st.selectbox(
        "Quality-passed synthetic journey",
        options=passed_ids,
        format_func=lambda key: case_label(case_by_id[key]),
        key="schedule_case_selection",
    )
    plan = build_plan_for_case(case_by_id[selected_id])
    event_options = {
        "No capacity loss": 0,
        "Team workshop (2 hours)": 2,
        "Urgent support block (4 hours)": 4,
        "Full-week commitment (6 hours)": 6,
    }
    with st.form(f"schedule_what_if_form_{selected_id}"):
        event_week_label = st.selectbox("Week affected", ["Week 1", "Week 2"], index=0)
        event_label = st.selectbox("Synthetic event", list(event_options), index=2)
        calculate = st.form_submit_button("Recalculate schedule", type="primary")

    scenarios_by_case = st.session_state.setdefault("schedule_scenarios", {})
    case_scenarios = scenarios_by_case.setdefault(selected_id, [])
    if calculate:
        result = calculate_what_if(
            plan,
            event_week=int(event_week_label.split()[-1]),
            capacity_loss_hours=event_options[event_label],
            event_label=event_label,
        )
        result["revision"] = len(case_scenarios) + 1
        result["case_id"] = selected_id
        case_scenarios.append(result)
        st.session_state[f"schedule_revision_{selected_id}"] = result["revision"]
        delayed_count = sum(row["delay_weeks"] > 0 for row in result["rows"])
        order_status = "prerequisites preserved" if result["prerequisites_preserved"] else "prerequisite check failed"
        record_ui_event("Schedule what-if calculated", f"{selected_id} revision {result['revision']}", f"{delayed_count} module(s) delayed; {order_status}")

    if not case_scenarios:
        st.caption("No what-if revision has been calculated for this journey in the current session.")
        return

    revision_key = f"schedule_revision_{selected_id}"
    available_revisions = [scenario["revision"] for scenario in case_scenarios]
    if revision_key not in st.session_state:
        st.session_state[revision_key] = available_revisions[-1]
    selected_revision = st.selectbox(
        "Session-only scenario revision",
        options=available_revisions,
        format_func=lambda revision: f"Revision {revision}",
        key=revision_key,
    )
    scenario = next(item for item in case_scenarios if item["revision"] == selected_revision)

    st.subheader(f"Before / after · Revision {scenario['revision']}")
    metrics = st.columns(3)
    metrics[0].metric("Weekly capacity", f"{scenario['weekly_capacity_hours']} h")
    metrics[1].metric("Capacity in affected week", f"{scenario['available_hours_in_event_week']} h")
    metrics[2].metric("Total schedule extension", f"{scenario['total_delay_weeks']} week(s)")
    st.caption(f"{scenario['event_label']} in Week {scenario['event_week']} reduces available learning time by {scenario['capacity_loss_hours']} hour(s).")

    rows = "\n".join(
        f"| {item['title']} | Week {item['baseline_week']} | Week {item['revised_week']} | {item['delay_weeks']} |"
        for item in scenario["rows"]
    )
    st.markdown("| Module | Baseline | What-if | Delay |\n| --- | --- | --- | ---: |\n" + rows)
    if scenario["prerequisites_preserved"]:
        st.success("All module prerequisites remain in order in the revised schedule.")
    else:
        st.error("Prerequisite order check failed; do not use this scenario.")
    delayed = [item for item in scenario["rows"] if item["delay_weeks"] > 0]
    if delayed:
        st.warning("Delayed modules: " + "; ".join(f"{item['module_id']} moves to Week {item['revised_week']}" for item in delayed))
    else:
        st.info("No module moves for this capacity event; the modules still fit their baseline weeks.")
    st.caption("Revisions are session-only what-if records. The baseline draft is unchanged and no calendar event is created.")



def end_to_end_pipeline_page():
    st.markdown('<div class="eyebrow">Integrated synthetic vertical slice</div>', unsafe_allow_html=True)
    st.title("End-to-end pipeline demo")
    st.markdown("Run the same synthetic records through source envelopes, quality gates, feature calculation, draft plans/rubrics, and a two-week release-crunch schedule revision (Weeks 1–2 at 1.5 hours).")
    st.warning("Synthetic-only demonstration. Source envelopes and retry are simulated; no live HR, calendar, LMS, document, or database connection is used. Quarantined records do not proceed to features or plans.")
    from pipeline_demo import run_pipeline_demo
    if st.button("Run integrated synthetic pipeline", type="primary", key="run_end_to_end_pipeline"):
        st.session_state["end_to_end_pipeline_result"] = run_pipeline_demo()
    result = st.session_state.get("end_to_end_pipeline_result")
    if not result:
        st.info("Run the pipeline to show pass/quarantine, draft plans, and schedule diffs in one path.")
        return
    st.caption(f"Run ID: {result['run_id']} · synthetic source manifests below")
    st.metric("Passed / quarantined", f"{result['summary']['passed']} / {result['summary']['quarantined']}")
    st.subheader("Source manifest")
    st.dataframe([{"category":k, **v} for k,v in result["source_manifest"].items()], hide_index=True, use_container_width=True)
    st.subheader("Case outcomes")
    for item in result["outcomes"]:
        with st.expander(f"{item['employee_id']} · {item.get('journey','unknown')} · {item['status']}"):
            if item["status"] == "QUARANTINED":
                st.write("Generic quality-gate reasons:")
                st.write(item["reasons"])
                st.caption("No feature, plan, or schedule stage ran for this case.")
                continue
            st.write("Skill-gap features (synthetic):", item["features"])
            st.write(f"Draft versions: {item['baseline_version']} → {item['revised_version']} · Human review required")
            st.dataframe(item["diff"], hide_index=True, use_container_width=True)
            st.caption("Plan/rubric and schedule are generated from existing deterministic demo modules; this run is in-memory and does not persist.")
    st.subheader("Stage log")
    st.dataframe(result["logs"], hide_index=True, use_container_width=True)
    st.caption("Logs contain stage/status/attempt and generic reasons only; no source document text is copied into the audit rows.")


def audit_history_page():
    st.markdown('<div class="eyebrow">Session activity · non-persistent</div>', unsafe_allow_html=True)
    st.title("Audit & history")
    st.markdown("Review a compact activity log for the current browser session. It records high-level actions—not source document text, email-like values, or reviewer note contents.")
    st.warning("This is a session-only demonstration log, not a durable or compliance-grade audit trail. It clears when the session is reset and is never written to SQLite.")

    events = st.session_state.get("audit_events", [])
    quarantine_reviews = st.session_state.get("quarantine_reviews", {})
    generated_plans = st.session_state.get("generated_plans", {})
    schedule_scenarios = st.session_state.get("schedule_scenarios", {})
    quality_results = st.session_state.get("quality_results", [])
    scenario_count = sum(len(items) for items in schedule_scenarios.values())
    review_count = len(quarantine_reviews) + len(st.session_state.get("plan_reviews", {}))
    cards = st.columns(4)
    cards[0].metric("Recorded actions", len(events))
    cards[1].metric("Quality fixtures", len(quality_results))
    cards[2].metric("Draft plans in session", len(generated_plans))
    cards[3].metric("What-if revisions", scenario_count)

    if st.button("Clear this session’s history", key="clear_audit_events"):
        st.session_state["audit_events"] = []
        st.rerun()
    if not events:
        st.info("No tracked actions yet. Run quality checks, review a quarantine, generate a draft, or calculate a schedule what-if to populate this page.")
        return

    st.subheader("Recent activity")
    st.caption(f"{review_count} review record(s) currently held in session state. Notes are not shown in this log.")
    rows = []
    for event in reversed(events):
        rows.append(f"| {event['timestamp_utc']} | {event['action']} | {event['item']} | {event['result']} |")
    st.markdown(
        "| Time (UTC) | Action | Item | Outcome |\n| --- | --- | --- | --- |\n" + "\n".join(rows)
    )
    st.caption("Only high-level action labels, synthetic item IDs, and outcomes are recorded. No free-text notes or document contents are copied here.")


pages = st.navigation(
    {
        "Review workspace": [
            st.Page(overview_page, title="Overview", default=True),
            st.Page(end_to_end_pipeline_page, title="End-to-end pipeline demo", url_path="end-to-end-demo"),
            st.Page(synthetic_intake_page, title="Synthetic case intake", url_path="synthetic-intake"),
            st.Page(quality_page, title="Case intake & quality", url_path="intake-quality"),
            st.Page(quarantine_page, title="Quarantine review", url_path="quarantine-review"),
            st.Page(plan_review_page, title="Plan & rubric review", url_path="plan-review"),
            st.Page(schedule_what_if_page, title="Schedule what-if", url_path="schedule-what-if"),
            st.Page(audit_history_page, title="Audit & history", url_path="audit-history"),
        ]
    }
)
with st.sidebar:
    st.markdown("### Learning pathway review")
    st.caption("Local prototype · synthetic data")
    st.divider()
    st.caption("New fictional cases can be processed in this session")
    st.divider()
    st.caption("No external systems. Current UI pages use synthetic fixtures and session state only.")
pages.run()
