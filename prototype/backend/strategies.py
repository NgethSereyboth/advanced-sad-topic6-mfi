"""GoF Strategy Pattern for configurable, version-pinned DTI credit scoring."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Mapping

from .amortization import monthly_installment_estimate


def _num(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


class ScoringStrategy(ABC):
    """Abstract credit-scoring strategy with shared verdict routing."""

    name: str = "base"
    default_dti_threshold: float = 35.0
    default_committee_threshold: float = 55.0
    default_group_guarantee_weight: float = 0.0
    default_seasonal_weight: float = 0.0

    def __init__(self, config: Mapping[str, Any] | None = None):
        config = dict(config or {})
        self.config = config
        self.strategy_id = str(config.get("strategy_id") or self.name)
        self.rule_version = str(config.get("rule_version") or "1.0")
        self.dti_threshold = _num(config.get("dti_threshold"), self.default_dti_threshold)
        self.committee_threshold = _num(
            config.get("committee_threshold"), self.default_committee_threshold
        )
        if self.committee_threshold < self.dti_threshold:
            self.committee_threshold = self.dti_threshold
        self.interest_rate = _num(config.get("interest_rate"), 18.0)
        self.default_tenor_months = int(_num(config.get("default_tenor_months"), 12))
        self.repayment_type = str(config.get("repayment_type") or "declining")
        self.group_guarantee_weight = _num(
            config.get("group_guarantee_weight"), self.default_group_guarantee_weight
        )
        self.seasonal_weight = _num(
            config.get("seasonal_weight"), self.default_seasonal_weight
        )

    @staticmethod
    def _baseline(context: Mapping[str, Any]) -> dict[str, Any]:
        monthly_income = _num(
            context.get("monthly_income", context.get("income")), 0.0
        )
        existing_debt = max(
            0.0,
            _num(
                context.get(
                    "existing_monthly_debt", context.get("existing_debt")
                ),
                0.0,
            ),
        )
        proposed = context.get("proposed_installment")
        if proposed is None:
            proposed = monthly_installment_estimate(
                _num(context.get("principal_amount", context.get("principal")), 0.0),
                _num(
                    context.get("annual_interest_rate", context.get("annual_rate")),
                    18.0,
                ),
                int(_num(context.get("term_months", context.get("tenor")), 12)),
                str(context.get("repayment_type") or "declining"),
                context.get("start_date"),
            )
        proposed_installment = max(0.0, _num(proposed, 0.0))
        total_debt = existing_debt + proposed_installment
        raw_dti = 999.99 if monthly_income <= 0 else (total_debt / monthly_income) * 100.0
        return {
            "monthly_income": round(monthly_income, 2),
            "existing_monthly_debt": round(existing_debt, 2),
            "proposed_installment": round(proposed_installment, 2),
            "total_monthly_debt": round(total_debt, 2),
            "raw_dti": round(raw_dti, 2),
        }

    @abstractmethod
    def calculate_dti(self, context: Mapping[str, Any]) -> tuple[float, dict[str, Any]]:
        """Return the effective DTI ratio and strategy-specific breakdown."""

    def score(self, context: Mapping[str, Any]) -> dict[str, Any]:
        dti, details = self.calculate_dti(context)
        dti_ratio = round(max(0.0, float(dti)), 2)
        verdict = self._verdict(dti_ratio)
        breakdown: dict[str, Any] = {
            "strategy": self.name,
            "strategy_id": self.strategy_id,
            "rule_version": self.rule_version,
            "dti_ratio": dti_ratio,
            "dti_threshold": self.dti_threshold,
            "committee_threshold": self.committee_threshold,
            **details,
        }
        breakdown.setdefault("adjustments", [])
        return {
            "strategy": self.name,
            "strategy_id": self.strategy_id,
            "dti_ratio": dti_ratio,
            "verdict": verdict,
            "rule_version": self.rule_version,
            "breakdown": breakdown,
        }

    def calculateDTI(self, context: Mapping[str, Any]) -> dict[str, Any]:
        """Spec-aligned alias for score()."""
        return self.score(context)

    def _verdict(self, dti_ratio: float) -> str:
        if dti_ratio <= self.dti_threshold:
            return "AUTO_APPROVE"
        if dti_ratio <= self.committee_threshold:
            return "COMMITTEE_REVIEW"
        return "DECLINE"


class StandardDTI(ScoringStrategy):
    """Classic debt-to-income ratio using declared income and all monthly debt."""

    name = "StandardDTI"
    default_dti_threshold = 35.0
    default_committee_threshold = 55.0

    def calculate_dti(self, context: Mapping[str, Any]) -> tuple[float, dict[str, Any]]:
        base = self._baseline(context)
        return base["raw_dti"], {
            "method": "standard_dti",
            **base,
            "adjustments": [],
        }


class GroupGuaranteeDTI(ScoringStrategy):
    """DTI mitigated by a verified joint-and-several solidarity group guarantee."""

    name = "GroupGuaranteeDTI"
    default_dti_threshold = 40.0
    default_committee_threshold = 60.0
    default_group_guarantee_weight = 0.15

    def calculate_dti(self, context: Mapping[str, Any]) -> tuple[float, dict[str, Any]]:
        base = self._baseline(context)
        member_count = int(_num(context.get("group_member_count"), 0))
        min_quorum = max(3, int(_num(context.get("group_min_quorum"), 3)))
        quorum_met = member_count >= min_quorum
        quorum_factor = min(1.0, member_count / 5.0) if quorum_met else 0.0
        discount = max(0.0, min(1.0, self.group_guarantee_weight * quorum_factor))
        effective_dti = round(base["raw_dti"] * (1.0 - discount), 2)
        adjustments = []
        if discount > 0:
            adjustments.append(
                {
                    "factor": "group_guarantee",
                    "discount_pct": round(discount * 100.0, 2),
                    "reason": (
                        f"{member_count}-member solidarity group meets "
                        f"quorum of {min_quorum}"
                    ),
                }
            )
        else:
            adjustments.append(
                {
                    "factor": "group_guarantee",
                    "discount_pct": 0.0,
                    "reason": (
                        f"group quorum not met ({member_count}/{min_quorum}); "
                        "no guarantee mitigation applied"
                    ),
                }
            )
        return effective_dti, {
            "method": "group_guarantee_dti",
            **base,
            "group_member_count": member_count,
            "group_min_quorum": min_quorum,
            "quorum_met": quorum_met,
            "group_guarantee_weight": self.group_guarantee_weight,
            "quorum_factor": round(quorum_factor, 4),
            "guarantee_discount_pct": round(discount * 100.0, 2),
            "effective_dti": effective_dti,
            "adjustments": adjustments,
        }


class SeasonalCashFlowDTI(ScoringStrategy):
    """DTI adjusted for rural seasonal cash-flow volatility (harvest vs lean)."""

    name = "SeasonalCashFlowDTI"
    default_dti_threshold = 42.0
    default_committee_threshold = 62.0
    default_seasonal_weight = 0.20

    @staticmethod
    def _season_label(month: int) -> tuple[str, float]:
        if month in (11, 12, 1):
            return "harvest", 1.10
        if month in (3, 4, 5):
            return "lean", 0.85
        return "normal", 1.00

    def calculate_dti(self, context: Mapping[str, Any]) -> tuple[float, dict[str, Any]]:
        base = self._baseline(context)
        capture_month = int(_num(context.get("capture_month"), datetime.now(timezone.utc).month))
        capture_month = min(12, max(1, capture_month))
        label, raw_factor = self._season_label(capture_month)
        if context.get("seasonal_factor") is not None:
            raw_factor = max(0.1, _num(context.get("seasonal_factor"), raw_factor))
            label = "explicit"
        elif context.get("cash_flow_factor") is not None:
            raw_factor = max(0.1, _num(context.get("cash_flow_factor"), raw_factor))
            label = "explicit"

        income_factor = 1.0 + (raw_factor - 1.0) * (1.0 + self.seasonal_weight)
        income_factor = round(max(0.1, income_factor), 4)
        monthly_income = base["monthly_income"]
        adjusted_income = round(monthly_income * income_factor, 2)
        if adjusted_income <= 0:
            effective_dti = 999.99
        else:
            effective_dti = round((base["total_monthly_debt"] / adjusted_income) * 100.0, 2)
        return effective_dti, {
            "method": "seasonal_cash_flow_dti",
            **base,
            "capture_month": capture_month,
            "season_label": label,
            "raw_seasonal_factor": round(raw_factor, 4),
            "seasonal_weight": self.seasonal_weight,
            "applied_income_factor": income_factor,
            "adjusted_monthly_income": adjusted_income,
            "effective_dti": effective_dti,
            "adjustments": [
                {
                    "factor": "seasonal_cash_flow",
                    "season": label,
                    "income_factor": income_factor,
                    "reason": (
                        f"month {capture_month} classified as {label}; "
                        f"income adjusted by {income_factor}"
                    ),
                }
            ],
        }


STRATEGY_CLASSES: dict[str, type[ScoringStrategy]] = {
    "StandardDTI": StandardDTI,
    "GroupGuaranteeDTI": GroupGuaranteeDTI,
    "SeasonalCashFlowDTI": SeasonalCashFlowDTI,
}

_ALIASES: dict[str, str] = {
    "standard": "StandardDTI",
    "standarddti": "StandardDTI",
    "standard_dti": "StandardDTI",
    "groupguaranteedti": "GroupGuaranteeDTI",
    "group_guarantee": "GroupGuaranteeDTI",
    "group_guarantee_dti": "GroupGuaranteeDTI",
    "seasonalcashflowdti": "SeasonalCashFlowDTI",
    "seasonal_cash_flow": "SeasonalCashFlowDTI",
    "seasonal_cash_flow_dti": "SeasonalCashFlowDTI",
}


def resolve_strategy_name(identifier: str | None) -> str | None:
    """Map a strategy class name, DB type, or alias to a canonical class name."""
    if not identifier:
        return None
    raw = str(identifier).strip()
    if raw in STRATEGY_CLASSES:
        return raw
    key = raw.lower().replace("-", "_").replace(" ", "_")
    if key in _ALIASES:
        return _ALIASES[key]
    compact = raw.lower().replace("-", "").replace("_", "").replace(" ", "")
    for name in STRATEGY_CLASSES:
        if name.lower() == compact:
            return name
    return None


def build_strategy(strategy_key: str | None, config: Mapping[str, Any]) -> ScoringStrategy:
    """Instantiate the strategy class for a DB config row."""
    canonical = resolve_strategy_name(strategy_key) or resolve_strategy_name(
        config.get("strategy_type")
    ) or resolve_strategy_name(config.get("strategy_id"))
    if canonical is None:
        raise ValueError(f"unknown scoring strategy '{strategy_key}'")
    return STRATEGY_CLASSES[canonical](config)


def strategy_type_for_name(name: str) -> str:
    mapping = {
        "StandardDTI": "standard_dti",
        "GroupGuaranteeDTI": "group_guarantee_dti",
        "SeasonalCashFlowDTI": "seasonal_cash_flow_dti",
    }
    canonical = resolve_strategy_name(name)
    if canonical is None:
        raise ValueError(f"unknown scoring strategy '{name}'")
    return mapping[canonical]
