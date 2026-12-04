"""CSV import/export helpers for the session-only synthetic case demo."""
import csv
import io
import math

from quality_demo import REQUIRED_DOCUMENTS, is_valid_synthetic_id, validate_case

MAX_UPLOAD_BYTES = 1_000_000
MAX_ROWS = 20
DOCUMENT_COLUMNS = (
    "resume", "job_description", "interview_feedback", "week_1_notes",
    "current_jd", "target_jd", "appraisal", "feedback_360",
    "current_stack", "assignment_brief", "target_platform",
)
CSV_HEADERS = (
    "employee_id", "journey", "jd_version", "weekly_learning_hours",
    "current_skills", "target_skills", *DOCUMENT_COLUMNS,
)

SAMPLE_ROWS = [
    {
        "employee_id": "CASE101", "journey": "onboarding", "jd_version": "1.0",
        "weekly_learning_hours": "6", "current_skills": "reporting=2;handoffs=1",
        "target_skills": "reporting=4;handoffs=3", "resume": "Fictional analyst with basic reporting practice.",
        "job_description": "Fictional analyst role, version 1.0.",
        "interview_feedback": "Fictional example: clear analysis; practice handoffs.",
        "week_1_notes": "Fictional team note: learn the reporting handoff.",
    },
    {
        "employee_id": "CASE102", "journey": "promotion", "jd_version": "1.0",
        "weekly_learning_hours": "5", "current_skills": "leadership=2",
        "target_skills": "leadership=4", "current_jd": "Fictional current role: individual delivery.",
        "target_jd": "Fictional target role: team leadership.",
        "appraisal": "Fictional appraisal: strong delivery; build coaching practice.",
        "feedback_360": "Fictional feedback: broaden stakeholder communication.",
    },
    {
        "employee_id": "CASE103", "journey": "poc_assignment", "jd_version": "1.0",
        "weekly_learning_hours": "4", "current_skills": "cloud_fundamentals=1",
        "target_skills": "cloud_fundamentals=3", "current_stack": "Fictional current stack: Python and on-prem tools.",
        "assignment_brief": "Fictional short PoC: build a bounded platform demo.",
        "target_platform": "Fictional target: cloud fundamentals.",
    },
    {
        "employee_id": "CASE104", "journey": "onboarding", "jd_version": "",
        "weekly_learning_hours": "6", "current_skills": "reporting=2;handoffs=1",
        "target_skills": "reporting=4;handoffs=3", "resume": "Fictional malformed example.",
        "job_description": "Fictional analyst role with missing version metadata.",
        "interview_feedback": "Fictional sample feedback.",
        "week_1_notes": "Fictional note for quality-gate demonstration.",
    },
]


def make_sample_csv():
    """Return an editable UTF-8 CSV with three passing examples and one held row."""
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=CSV_HEADERS, lineterminator="\n")
    writer.writeheader()
    for sample in SAMPLE_ROWS:
        writer.writerow({header: sample.get(header, "") for header in CSV_HEADERS})
    return stream.getvalue()


def _parse_skill_map(value, field_label):
    """Parse simple spreadsheet-friendly pairs such as 'reporting=2;handoffs=1'."""
    text = (value or "").strip()
    if not text:
        return {}, []
    skills = {}
    issues = []
    for entry in text.split(";"):
        if "=" not in entry:
            issues.append(f"Invalid {field_label} format; use skill=level pairs separated by semicolons")
            return {}, issues
        name, raw_level = entry.split("=", 1)
        name, raw_level = name.strip(), raw_level.strip()
        if not name or name in skills:
            issues.append(f"Invalid or duplicate skill in {field_label}")
            return {}, issues
        try:
            level = float(raw_level)
        except (TypeError, ValueError):
            issues.append(f"Invalid numeric value in {field_label}")
            return {}, issues
        if math.isfinite(level) and level.is_integer():
            level = int(level)
        skills[name] = level
    return skills, issues


def parse_synthetic_cases_csv(content, existing_ids=()):
    """Parse and validate a bounded CSV. Never returns raw invalid IDs in issues.

    Returns records containing a case, row number, status and generic reasons,
    plus file/row import issues. Existing IDs supplied here are protected from
    overwrite (the app supplies the built-in fixture IDs; session cases may be
    deliberately replaced on an approved load).
    """
    if isinstance(content, str):
        raw = content.encode("utf-8")
    elif isinstance(content, (bytes, bytearray)):
        raw = bytes(content)
    else:
        raise ValueError("Upload must be a CSV file")
    if not raw:
        raise ValueError("The uploaded CSV is empty")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError("CSV exceeds the 1 MB demo upload limit")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("CSV must use UTF-8 text encoding") from None

    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        headers = reader.fieldnames
        if not headers:
            raise ValueError("CSV header row is missing")
        normalized = [header.strip() if header is not None else "" for header in headers]
        if len(set(normalized)) != len(normalized):
            raise ValueError("CSV contains duplicate column names")
        missing = set(CSV_HEADERS) - set(normalized)
        extra = set(normalized) - set(CSV_HEADERS)
        if missing or extra:
            raise ValueError("CSV columns do not match the sample template; download a fresh template")
        reader.fieldnames = normalized
        rows = list(reader)
    except csv.Error:
        raise ValueError("CSV structure could not be read; check quoting and row formatting") from None

    rows = [row for row in rows if row and any(str(value or "").strip() for value in row.values() if value is not None)]
    if not rows:
        raise ValueError("CSV contains no case rows")
    if len(rows) > MAX_ROWS:
        raise ValueError(f"CSV contains more than the {MAX_ROWS}-row demo limit")

    protected = {str(value).strip().upper() for value in existing_ids}
    seen = set(protected)
    records, import_issues = [], []
    for row_number, row in enumerate(rows, start=2):
        if None in row and any(str(value or "").strip() for value in row[None]):
            import_issues.append(f"Row {row_number}: unexpected extra cell; row skipped")
            continue
        values = {key: (row.get(key) or "").strip() for key in CSV_HEADERS}
        employee_id = values["employee_id"].upper()
        if not is_valid_synthetic_id(employee_id):
            import_issues.append(f"Row {row_number}: invalid synthetic ID; row skipped")
            continue
        if employee_id in seen:
            import_issues.append(f"Row {row_number}: duplicate or protected synthetic ID; row skipped")
            continue
        seen.add(employee_id)

        current_skills, current_issues = _parse_skill_map(values["current_skills"], "current-skills")
        target_skills, target_issues = _parse_skill_map(values["target_skills"], "target-skills")
        try:
            hours = float(values["weekly_learning_hours"]) if values["weekly_learning_hours"] else None
        except ValueError:
            hours = None
        documents = {name: values[name] for name in DOCUMENT_COLUMNS}
        case = {
            "employee_id": employee_id,
            "journey": values["journey"].lower(),
            "jd_version": values["jd_version"],
            "documents": documents,
            "current_skills": current_skills,
            "target_skills": target_skills,
            "weekly_learning_hours": hours,
        }
        reasons = validate_case(case) + current_issues + target_issues
        # Keep reasons distinct while preserving order.
        reasons = list(dict.fromkeys(reasons))
        records.append({
            "row_number": row_number,
            "case": case,
            "status": "QUARANTINED" if reasons else "PASSED",
            "reasons": reasons,
        })
    return {"records": records, "import_issues": import_issues, "data_rows": len(rows)}
