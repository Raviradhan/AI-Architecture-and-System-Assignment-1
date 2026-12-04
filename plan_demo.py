"""Deterministic, synthetic plan templates for the local review UI."""
from copy import deepcopy
from quality_demo import SYNTHETIC_CASES, validate_case

PLAN_TEMPLATES = {
    "onboarding": {
        "journey_label": "New-hire onboarding",
        "focus": "Close the synthetic reporting gap and practice team handoffs.",
        "reviewer_role": "Hiring manager with an SME assessor",
        "modules": [
            {
                "module_id": "ONB-01", "title": "Role tools and reporting foundations",
                "objective": "Produce a validated, reproducible summary using a small synthetic work dataset.",
                "skill_focus": "reporting", "hours": 3, "week_window": "Week 1", "prerequisites": [],
                "evaluation_task": "Create a one-page metric summary, include validation checks, and state assumptions.",
                "reviewer_role": "Role SME assessor", "pass_threshold": 80,
                "rubric": [
                    {"criterion": "Output correctness", "weight_pct": 40, "evidence": "Key figures reconcile to the supplied synthetic dataset."},
                    {"criterion": "Validation and traceability", "weight_pct": 35, "evidence": "Checks and source fields are documented so the result can be reproduced."},
                    {"criterion": "Explanation of assumptions", "weight_pct": 25, "evidence": "Assumptions and one limitation are stated clearly."},
                ],
            },
            {
                "module_id": "ONB-02", "title": "Team handoffs and stakeholder workflow",
                "objective": "Make an operational handoff clear, actionable, and safe to escalate.",
                "skill_focus": "handoffs", "hours": 3, "week_window": "Week 2", "prerequisites": ["ONB-01"],
                "evaluation_task": "Map a fictional handoff scenario with owner, trigger, next step, and escalation path.",
                "reviewer_role": "Hiring manager or designated team SME", "pass_threshold": 80,
                "rubric": [
                    {"criterion": "Ownership and trigger", "weight_pct": 40, "evidence": "The next owner and handoff trigger are unambiguous."},
                    {"criterion": "Risk and escalation", "weight_pct": 35, "evidence": "A blocker and appropriate escalation route are identified."},
                    {"criterion": "Handoff clarity", "weight_pct": 25, "evidence": "A teammate can act from the written handoff without guessing."},
                ],
            },
        ],
    },
    "promotion": {
        "journey_label": "Internal promotion development",
        "focus": "Build leadership evidence for the synthetic target-role gap.",
        "reviewer_role": "Target-role manager with an L&D partner",
        "modules": [
            {
                "module_id": "PROM-01", "title": "Strategic prioritization and business case",
                "objective": "Explain a priority decision using evidence, trade-offs, and delivery constraints.",
                "skill_focus": "leadership", "hours": 3, "week_window": "Week 1", "prerequisites": [],
                "evaluation_task": "Present a short roadmap recommendation for a fictional quarterly scenario.",
                "reviewer_role": "Target-role manager or business SME", "pass_threshold": 80,
                "rubric": [
                    {"criterion": "Prioritization rationale", "weight_pct": 40, "evidence": "The recommended order is tied to stated business outcomes."},
                    {"criterion": "Evidence and assumptions", "weight_pct": 35, "evidence": "Claims use scenario evidence and assumptions are explicit."},
                    {"criterion": "Trade-off and risk analysis", "weight_pct": 25, "evidence": "At least one material trade-off and mitigation are explained."},
                ],
            },
            {
                "module_id": "PROM-02", "title": "Coaching, delegation, and accountability",
                "objective": "Demonstrate a coaching approach that sets ownership and supports development.",
                "skill_focus": "leadership", "hours": 3, "week_window": "Week 2", "prerequisites": ["PROM-01"],
                "evaluation_task": "Role-play a fictional delivery conversation and submit a short follow-up plan.",
                "reviewer_role": "Target-role manager with an L&D partner", "pass_threshold": 80,
                "rubric": [
                    {"criterion": "Coaching conversation", "weight_pct": 40, "evidence": "Questions and feedback support reflection rather than dictate a solution."},
                    {"criterion": "Delegation and ownership", "weight_pct": 35, "evidence": "Owner, outcome, support, and check-in are stated."},
                    {"criterion": "Inclusive follow-up", "weight_pct": 25, "evidence": "The plan invites input and defines a respectful follow-up."},
                ],
            },
        ],
    },
    "poc_assignment": {
        "journey_label": "Temporary PoC assignment",
        "focus": "Ramp up in the synthetic target platform and validate a bounded PoC.",
        "reviewer_role": "PoC manager with a platform SME",
        "modules": [
            {
                "module_id": "POC-01", "title": "Target-platform foundations",
                "objective": "Configure a small, bounded sample workload in the target platform.",
                "skill_focus": "cloud_fundamentals", "hours": 3, "week_window": "Week 1", "prerequisites": [],
                "evaluation_task": "Complete a guided setup and demonstrate a successful synthetic smoke test.",
                "reviewer_role": "Platform SME assessor", "pass_threshold": 80,
                "rubric": [
                    {"criterion": "Configuration correctness", "weight_pct": 40, "evidence": "Required components are configured for the stated sample use case."},
                    {"criterion": "Test evidence", "weight_pct": 35, "evidence": "A repeatable smoke test and its result are recorded."},
                    {"criterion": "Safe operating choices", "weight_pct": 25, "evidence": "The demo uses synthetic data and avoids exposing secrets."},
                ],
            },
            {
                "module_id": "POC-02", "title": "PoC validation and handover",
                "objective": "Demonstrate the bounded PoC, its limitations, and the next safe step.",
                "skill_focus": "cloud_fundamentals", "hours": 3, "week_window": "Week 2", "prerequisites": ["POC-01"],
                "evaluation_task": "Give a short PoC demo with a test summary, known limits, and handover note.",
                "reviewer_role": "PoC manager and platform SME", "pass_threshold": 80,
                "rubric": [
                    {"criterion": "Use-case demonstration", "weight_pct": 40, "evidence": "The demo addresses the agreed synthetic PoC objective."},
                    {"criterion": "Limits and failure behavior", "weight_pct": 30, "evidence": "One limitation or failure mode is explained with a next step."},
                    {"criterion": "Handover quality", "weight_pct": 30, "evidence": "A teammate can reproduce the demo from the notes."},
                ],
            },
        ],
    },
}


