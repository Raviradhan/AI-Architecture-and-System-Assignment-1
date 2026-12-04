"""Session-only schedule what-if simulation for synthetic plan drafts."""
from copy import deepcopy
import math


def calculate_what_if_with_overrides(plan, capacity_overrides, event_label="Synthetic capacity event"):
    """Recalculate whole-module relative weeks under weekly capacity overrides.

    Modules stay in plan order; dependent modules start after prerequisites.
    This demo moves a module as a whole (it does not split its hours across weeks).
    """
    weekly_capacity=plan.get("weekly_learning_hours")
    if isinstance(weekly_capacity,bool) or not isinstance(weekly_capacity,(int,float)) or not math.isfinite(weekly_capacity) or weekly_capacity<=0:
        raise ValueError("plan must have positive finite weekly learning capacity")
    if not isinstance(capacity_overrides,dict):
        raise ValueError("capacity_overrides must be a mapping of week to available hours")
    checked={}
    for week,hours in capacity_overrides.items():
        if isinstance(week,bool) or not isinstance(week,int) or week<1:
            raise ValueError("override weeks must be positive integers")
        if isinstance(hours,bool) or not isinstance(hours,(int,float)) or not math.isfinite(hours) or hours<0 or hours>weekly_capacity:
            raise ValueError("override capacity must be finite and between zero and normal weekly capacity")
        checked[week]=float(hours)
    modules=deepcopy(plan.get("modules",[]))
    if not modules: raise ValueError("plan must contain at least one module")
    assigned={}; rows=[]
    for baseline_week,module in enumerate(modules,start=1):
        prereqs=module.get("prerequisites",[])
        if any(p not in assigned for p in prereqs):
            raise ValueError("module prerequisites must appear earlier in the plan")
        earliest=max([baseline_week]+[assigned[p]+1 for p in prereqs])
        week=earliest
        while week<=52:
            available=checked.get(week,weekly_capacity)
            hours=module.get("hours")
            if isinstance(hours,bool) or not isinstance(hours,(int,float)) or not math.isfinite(hours) or hours<=0:
                raise ValueError("module hours must be positive and finite")
            if hours<=available: break
            week+=1
        if week>52: raise ValueError("no feasible week found in the demo horizon")
        assigned[module["module_id"]]=week
        rows.append({"module_id":module["module_id"],"title":module["title"],
                     "baseline_week":baseline_week,"revised_week":week,
                     "delay_weeks":week-baseline_week,"module_hours":module["hours"],
                     "available_hours_in_revised_week":checked.get(week,weekly_capacity),
                     "prerequisites":list(prereqs)})
    return {"event_label":event_label,"capacity_overrides":checked,
            "weekly_capacity_hours":weekly_capacity,"rows":rows,
            "total_delay_weeks":max((r["revised_week"] for r in rows),default=0)-len(rows),
            "prerequisites_preserved":all(all(assigned[p]<assigned[r["module_id"]] for p in r["prerequisites"]) for r in rows)}


def calculate_what_if(plan,event_week,capacity_loss_hours,event_label="Synthetic capacity event"):
    """Backward-compatible single-week wrapper used by the existing UI page."""
    weekly=plan.get("weekly_learning_hours")
    if isinstance(event_week,bool) or not isinstance(event_week,int) or event_week<1:
        raise ValueError("event_week must be a positive integer")
    if isinstance(capacity_loss_hours,bool) or not isinstance(capacity_loss_hours,(int,float)) or not math.isfinite(capacity_loss_hours) or capacity_loss_hours<0:
        raise ValueError("capacity_loss_hours must be finite and non-negative")
    if isinstance(weekly,bool) or not isinstance(weekly,(int,float)) or not math.isfinite(weekly) or weekly<=0:
        raise ValueError("plan must have positive weekly learning capacity")
    if capacity_loss_hours>weekly: raise ValueError("capacity loss cannot exceed weekly learning capacity")
    result=calculate_what_if_with_overrides(plan,{event_week:weekly-capacity_loss_hours},event_label)
    result.update({"event_week":event_week,"capacity_loss_hours":capacity_loss_hours,
                   "available_hours_in_event_week":weekly-capacity_loss_hours})
    return result
