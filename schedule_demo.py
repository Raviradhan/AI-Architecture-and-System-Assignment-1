"""Session-only schedule what-if simulation for synthetic plan drafts."""
from copy import deepcopy
import math


def calculate_what_if(plan, event_week, capacity_loss_hours, event_label="Synthetic capacity event"):
    """Recalculate relative module weeks after a temporary weekly-capacity loss.

    The demo keeps modules in dependency order and schedules each module no
    earlier than its original relative week. A dependent module starts in a
    later week than its prerequisite. No calendar or database is changed.
    """
    if isinstance(event_week, bool) or not isinstance(event_week, int) or event_week < 1:
        raise ValueError("event_week must be a positive integer")
    if isinstance(capacity_loss_hours, bool) or not isinstance(capacity_loss_hours, (int, float)):
        raise ValueError("capacity_loss_hours must be numeric")
    if not math.isfinite(capacity_loss_hours) or capacity_loss_hours < 0:
        raise ValueError("capacity_loss_hours cannot be negative")
    weekly_capacity = plan.get("weekly_learning_hours")
    if isinstance(weekly_capacity, bool) or not isinstance(weekly_capacity, (int, float)) or weekly_capacity <= 0:
        raise ValueError("plan must have positive weekly learning capacity")
    if capacity_loss_hours > weekly_capacity:
        raise ValueError("capacity loss cannot exceed weekly learning capacity")

    modules = deepcopy(plan.get("modules", []))
    if not modules:
        raise ValueError("plan must contain at least one module")

    assigned_weeks = {}
    rows = []
    for baseline_week, module in enumerate(modules, start=1):
        prerequisites = module.get("prerequisites", [])
        missing = [item for item in prerequisites if item not in assigned_weeks]
        if missing:
            raise ValueError("module prerequisites must appear earlier in the plan")
        earliest_week = max(
            [baseline_week] + [assigned_weeks[item] + 1 for item in prerequisites]
        )
        week = earliest_week
        while week <= 52:
            available = weekly_capacity - capacity_loss_hours if week == event_week else weekly_capacity
            if module["hours"] <= available:
                break
            week += 1
        if week > 52:
            raise ValueError("no feasible week found in the demo horizon")
        assigned_weeks[module["module_id"]] = week
        rows.append({
            "module_id": module["module_id"],
            "title": module["title"],
            "baseline_week": baseline_week,
            "revised_week": week,
            "delay_weeks": week - baseline_week,
            "module_hours": module["hours"],
            "available_hours_in_revised_week": weekly_capacity - capacity_loss_hours if week == event_week else weekly_capacity,
            "prerequisites": list(prerequisites),
        })

    return {
        "event_label": event_label,
        "event_week": event_week,
        "capacity_loss_hours": capacity_loss_hours,
        "weekly_capacity_hours": weekly_capacity,
        "available_hours_in_event_week": weekly_capacity - capacity_loss_hours,
        "rows": rows,
        "total_delay_weeks": max((row["revised_week"] for row in rows), default=0) - len(rows),
        "prerequisites_preserved": all(
            all(assigned_weeks[pre] < assigned_weeks[row["module_id"]] for pre in row["prerequisites"])
            for row in rows
        ),
    }
