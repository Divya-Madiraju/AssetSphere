"""Pure financial depreciation schedule and disposal gain/loss calculation engine."""

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from app.core.exceptions import ValidationDomainError

CENT = Decimal("0.01")


def _round_money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _add_months(start: date, months: int) -> date:
    month_idx = start.month - 1 + months
    year = start.year + month_idx // 12
    month = month_idx % 12 + 1
    # Clamp day to valid calendar day of target month
    days_in_month = [
        31,
        29 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 28,
        31,
        30,
        31,
        30,
        31,
        31,
        30,
        31,
        30,
        31,
    ][month - 1]
    return date(year, month, min(start.day, days_in_month))


@dataclass(frozen=True)
class DepreciationSchedulePoint:
    """Single monthly period in an asset depreciation schedule."""

    period_index: int
    period_date: date
    opening_book_value: Decimal
    depreciation_expense: Decimal
    accumulated_depreciation: Decimal
    closing_book_value: Decimal


@dataclass(frozen=True)
class DisposalCalculation:
    """Financial gain/loss summary upon asset retirement or sale."""

    acquisition_cost: Decimal
    accumulated_depreciation: Decimal
    net_book_value: Decimal
    disposal_proceeds: Decimal
    gain_or_loss: Decimal


def compute_depreciation_schedule(
    *,
    acquisition_cost: Decimal,
    salvage_value: Decimal,
    useful_life_months: int,
    method: str,
    start_date: date,
    declining_factor: Decimal = Decimal("2.0"),
) -> list[DepreciationSchedulePoint]:
    """Generate a monthly straight-line or declining-balance depreciation schedule."""
    if acquisition_cost < Decimal("0"):
        raise ValidationDomainError("Acquisition cost cannot be negative")
    if salvage_value < Decimal("0") or salvage_value > acquisition_cost:
        raise ValidationDomainError("Salvage value must be between 0 and acquisition cost")
    if useful_life_months <= 0:
        raise ValidationDomainError("Useful life in months must be greater than zero")
    if method not in {"straight_line", "declining_balance"}:
        raise ValidationDomainError(f"Unsupported depreciation method: {method}")
    if declining_factor <= Decimal("0"):
        raise ValidationDomainError("Declining factor must be positive")

    cost = _round_money(acquisition_cost)
    salvage = _round_money(salvage_value)
    depreciable_base = cost - salvage

    if depreciable_base == Decimal("0.00"):
        return [
            DepreciationSchedulePoint(
                period_index=idx,
                period_date=_add_months(start_date, idx - 1),
                opening_book_value=cost,
                depreciation_expense=Decimal("0.00"),
                accumulated_depreciation=Decimal("0.00"),
                closing_book_value=cost,
            )
            for idx in range(1, useful_life_months + 1)
        ]

    schedule: list[DepreciationSchedulePoint] = []
    book_value = cost
    accumulated = Decimal("0.00")

    monthly_sl = depreciable_base / Decimal(useful_life_months)
    monthly_db_rate = (declining_factor / Decimal(useful_life_months))

    for idx in range(1, useful_life_months + 1):
        opening = book_value
        remaining_depreciable = max(opening - salvage, Decimal("0.00"))

        if remaining_depreciable == Decimal("0.00"):
            expense = Decimal("0.00")
        elif idx == useful_life_months:
            # Close residual rounding difference cleanly to salvage value at end of useful life
            expense = remaining_depreciable
        elif method == "straight_line":
            expense = min(_round_money(monthly_sl), remaining_depreciable)
        else:
            raw_db = _round_money(opening * monthly_db_rate)
            # Switch-to-straight-line safeguard ensures full amortization within useful life
            remaining_periods = useful_life_months - idx + 1
            sl_floor = _round_money(remaining_depreciable / Decimal(remaining_periods))
            expense = min(max(raw_db, sl_floor), remaining_depreciable)

        accumulated = _round_money(accumulated + expense)
        book_value = _round_money(cost - accumulated)
        schedule.append(
            DepreciationSchedulePoint(
                period_index=idx,
                period_date=_add_months(start_date, idx - 1),
                opening_book_value=opening,
                depreciation_expense=expense,
                accumulated_depreciation=accumulated,
                closing_book_value=book_value,
            )
        )

    return schedule


def compute_disposal_gain_loss(
    *,
    acquisition_cost: Decimal,
    accumulated_depreciation: Decimal,
    disposal_proceeds: Decimal,
) -> DisposalCalculation:
    """Compute net book value and financial gain or loss from disposal."""
    if acquisition_cost < Decimal("0") or accumulated_depreciation < Decimal("0"):
        raise ValidationDomainError("Cost and accumulated depreciation must be non-negative")
    if disposal_proceeds < Decimal("0"):
        raise ValidationDomainError("Disposal proceeds cannot be negative")

    cost = _round_money(acquisition_cost)
    accum = min(_round_money(accumulated_depreciation), cost)
    nbv = _round_money(cost - accum)
    proceeds = _round_money(disposal_proceeds)
    gain_or_loss = _round_money(proceeds - nbv)
    return DisposalCalculation(
        acquisition_cost=cost,
        accumulated_depreciation=accum,
        net_book_value=nbv,
        disposal_proceeds=proceeds,
        gain_or_loss=gain_or_loss,
    )
