"""Dynamic INR budget allocation and alert service."""

from __future__ import annotations

from typing import Dict, List

from backend.models.schemas import BudgetBreakdown, BudgetCategorySplit, TripRequest
from backend.utils.text_utils import format_inr
from config.settings import BUDGET_CATEGORY_LABELS

_BASE_WEIGHTS: Dict[str, List[int]] = {
    "Budget-friendly": [34, 26, 16, 14, 10],
    "Moderate": [40, 24, 12, 14, 10],
    "Premium": [48, 20, 11, 13, 8],
}

_CATEGORY_NOTES = {
    "Accommodation": "Estimated stay allocation; actual tariffs vary by season and booking window.",
    "Food": "Estimated meals, cafés, and hydration per day.",
    "Transport": "Local transit, cabs, or rentals within the destination.",
    "Activities": "Sightseeing entries, experiences, and guided tours.",
    "Emergency & Miscellaneous": "Buffer for tips, local SIM, pharmacy, or unexpected changes.",
}


def calculate_budget_breakdown(req: TripRequest) -> BudgetBreakdown:
    """Compute a dynamic INR budget breakdown adapted to stay, transport, and group size."""
    weights = list(_BASE_WEIGHTS.get(req.budget_tier, _BASE_WEIGHTS["Moderate"]))

    # Adjust weights dynamically based on accommodation and transport choices
    acc_lower = req.accommodation.lower()
    if "premium" in acc_lower or "resort" in acc_lower:
        weights[0] += 6
        weights[1] -= 2
        weights[3] -= 2
        weights[4] -= 2
    elif "hostel" in acc_lower or "guesthouse" in acc_lower:
        weights[0] -= 5
        weights[3] += 3
        weights[1] += 2

    trans_lower = req.transport.lower()
    if "rental" in trans_lower or "taxi" in trans_lower:
        weights[2] += 4
        weights[0] -= 2
        weights[3] -= 2
    elif "public" in trans_lower or "walking" in trans_lower:
        weights[2] -= 3
        weights[1] += 2
        weights[3] += 1

    # Normalize to exact 100%
    total_w = sum(weights)
    norm_weights = [max(4, round(w * 100 / total_w)) for w in weights]
    diff = 100 - sum(norm_weights)
    norm_weights[0] += diff

    total = req.total_budget_inr
    days = req.duration_days
    people = req.traveler_count

    categories: List[BudgetCategorySplit] = []
    allocated_sum = 0
    for idx, (label, pct) in enumerate(zip(BUDGET_CATEGORY_LABELS, norm_weights)):
        if idx == len(BUDGET_CATEGORY_LABELS) - 1:
            amount = total - allocated_sum
        else:
            amount = int(round(total * (pct / 100)))
            allocated_sum += amount

        categories.append(
            BudgetCategorySplit(
                category=label,
                percentage=pct,
                amount_inr=amount,
                per_day_inr=int(round(amount / days)),
                per_person_inr=int(round(amount / people)),
                note=_CATEGORY_NOTES.get(label, ""),
            )
        )

    per_day = int(round(total / days))
    per_person = int(round(total / people))
    per_person_day = int(round(total / (days * people)))

    alerts: List[str] = []
    if per_person_day < 1500 and req.budget_tier == "Premium":
        alerts.append(
            f"Budget mismatch: {format_inr(per_person_day)}/person/day is low for a Premium tier. "
            "Consider switching to Moderate/Budget-friendly or increasing total budget."
        )
    elif per_person_day < 1000:
        alerts.append(
            f"Tight daily allowance ({format_inr(per_person_day)}/person/day). "
            "Prioritize hostels, local eateries, and free walking attractions."
        )
    elif per_person_day > 15000 and req.budget_tier == "Budget-friendly":
        alerts.append(
            f"Generous allowance ({format_inr(per_person_day)}/person/day) for Budget-friendly tier — "
            "you have room to upgrade stays or add experiences."
        )

    return BudgetBreakdown(
        total_budget_inr=total,
        per_day_inr=per_day,
        per_person_inr=per_person,
        per_person_per_day_inr=per_person_day,
        categories=categories,
        alerts=alerts,
    )


def rebalance_budget_breakdown(
    req: TripRequest,
    raw_weights: List[int],
) -> BudgetBreakdown:
    """Recompute budget breakdown from user-adjusted category weights (normalized to 100%)."""
    total_w = sum(max(1, w) for w in raw_weights)
    norm = [max(1, round(max(1, w) * 100 / total_w)) for w in raw_weights]
    norm[0] += 100 - sum(norm)

    total = req.total_budget_inr
    days = req.duration_days
    people = req.traveler_count
    categories: List[BudgetCategorySplit] = []
    allocated_sum = 0

    for idx, (label, pct) in enumerate(zip(BUDGET_CATEGORY_LABELS, norm)):
        if idx == len(BUDGET_CATEGORY_LABELS) - 1:
            amount = total - allocated_sum
        else:
            amount = int(round(total * (pct / 100)))
            allocated_sum += amount
        categories.append(
            BudgetCategorySplit(
                category=label,
                percentage=pct,
                amount_inr=amount,
                per_day_inr=int(round(amount / days)),
                per_person_inr=int(round(amount / people)),
                note=_CATEGORY_NOTES.get(label, ""),
            )
        )

    return BudgetBreakdown(
        total_budget_inr=total,
        per_day_inr=int(round(total / days)),
        per_person_inr=int(round(total / people)),
        per_person_per_day_inr=int(round(total / (days * people))),
        categories=categories,
        alerts=[],
    )
