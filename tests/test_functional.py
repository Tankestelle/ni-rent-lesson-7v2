from src.manager import Manager
from src.models import ApartmentSettlement, Bill, Parameters, TenantSettlement, Transfer


def test_settlement_due_between_tanants_and_apartment():
    manager = Manager(Parameters())

    settlement: ApartmentSettlement = manager.get_settlement("apart-polanka", 2025, 1)

    tenants_settlements: list[TenantSettlement] = manager.create_tenants_settlements(
        settlement
    )
    assert len(tenants_settlements) == 3

    total_due = sum(
        [tenant_settlement.total_due_pln for tenant_settlement in tenants_settlements]
    )
    assert total_due == settlement.total_due_pln


def test_debtors_calculation():
    manager = Manager(Parameters())

    debtors = manager.get_debtors("apart-polanka", 2025, 1)
    assert len(debtors) == 0

    debtors = manager.get_debtors("apart-polanka", 2025, 2)
    assert len(debtors) == 3


def test_tax_calculation():
    manager = Manager(Parameters())

    tax = manager.calculate_tax(2025, 1, 0.085)
    assert tax == 638  # 0.085 * 7500.0

    tax = manager.calculate_tax(2025, 2, 0.085)
    assert tax == 0


def test_deposits_calculation():
    manager = Manager(Parameters())

    deposit_balance = manager.check_deposits()
    assert deposit_balance == -8700.0  # no deposit in transfers

    manager.transfers.append(
        Transfer(
            tenant="tenant-1",
            date="2025-01-01",
            settlement_year=None,
            settlement_month=None,
            amount_pln=1000.0,
            type="deposit",
        )
    )

    deposit_balance = manager.check_deposits()
    assert deposit_balance == -7700.0  # 1000.0 deposit in transfers


def test_annual_balance_calculation():
    manager = Manager(Parameters())

    annual_balance = manager.get_annual_balance(2025)
    assert annual_balance == 6490.0  # 7500.0 in transfers minus 910.0 in bills

    manager.bills.append(
        Bill(
            apartment="apart-polanka",
            date_due="2025-02-15",
            settlement_year=2025,
            settlement_month=5,
            amount_pln=500.0,
            type="rent",
        )
    )

    manager.bills.append(
        Bill(
            apartment="apart-polanka",
            date_due="2025-02-15",
            settlement_year=2025,
            settlement_month=5,
            amount_pln=4500.0,
            type="renovation",
        )
    )

    annual_balance = manager.get_annual_balance(2025)
    assert (
        annual_balance == 1490.0
    )  # 7500.0 in transfers minus 910.0 in bills minus new bills 500.0 and 4500.0


def test_apartment_has_any_bills():
    manager = Manager(Parameters())

    has_bills = manager.has_any_bills("apart-polanka", 2025, 1)
    assert has_bills == True

    has_bills = manager.has_any_bills("apart-polanka", 2025, 3)
    assert has_bills == False


def test_validate_transfers_detects_out_of_bounds_amounts():
    params = Parameters(min_transfer_pln=10.0, max_transfer_pln=10000.0)
    manager = Manager(params)

    too_low = Transfer(
        amount_pln=5.0,
        date="2025-01-10",
        settlement_year=2025,
        settlement_month=1,
        tenant="tenant-1",
    )
    on_min_boundary = Transfer(
        amount_pln=10.0,
        date="2025-01-11",
        settlement_year=2025,
        settlement_month=1,
        tenant="tenant-1",
    )
    on_max_boundary = Transfer(
        amount_pln=10000.0,
        date="2025-01-12",
        settlement_year=2025,
        settlement_month=1,
        tenant="tenant-2",
    )
    too_high = Transfer(
        amount_pln=15000.0,
        date="2025-01-13",
        settlement_year=2025,
        settlement_month=1,
        tenant="tenant-3",
    )

    manager.transfers = [too_low, on_min_boundary, on_max_boundary, too_high]

    invalid = manager.validate_transfers()

    assert too_low in invalid
    assert too_high in invalid
    assert on_min_boundary not in invalid
    assert on_max_boundary not in invalid
    assert len(invalid) == 2


def test_validate_transfers_returns_empty_list_when_all_valid():
    params = Parameters(min_transfer_pln=100.0, max_transfer_pln=5000.0)
    manager = Manager(params)
    manager.transfers = [
        Transfer(
            amount_pln=2500.0,
            date="2025-01-04",
            settlement_year=2025,
            settlement_month=1,
            tenant="tenant-1",
        )
    ]

    assert manager.validate_transfers() == []

