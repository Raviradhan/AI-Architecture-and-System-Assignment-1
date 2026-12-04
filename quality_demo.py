"""Synthetic, in-memory quality-gate fixtures for the local UI."""
from copy import deepcopy
import json
import math
import re

REQUIRED_DOCUMENTS = {
    "onboarding": ["resume", "job_description", "interview_feedback", "week_1_notes"],
    "promotion": ["current_jd", "target_jd", "appraisal", "feedback_360"],
    "poc_assignment": ["current_stack", "assignment_brief", "target_platform"],
}
EMAIL_PATTERN = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")

# Fictional content only. The PII test value is never rendered by the UI.
SYNTHETIC_CASES = [
    {
        "employee_id": "EMP001", "journey": "onboarding", "jd_version": "1.0",
        "documents": {"resume": "Synthetic resume summary.", "job_description": "Synthetic analyst role.",
                      "interview_feedback": "Synthetic feedback.", "week_1_notes": "Synthetic team handoff note."},
        "current_skills": {"reporting": 3}, "target_skills": {"reporting": 4}, "weekly_learning_hours": 6,
    },
    {
        "employee_id": "EMP002", "journey": "promotion", "jd_version": "1.0",
        "documents": {"current_jd": "Synthetic current role.", "target_jd": "Synthetic target role.",
                      "appraisal": "Synthetic appraisal.", "feedback_360": "Synthetic feedback."},
        "current_skills": {"leadership": 2}, "target_skills": {"leadership": 4}, "weekly_learning_hours": 6,
    },
    {
        "employee_id": "EMP003", "journey": "poc_assignment", "jd_version": "1.0",
        "documents": {"current_stack": "Synthetic current stack.", "assignment_brief": "Synthetic PoC brief.",
                      "target_platform": "Synthetic target platform."},
        "current_skills": {"cloud_fundamentals": 1}, "target_skills": {"cloud_fundamentals": 3}, "weekly_learning_hours": 6,
    },
    {
        "employee_id": "EMP004", "journey": "onboarding", "jd_version": None,
        "documents": {"resume": "Synthetic resume summary.", "job_description": "Synthetic analyst role.",
                      "interview_feedback": "Synthetic feedback.", "week_1_notes": "Synthetic team handoff note."},
        "current_skills": {"reporting": 2}, "target_skills": {"reporting": 3}, "weekly_learning_hours": 6,
    },
    {
        "employee_id": "PII_TEST", "journey": "onboarding", "jd_version": "1.0",
        "documents": {"resume": "Synthetic resume summary.", "job_description": "Synthetic analyst role.",
                      "interview_feedback": "Synthetic feedback.",
                      "week_1_notes": "Synthetic privacy test: qa.person@example.invalid"},
        "current_skills": {"reporting": 2}, "target_skills": {"reporting": 3}, "weekly_learning_hours": 6,
    },
]


def validate_case(case):
    """Mirror the notebook's illustrative core quality gate; never return source text."""
    issues = []
    if not case.get("employee_id"):
        issues.append("Missing synthetic record ID")
    journey = case.get("journey")
    if journey not in REQUIRED_DOCUMENTS:
        issues.append("Unknown or missing journey")
    if not case.get("jd_version"):
        issues.append("Missing JD version")
    documents = case.get("documents")
    if not isinstance(documents, dict):
        issues.append("Documents must be provided")
        documents = {}
    for name in REQUIRED_DOCUMENTS.get(journey, []):
        if not documents.get(name):
            issues.append(f"Missing document: {name}")
    for field in ("current_skills", "target_skills"):
        if not isinstance(case.get(field), dict) or not case[field]:
            issues.append(f"Missing or invalid {field}")
    hours = case.get("weekly_learning_hours")
    if isinstance(hours, bool) or not isinstance(hours, (int, float)) or not math.isfinite(hours) or hours < 0:
        issues.append("Missing or invalid weekly learning hours")
    # Only emit a generic reason. Never include the matched value in results or logs.
    if EMAIL_PATTERN.search(json.dumps(documents)):
        issues.append("Possible email-like value detected; privacy review required")
    return issues


def run_quality_checks(cases=None):
    """Validate copied fixtures and return safe, structured results in memory."""
    source = SYNTHETIC_CASES if cases is None else cases
    results = []
    for case in deepcopy(source):
        reasons = validate_case(case)
        results.append({
            "employee_id": case.get("employee_id", "UNKNOWN"),
            "status": "QUARANTINED" if reasons else "PASSED",
            "reasons": reasons,
        })
    return results

def make_corrected_copy(employee_id):
    """Return a corrected copy for one of the two quarantined synthetic fixtures.

    The source fixture is never modified. Only the missing-JD and synthetic
    email-pattern cases have predefined correction demonstrations.
    """
    source = next((case for case in SYNTHETIC_CASES if case.get("employee_id") == employee_id), None)
    if source is None:
        raise ValueError("Unknown synthetic fixture")
    corrected = deepcopy(source)
    if employee_id == "EMP004":
        corrected["jd_version"] = "1.0"
        return corrected, "Set the missing JD version to synthetic version 1.0."
    if employee_id == "PII_TEST":
        corrected["documents"] = redact_email_values(corrected.get("documents", {}))
        return corrected, "Masked the email-like value in the copied synthetic fixture."
    raise ValueError("No correction demonstration is defined for this fixture")


def redact_email_values(value):
    """Mask email-pattern matches recursively without returning them in logs."""
    if isinstance(value, str):
        return EMAIL_PATTERN.sub("[REDACTED EMAIL]", value)
    if isinstance(value, dict):
        return {key: redact_email_values(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact_email_values(item) for item in value]
    return value

