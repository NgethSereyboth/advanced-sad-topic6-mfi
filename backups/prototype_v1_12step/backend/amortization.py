"""GoF Factory Pattern for dynamic loan amortization schedules.

Supports flat (equal principal + flat interest), declining balance (annuity EMI),
and seasonal (harvest-weighted principal allocation on declining balance).
All money is computed with Decimal and rounded half-up to two decimals; the final
installment absorbs rounding residue so balance_after is always exactly 0.00 and
installments sum to principal + total interest.
"""

from __future__ import annotations

import calendar
from abc import ABC, abstractmethod
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

CENT = Decimal("0.01")


def _q(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _d(value: Any) -> Decimal:
    return Decimal(str(value))


def _parse_date(value: str | date | datetime | None) -> date:
    if value is None:
        return date.today()
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date()


def add_months(start: date, months: int) -> date:
    """Add calendar months, clamping to the last day of the target month."""
    total = start.month - 1 + months
    year = start.year + total // 12
    month = total % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


class AmortizationCalculator(ABC):
    """Abstract schedule builder product."""

    schedule_type: str = "base"

    def __init__(self, principal: Any, annual_rate: Any, term_months: int):
        self.principal = _q(_d(principal))
        self.annual_rate = _d(annual_rate)
        self.term_months = int(term_months)
        if self.principal <= 0:
            raise ValueError("principal must be greater than zero")
        if self.term_months <= 0:
            raise ValueError("term_months must be greater than zero")
        if self.annual_rate < 0:
            raise ValueError("annual_rate cannot be negative")
        self.monthly_rate = self.annual_rate / Decimal("100") / Decimal("12")

    @abstractmethod
    def _components(self) -> list[tuple[Decimal, Decimal]]:
        """Return (principal_component, interest_component) per period."""

    def _components_for_start(self, start: date) -> list[tuple[Decimal, Decimal]]:
        return self._components()

    def build(self, start_date: str | date | datetime | None = None) -> dict[str, Any]:
        start = _parse_date(start_date)
        components = self._components_for_start(start)
        if len(components) != self.term_months:
            raise ValueError("calculator returned the wrong number of installments")

        rows: list[dict[str, Any]] = []
        opening = self.principal
        total_principal = Decimal("0.00")
        total_interest = Decimal("0.00")

        for idx, (principal_part, interest_part) in enumerate(components, start=1):
            principal_part = _q(principal_part)
            interest_part = _q(interest_part)
            if principal_part < 0 or interest_part < 0:
                raise ValueError("negative schedule component")
            if idx == self.term_months:
                principal_part = opening
            elif principal_part > opening:
                principal_part = opening
            balance_after = _q(opening - principal_part)
            if idx == self.term_months:
                balance_after = Decimal("0.00")
            installment = _q(principal_part + interest_part)
            if installment <= 0:
                raise ValueError("installment_amount must be positive")
            rows.append(
                {
                    "installment_no": idx,
                    "installment_id": f"INS-{idx:03d}",
                    "due_date": add_months(start, idx).isoformat(),
                    "opening_balance": float(_q(opening)),
                    "installment_amount": float(installment),
                    "principal_component": float(principal_part),
                    "interest_component": float(interest_part),
                    "balance_after": float(balance_after),
                }
            )
            total_principal += principal_part
            total_interest += interest_part
            opening = balance_after

        if rows[-1]["balance_after"] != 0.0:
            raise ValueError("final balance_after must be 0.00")
        if _q(total_principal) != self.principal:
            raise ValueError("principal components do not sum to principal")

        return {
            "schedule_type": self.schedule_type,
            "principal_amount": float(self.principal),
            "annual_interest_rate": float(self.annual_rate),
            "term_months": self.term_months,
            "start_date": start.isoformat(),
            "total_principal": float(_q(total_principal)),
            "total_interest": float(_q(total_interest)),
            "total_payable": float(_q(self.principal + total_interest)),
            "installment_count": self.term_months,
            "rows": rows,
        }


class FlatSchedule(AmortizationCalculator):
    """Equal principal slices with flat monthly interest on original principal."""

    schedule_type = "flat"

    def _components(self) -> list[tuple[Decimal, Decimal]]:
        interest = _q(self.principal * self.monthly_rate)
        base_principal = _q(self.principal / Decimal(self.term_months))
        remaining = self.principal
        result: list[tuple[Decimal, Decimal]] = []
        for idx in range(1, self.term_months + 1):
            if idx == self.term_months:
                part = remaining
            else:
                part = min(base_principal, remaining)
                # Keep at least one cent for each remaining period when possible.
                remaining_periods = self.term_months - idx
                if remaining - part < Decimal("0.01") * remaining_periods:
                    part = max(Decimal("0.00"), remaining - Decimal("0.01") * remaining_periods)
            remaining -= part
            result.append((part, interest))
        return result


class DecliningSchedule(AmortizationCalculator):
    """Level annuity EMI on declining balance."""

    schedule_type = "declining"

    def _components(self) -> list[tuple[Decimal, Decimal]]:
        n = self.term_months
        r = self.monthly_rate
        if r == 0:
            base = _q(self.principal / Decimal(n))
            remaining = self.principal
            result = []
            for idx in range(1, n + 1):
                part = remaining if idx == n else min(base, remaining)
                remaining -= part
                result.append((part, Decimal("0.00")))
            return result

        factor = (Decimal("1") + r) ** n
        emi = _q(self.principal * r * factor / (factor - Decimal("1")))
        opening = self.principal
        result: list[tuple[Decimal, Decimal]] = []
        for idx in range(1, n + 1):
            interest = _q(opening * r)
            if idx == n:
                principal_part = opening
            else:
                principal_part = _q(emi - interest)
                if principal_part < 0:
                    principal_part = Decimal("0.00")
                if principal_part > opening:
                    principal_part = opening
            opening -= principal_part
            result.append((principal_part, interest))
        return result


class SeasonalSchedule(AmortizationCalculator):
    """Declining-balance schedule with harvest-season weighted principal payments."""

    schedule_type = "seasonal"

    @staticmethod
    def _weight_for_month(month: int) -> Decimal:
        if month in (11, 12, 1):  # rice harvest: higher capacity
            return Decimal("1.80")
        if month in (3, 4, 5):  # planting / lean season
            return Decimal("0.55")
        return Decimal("1.00")

    def _components(self) -> list[tuple[Decimal, Decimal]]:
        return self._allocate(date.today(), self.term_months, self.monthly_rate)

    def _components_for_start(self, start: date) -> list[tuple[Decimal, Decimal]]:
        return self._allocate(start, self.term_months, self.monthly_rate)

    def _allocate(
        self, start: date, n: int, r: Decimal
    ) -> list[tuple[Decimal, Decimal]]:
        weights = [
            self._weight_for_month(add_months(start, idx).month) for idx in range(1, n + 1)
        ]
        total_weight = sum(weights)
        remaining = self.principal
        remaining_weight = total_weight
        result: list[tuple[Decimal, Decimal]] = []
        for idx in range(1, n + 1):
            opening = remaining
            interest = _q(opening * r)
            if idx == n:
                principal_part = remaining
            else:
                weight = weights[idx - 1]
                principal_part = _q(remaining * weight / remaining_weight)
                principal_part = min(principal_part, remaining)
                remaining_weight -= weight
            remaining -= principal_part
            result.append((principal_part, interest))
        return result


class ScheduleFactory:
    """Creates the appropriate amortization calculator and resulting schedule."""

    _CALCULATORS: dict[str, type[AmortizationCalculator]] = {
        "flat": FlatSchedule,
        "declining": DecliningSchedule,
        "seasonal": SeasonalSchedule,
    }

    @classmethod
    def supported_types(cls) -> list[str]:
        return list(cls._CALCULATORS.keys())

    @classmethod
    def create(
        cls,
        principal: Any,
        annual_rate: Any = None,
        term_months: int | None = None,
        schedule_type: str = "declining",
        start_date: str | date | datetime | None = None,
        **aliases: Any,
    ) -> dict[str, Any]:
        if annual_rate is None:
            annual_rate = aliases.pop("rate", aliases.pop("interest_rate", 0.0))
        if term_months is None:
            term_months = aliases.pop("tenor", aliases.pop("months", None))
        if term_months is None:
            raise ValueError("term_months (or tenor) is required")
        alias_type = aliases.pop("type", aliases.pop("repayment_type", None))
        if alias_type is not None:
            schedule_type = alias_type
        key = (schedule_type or "declining").strip().lower()
        calculator_cls = cls._CALCULATORS.get(key)
        if calculator_cls is None:
            raise ValueError(
                f"unsupported schedule type '{schedule_type}'; "
                f"expected one of {', '.join(cls._CALCULATORS)}"
            )
        calculator = calculator_cls(principal, annual_rate, int(term_months))
        schedule = calculator.build(start_date)
        _assert_clean_schedule(schedule)
        return schedule


def _assert_clean_schedule(schedule: dict[str, Any]) -> None:
    rows = schedule["rows"]
    if not rows:
        raise ValueError("empty amortization schedule")
    if rows[-1]["balance_after"] != 0.0:
        raise ValueError("final balance_after must equal 0.00")
    total_principal = _q(sum((_d(r["principal_component"]) for r in rows), Decimal("0")))
    total_interest = _q(sum((_d(r["interest_component"]) for r in rows), Decimal("0")))
    total_installments = _q(sum((_d(r["installment_amount"]) for r in rows), Decimal("0")))
    principal = _q(_d(schedule["principal_amount"]))
    if total_principal != principal:
        raise ValueError("principal components do not sum to principal")
    if total_installments != _q(principal + total_interest):
        raise ValueError("installments do not sum to principal + total interest")


def monthly_installment_estimate(
    principal: Any,
    annual_rate: Any,
    term_months: int,
    repayment_type: str = "declining",
    start_date: str | date | datetime | None = None,
) -> float:
    schedule = ScheduleFactory.create(
        principal, annual_rate, term_months, repayment_type, start_date
    )
    total = sum(_d(r["installment_amount"]) for r in schedule["rows"])
    return float(_q(total / Decimal(schedule["installment_count"])))
