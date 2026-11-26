"""Deterministic, assumption-explicit WI Corporate Digital Twin primitives.

The calculators are scenario tools, not forecasts or execution authority. They only
calculate from supplied inputs and always return the assumptions used.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


def _non_negative(value: float, name: str) -> float:
    """Reject booleans, negative numbers and non-finite numeric inputs."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a non-negative number")
    if value < 0 or value != value or value in (float("inf"), float("-inf")):
        raise ValueError(f"{name} must be finite and non-negative")
    return float(value)


def _rate(value: float, name: str) -> float:
    """Validate a percentage expressed as a fraction between zero and one."""
    result = _non_negative(value, name)
    if result > 1:
        raise ValueError(f"{name} must be between 0 and 1")
    return result


@dataclass(frozen=True)
class SubscriptionInputs:
    """Inputs for a simplified monthly subscription contribution model."""

    paying_users: int
    monthly_price: float
    payment_fee_rate: float
    fixed_fee_per_transaction: float
    variable_cost_per_user: float
    fixed_monthly_costs: float
    refund_rate: float = 0.0
    currency: str = "EUR"


def subscription_economics(inputs: SubscriptionInputs) -> dict[str, Any]:
    """Calculate a transparent monthly contribution scenario from explicit inputs.

    Taxes, VAT remittance, app-store commissions, FX, chargebacks, salaries and
    acquisition costs are excluded unless represented in the supplied costs.
    """
    if isinstance(inputs.paying_users, bool) or not isinstance(inputs.paying_users, int) or inputs.paying_users < 0:
        raise ValueError("paying_users must be a non-negative integer")
    if not isinstance(inputs.currency, str) or len(inputs.currency) != 3 or not inputs.currency.isalpha():
        raise ValueError("currency must be a three-letter code")
    price = _non_negative(inputs.monthly_price, "monthly_price")
    fee_rate = _rate(inputs.payment_fee_rate, "payment_fee_rate")
    fixed_fee = _non_negative(inputs.fixed_fee_per_transaction, "fixed_fee_per_transaction")
    variable_cost = _non_negative(inputs.variable_cost_per_user, "variable_cost_per_user")
    fixed_costs = _non_negative(inputs.fixed_monthly_costs, "fixed_monthly_costs")
    refund_rate = _rate(inputs.refund_rate, "refund_rate")

    gross = inputs.paying_users * price
    refunds = gross * refund_rate
    payment_fees = gross * fee_rate + inputs.paying_users * fixed_fee
    variable_costs = inputs.paying_users * variable_cost
    net_after_refunds = gross - refunds
    contribution = net_after_refunds - payment_fees - variable_costs - fixed_costs
    margin = contribution / net_after_refunds if net_after_refunds else None
    return {
        "model": "subscription_unit_economics",
        "currency": inputs.currency.upper(),
        "period": "monthly",
        "inputs": asdict(inputs),
        "outputs": {
            "gross_revenue": round(gross, 2),
            "refunds": round(refunds, 2),
            "revenue_after_refunds": round(net_after_refunds, 2),
            "payment_fees": round(payment_fees, 2),
            "variable_costs": round(variable_costs, 2),
            "fixed_monthly_costs": round(fixed_costs, 2),
            "contribution": round(contribution, 2),
            "contribution_margin": round(margin, 6) if margin is not None else None,
        },
        "exclusions": [
            "Tax and VAT obligations", "App-store commissions unless included in fees",
            "Customer acquisition costs unless included in fixed or variable costs",
            "FX, chargebacks, refunds beyond the supplied refund rate, and one-off costs",
        ],
        "interpretation": "Deterministic scenario from user-supplied assumptions; not a forecast or accounting statement.",
    }


def capacity_scenario(*, available_agents: int, hours_per_agent: float,
                      focus_factor: float, estimated_task_hours: float) -> dict[str, Any]:
    """Compare nominal team capacity with estimated task demand."""
    if isinstance(available_agents, bool) or not isinstance(available_agents, int) or available_agents < 0:
        raise ValueError("available_agents must be a non-negative integer")
    hours = _non_negative(hours_per_agent, "hours_per_agent")
    focus = _rate(focus_factor, "focus_factor")
    demand = _non_negative(estimated_task_hours, "estimated_task_hours")
    gross_capacity = available_agents * hours
    effective_capacity = gross_capacity * focus
    return {
        "model": "team_capacity",
        "inputs": {"available_agents": available_agents, "hours_per_agent": hours,
                   "focus_factor": focus, "estimated_task_hours": demand},
        "outputs": {"gross_capacity_hours": round(gross_capacity, 2),
                    "effective_capacity_hours": round(effective_capacity, 2),
                    "estimated_demand_hours": round(demand, 2),
                    "capacity_surplus_hours": round(effective_capacity - demand, 2),
                    "capacity_sufficient": effective_capacity >= demand},
        "interpretation": "Capacity estimate only; agent availability, skill fit, dependencies and uncertainty must be evaluated separately.",
    }
