"""Integrated, synthetic-only vertical slice reusing the existing demo modules."""
from copy import deepcopy
from datetime import datetime, timezone
import uuid
from quality_demo import SYNTHETIC_CASES, validate_case
from plan_demo import build_plan_for_case, PLAN_TEMPLATES
from schedule_demo import calculate_what_if, calculate_what_if_with_overrides


def run_pipeline_demo(cases=None, capacity_overrides=None):
    """Run synthetic intake -> quality -> features -> draft -> schedule revision.

    Logs intentionally contain only synthetic IDs, stage/status, attempts and
    generic reason codes. Input records are copied before processing.
    """
    source_cases = deepcopy(SYNTHETIC_CASES if cases is None else cases)
    if capacity_overrides is None:
        capacity_overrides = {1: 1.5, 2: 1.5}
    if not isinstance(capacity_overrides, dict):
        raise ValueError("capacity_overrides must map week numbers to available hours")
    event_label = "Two-week release crunch" if set(capacity_overrides) == {1, 2} else "Synthetic capacity disruption"
    run_id = str(uuid.uuid4())
    logs = []
    def log(stage, status, case_id=None, attempt=None, reason_code=None):
        logs.append({"run_id": run_id,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "stage": stage, "status": status, "case_id": case_id,
            "attempt": attempt, "reason_code": reason_code})

    # Source envelopes are synthetic in-memory fixtures, not live integrations.
    envelopes = {
        "employee_role_profiles": {"source_id":"SYNTH-PROFILES", "version":"1.0", "records":source_cases},
        "learning_catalogue": {"source_id":"SYNTH-CATALOGUE", "version":"1.0", "records":PLAN_TEMPLATES},
        "schedule_signals": {"source_id":"SYNTH-SCHEDULE", "version":"1.0",
                             "records":{c.get("employee_id"):c.get("weekly_learning_hours") for c in source_cases}},
    }
    for category in ("employee_role_profiles", "learning_catalogue", "schedule_signals"):
        attempts = 2 if category == "schedule_signals" else 1
        for attempt in range(1, attempts + 1):
            if category == "schedule_signals" and attempt == 1:
                log("source_read", "RETRY", attempt=attempt, reason_code="SIMULATED_TRANSIENT_TIMEOUT")
                continue
            if not envelopes[category].get("records"):
                log("source_read", "FAILED", attempt=attempt, reason_code="EMPTY_SOURCE")
                raise ValueError("Synthetic source envelope is empty")
            log("source_read", "PASSED", attempt=attempt)
            break

    outcomes=[]
    for case in source_cases:
        case_id=case.get("employee_id", "UNKNOWN")
        issues=validate_case(case)
        if issues:
            log("quality_gate", "QUARANTINED", case_id, reason_code="VALIDATION_FAILED")
            outcomes.append({"employee_id":case_id,"journey":case.get("journey"),
                             "status":"QUARANTINED","reasons":issues})
            continue
        log("quality_gate", "PASSED", case_id)
        features={}
        for skill,target in case.get("target_skills",{}).items():
            current=case.get("current_skills",{}).get(skill)
            features[skill]=None if current is None else max(0,target-current)
        log("feature_engineering", "PASSED", case_id)
        plan=build_plan_for_case(case)
        log("plan_and_rubric", "PASSED", case_id)
        scenario=calculate_what_if_with_overrides(plan,capacity_overrides,
                                   event_label=event_label)
        baseline=[{"module_id":m["module_id"],"baseline_week":i,
                   "hours":m["hours"],"prerequisites":list(m["prerequisites"])}
                  for i,m in enumerate(plan["modules"],start=1)]
        by_id={r["module_id"]:r for r in scenario["rows"]}
        diffs=[]
        for row in baseline:
            revised=by_id[row["module_id"]]
            diffs.append({"module_id":row["module_id"],"from_week":row["baseline_week"],
                          "to_week":revised["revised_week"],"delay_weeks":revised["delay_weeks"],
                          "hours":row["hours"]})
        log("schedule_recalculation", "PASSED", case_id)
        outcomes.append({"employee_id":case_id,"journey":case["journey"],"status":"PASSED",
                         "features":features,"plan":plan,"baseline_version":"v1.0",
                         "revised_version":"v2.0","schedule":scenario,"diff":diffs})
    return {"run_id":run_id,"source_manifest":{
                k:{"source_id":v["source_id"],"version":v["version"],"record_count":len(v["records"])}
                for k,v in envelopes.items()},
            "outcomes":outcomes,"logs":logs,
            "summary":{"records":len(outcomes),
                       "passed":sum(x["status"]=="PASSED" for x in outcomes),
                       "quarantined":sum(x["status"]=="QUARANTINED" for x in outcomes)}}
