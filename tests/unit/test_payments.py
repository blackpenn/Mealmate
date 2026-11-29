"""Payments: the bKash SDK (network) and the repositories are MOCKED."""
from unittest.mock import Mock, create_autospec

import pytest

from app.errors import NotFoundError, PaymentError, ValidationError
from app.members.repository import Member, MemberRepository
from app.payments.gateways import (BkashAdapter, BkashClient, CashGateway,
                                   PaymentGateway, PaymentGatewayFactory,
                                   PaymentResult)
from app.payments.repository import DepositRepository
from app.payments.service import PaymentService


# ---------------- Adapter ----------------
@pytest.fixture
def bkash_client():
    client = create_autospec(BkashClient, instance=True)
    client.create_payment.return_value = {"statusCode": "0000", "paymentID": "TR1"}
    client.execute_payment.return_value = {"statusCode": "0000",
                                           "transactionStatus": "Completed",
                                           "trxID": "BK123"}
    return client


def test_adapter_success(bkash_client):
    result = BkashAdapter(bkash_client).pay(500, "01712345678")
    assert result == PaymentResult(True, "BK123", "Paid with bKash")
    # the adapter converts our float amount into bKash's string format
    bkash_client.create_payment.assert_called_once_with("500.00", "01712345678")
    bkash_client.execute_payment.assert_called_once_with("TR1")


def test_adapter_create_failure(bkash_client):
    bkash_client.create_payment.return_value = {"statusCode": "2023",
                                                "statusMessage": "Insufficient Balance"}
    result = BkashAdapter(bkash_client).pay(500, "01712345678")
    assert not result.success and result.message == "Insufficient Balance"
    bkash_client.execute_payment.assert_not_called()


def test_adapter_execute_not_completed(bkash_client):
    bkash_client.execute_payment.return_value = {"transactionStatus": "Initiated"}
    assert BkashAdapter(bkash_client).pay(500, "01712345678").success is False


def test_adapter_network_error(bkash_client):
    bkash_client.create_payment.side_effect = ConnectionError("timeout")
    result = BkashAdapter(bkash_client).pay(500, "01712345678")
    assert not result.success and "unreachable" in result.message


# ---------------- Factory ----------------
def test_factory_creates_gateways():
    assert isinstance(PaymentGatewayFactory.create("cash"), CashGateway)
    assert isinstance(PaymentGatewayFactory.create("bkash"), BkashAdapter)


def test_factory_unknown_method():
    with pytest.raises(ValueError):
        PaymentGatewayFactory.create("paypal")


def test_factory_register_new_method(monkeypatch):
    monkeypatch.setattr(PaymentGatewayFactory, "_creators",
                        dict(PaymentGatewayFactory._creators))
    fake = Mock(spec=PaymentGateway)
    PaymentGatewayFactory.register("nagad", lambda: fake)
    assert PaymentGatewayFactory.create("nagad") is fake
    assert "nagad" in PaymentGatewayFactory.methods()


def test_cash_always_succeeds():
    result = CashGateway().pay(100, "01712345678")
    assert result.success and result.reference.startswith("CASH-")


# ---------------- PaymentService ----------------
@pytest.fixture
def setup():
    deposits = create_autospec(DepositRepository, instance=True)
    deposits.add.side_effect = lambda d: d
    members = create_autospec(MemberRepository, instance=True)
    members.get.return_value = Member("Mahi", "214", "01712345678", "2026-11-01", id=1)
    gateway = Mock(spec=PaymentGateway)
    gateway.pay.return_value = PaymentResult(True, "REF1", "ok")
    factory = Mock()
    factory.create.return_value = gateway
    return PaymentService(deposits, members, factory), deposits, gateway, factory


def test_successful_deposit_is_saved_with_gateway_reference(setup):
    service, deposits, gateway, factory = setup
    deposit = service.deposit(1, "2000", "bkash", "2026-11-20")
    factory.create.assert_called_once_with("bkash")
    gateway.pay.assert_called_once_with(2000.0, "01712345678")
    assert deposit.reference == "REF1" and deposit.amount == 2000.0
    deposits.add.assert_called_once()


def test_failed_payment_is_not_saved(setup):
    service, deposits, gateway, _ = setup
    gateway.pay.return_value = PaymentResult(False, message="Insufficient Balance")
    with pytest.raises(PaymentError, match="Insufficient"):
        service.deposit(1, 2000, "bkash", "2026-11-20")
    deposits.add.assert_not_called()


@pytest.mark.parametrize("amount", [0, -10, "lots"])
def test_bad_amount(setup, amount):
    service, _, gateway, _ = setup
    with pytest.raises(ValidationError):
        service.deposit(1, amount, "cash", "2026-11-20")
    gateway.pay.assert_not_called()


def test_unknown_member(setup):
    service, _, gateway, _ = setup
    service.member_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        service.deposit(7, 100, "cash", "2026-11-20")
    gateway.pay.assert_not_called()


def test_unknown_method_becomes_validation_error(setup):
    service, *_ = setup
    service.factory = PaymentGatewayFactory
    with pytest.raises(ValidationError, match="Unknown payment method"):
        service.deposit(1, 100, "paypal", "2026-11-20")
