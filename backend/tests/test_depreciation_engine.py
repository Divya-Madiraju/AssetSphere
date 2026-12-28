"""Unit tests for straight-line, declining-balance, and disposal accounting math."""

from datetime import date
from decimal import Decimal

import pytest

from app.core.exceptions import ValidationDomainError
from app.services.depreciation_engine import (
    compute_depreciation_schedule,
    compute_disposal_gain_loss,
)


def test_straight_line_schedule_reaches_salvage_exactly() -> None:
    """Straight-line schedule amortizes cost down to salvage value across useful life."""
    schedule = compute_depreciation_schedule(
        acquisition_cost=Decimal("10000.00"),
        salvage_value=Decimal("1000.00"),
        useful_life_months=36,
        method="straight_line",
        start_date=date(2026, 1, 15),
    )
    assert len(schedule) == 36
    assert schedule[0].opening_book_value == Decimal("10000.00")
    assert schedule[0].depreciation_expense == Decimal("250.00")
    assert schedule[-1].closing_book_value == Decimal("1000.00")
    assert schedule[-1].accumulated_depreciation == Decimal("9000.00")


def test_declining_balance_schedule_frontloads_expense_and_respects_salvage() -> None:
    """Double-declining balance produces higher early expense and stops at salvage."""
    schedule = compute_depreciation_schedule(
        acquisition_cost=Decimal("12000.00"),
        salvage_value=Decimal("2000.00"),
        useful_life_months=24,
        method="declining_balance",
        start_date=date(2026, 1, 31),
        declining_factor=Decimal("2.0"),
    )
    assert len(schedule) == 24
    assert schedule[0].depreciation_expense == Decimal("1000.00")
    assert schedule[1].depreciation_expense < schedule[0].depreciation_expense
    assert schedule[-1].closing_book_value == Decimal("2000.00")
    # Feb day clamping check
    assert schedule[1].period_date == date(2026, 2, 28)


def test_disposal_gain_loss_and_validation_guards() -> None:
    """Disposal calculates gain/loss accurately and invalid parameters raise errors."""
    gain = compute_disposal_gain_loss(
        acquisition_cost=Decimal("5000.00"),
        accumulated_depreciation=Decimal("3200.00"),
        disposal_proceeds=Decimal("2100.00"),
    )
    assert gain.net_book_value == Decimal("1800.00")
    assert gain.gain_or_loss == Decimal("300.00")

    loss = compute_disposal_gain_loss(
        acquisition_cost=Decimal("5000.00"),
        accumulated_depreciation=Decimal("3200.00"),
        disposal_proceeds=Decimal("1200.00"),
    )
    assert loss.gain_or_loss == Decimal("-600.00")

    with pytest.raises(ValidationDomainError):
        compute_depreciation_schedule(
            acquisition_cost=Decimal("1000.00"),
            salvage_value=Decimal("1500.00"),
            useful_life_months=12,
            method="straight_line",
            start_date=date(2026, 1, 1),
        )