def build_plan_for_case(case):
    """Build a draft from one validated synthetic case, without persisting it."""
    issues = validate_case(case)
    if issues:
        raise ValueError("Quarantined or invalid synthetic cases cannot receive a draft plan")
    employee_id = case["employee_id"]
    template = PLAN_TEMPLATES.get(case["journey"])
    if template is None:
        raise ValueError("No template is defined for this synthetic journey")
    modules = deepcopy(template["modules"])
    skill_gaps = []
    for skill, target in case.get("target_skills", {}).items():
        current = case.get("current_skills", {}).get(skill)
        # Missing current evidence remains unknown; it is never treated as zero.
        if current is None:
            continue
        if target > current:
            skill_gaps.append({"skill": skill, "current": current, "target": target})
    return {
        "plan_id": f"DEMO-{employee_id}-V1",
        "version": "v1",
        "employee_id": employee_id,
        "journey": case["journey"],
        "journey_label": template["journey_label"],
        "focus": template["focus"],
        "status": "Draft — human review required",
        "weekly_learning_hours": case["weekly_learning_hours"],
        "skill_gaps": skill_gaps,
        "modules": modules,
        "generation_method": "Deterministic synthetic journey template; no model call. Skill gaps are displayed for review; this demo does not infer new courses from free text.",
    }


def build_plan(employee_id):
    """Backward-compatible helper for one of the preloaded synthetic cases."""
    case = next((item for item in SYNTHETIC_CASES if item.get("employee_id") == employee_id), None)
    if case is None:
        raise ValueError("Unknown synthetic case")
    return build_plan_for_case(case)
