"""Comprehensive edge-case tests for the financial depreciation and disposal engine."""

from datetime import date
from decimal import Decimal

import pytest

from app.core.exceptions import ValidationDomainError
from app.services.depreciation_engine import (
    compute_depreciation_schedule,
    compute_disposal_gain_loss,
)


def test_straight_line_closes_residual_cents_to_salvage() -> None:
    """Remainder cents from repeating decimals close accurately on final useful month."""
    points = compute_depreciation_schedule(
        acquisition_cost=Decimal("1000.00"),
        salvage_value=Decimal("0.00"),
        useful_life_months=3,
        method="straight_line",
        start_date=date(2026, 1, 1),
    )
    assert len(points) == 3
    assert points[-1].closing_book_value == Decimal("0.00")
    assert points[-1].accumulated_depreciation == Decimal("1000.00")
    assert sum(p.depreciation_expense for p in points) == Decimal("1000.00")


def test_declining_balance_reaches_exact_salvage_with_sl_floor() -> None:
    """Declining balance switches to straight-line floor so book value lands at salvage."""
    points = compute_depreciation_schedule(
        acquisition_cost=Decimal("12000.00"),
        salvage_value=Decimal("1200.00"),
        useful_life_months=24,
        method="declining_balance",
        start_date=date(2025, 1, 1),
        declining_factor=Decimal("2.0"),
    )
    assert len(points) == 24
    assert points[0].depreciation_expense > points[12].depreciation_expense
    assert points[-1].closing_book_value == Decimal("1200.00")
    assert points[-1].accumulated_depreciation == Decimal("10800.00")


def test_month_end_calendar_clamping_across_leap_and_non_leap_feb() -> None:
    """January 31 start date clamps cleanly to Feb 29 in leap years and Feb 28 otherwise."""
    leap_points = compute_depreciation_schedule(
        acquisition_cost=Decimal("1000.00"),
        salvage_value=Decimal("0.00"),
        useful_life_months=3,
        method="straight_line",
        start_date=date(2024, 1, 31),
    )
    assert [p.period_date for p in leap_points] == [
        date(2024, 1, 31),
        date(2024, 2, 29),
        date(2024, 3, 31),
    ]

    non_leap_points = compute_depreciation_schedule(
        acquisition_cost=Decimal("1000.00"),
        salvage_value=Decimal("0.00"),
        useful_life_months=3,
        method="straight_line",
        start_date=date(2025, 1, 31),
    )
    assert non_leap_points[1].period_date == date(2025, 2, 28)


def test_zero_depreciable_base_produces_zero_expenses() -> None:
    """Assets whose salvage equals acquisition cost record zero monthly expense."""
    points = compute_depreciation_schedule(
        acquisition_cost=Decimal("5000.00"),
        salvage_value=Decimal("5000.00"),
        useful_life_months=12,
        method="straight_line",
        start_date=date(2026, 1, 1),
    )
    assert all(p.depreciation_expense == Decimal("0.00") for p in points)
    assert all(p.closing_book_value == Decimal("5000.00") for p in points)


def test_validation_guards_on_schedule_and_disposal() -> None:
    """Invalid inputs raise deterministic ValidationDomainError."""
    with pytest.raises(ValidationDomainError):
        compute_depreciation_schedule(
            acquisition_cost=Decimal("1000.00"),
            salvage_value=Decimal("1500.00"),
            useful_life_months=12,
            method="straight_line",
            start_date=date(2026, 1, 1),
        )

    with pytest.raises(ValidationDomainError):
        compute_depreciation_schedule(
            acquisition_cost=Decimal("1000.00"),
            salvage_value=Decimal("0.00"),
            useful_life_months=12,
            method="sum_of_years",
            start_date=date(2026, 1, 1),
        )

    with pytest.raises(ValidationDomainError):
        compute_disposal_gain_loss(
            acquisition_cost=Decimal("5000.00"),
            accumulated_depreciation=Decimal("1000.00"),
            disposal_proceeds=Decimal("-10.00"),
        )


def test_disposal_gain_loss_calculations() -> None:
    """Disposal helper accurately reports net book value, gain, and loss."""
    gain = compute_disposal_gain_loss(
        acquisition_cost=Decimal("10000.00"),
        accumulated_depreciation=Decimal("6000.00"),
        disposal_proceeds=Decimal("5250.00"),
    )
    assert gain.net_book_value == Decimal("4000.00")
    assert gain.gain_or_loss == Decimal("1250.00")

    loss = compute_disposal_gain_loss(
        acquisition_cost=Decimal("10000.00"),
        accumulated_depreciation=Decimal("2000.00"),
        disposal_proceeds=Decimal("3000.00"),
    )
    assert loss.net_book_value == Decimal("8000.00")
    assert loss.gain_or_loss == Decimal("-5000.00")
