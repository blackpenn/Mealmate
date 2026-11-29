"""Payment gateways for member deposits.

Design pattern: ADAPTER (structural)
------------------------------------
`BkashClient` stands in for a third-party SDK. Its interface is not ours:
amounts are strings, it takes two calls (create + execute) and it answers
with dictionaries full of bKash status codes.
`BkashAdapter` wraps it so it looks like every other `PaymentGateway`:
one `pay(amount, phone)` call that returns a `PaymentResult`.

Design pattern: FACTORY METHOD (creational)
-------------------------------------------
`PaymentGatewayFactory.create("bkash")` decides which gateway class to build.
The rest of the app never writes `BkashAdapter(BkashClient())` itself, so a
new method (e.g. Nagad) is added by registering one more creator.
"""
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class PaymentResult:
    success: bool
    reference: str = ""
    message: str = ""


class PaymentGateway(ABC):
    """What the app expects from any payment method."""

    @abstractmethod
    def pay(self, amount, payer_phone):
        """Take `amount` taka from `payer_phone`; return a PaymentResult."""


class CashGateway(PaymentGateway):
    """Cash handed to the manager: always succeeds, gets a local receipt number."""

    def pay(self, amount, payer_phone):
        return PaymentResult(True, "CASH-" + uuid.uuid4().hex[:8].upper(), "Cash received")


class BkashClient:
    """Simulated bKash Tokenized Checkout SDK (a real one would call the bKash API
    over the network). Kept deliberately different from our interface."""

    def create_payment(self, amount, payer_reference):
        # amount is a string like "500.00", as the real API expects
        return {"statusCode": "0000", "paymentID": "TR" + uuid.uuid4().hex[:10].upper()}

    def execute_payment(self, payment_id):
        return {"statusCode": "0000", "transactionStatus": "Completed",
                "trxID": "BK" + uuid.uuid4().hex[:8].upper()}


class BkashAdapter(PaymentGateway):
    """Adapts BkashClient to the PaymentGateway interface."""

    SUCCESS = "0000"

    def __init__(self, client):
        self.client = client

    def pay(self, amount, payer_phone):
        try:
            created = self.client.create_payment(f"{amount:.2f}", payer_phone)
            if created.get("statusCode") != self.SUCCESS:
                return PaymentResult(False, message=created.get("statusMessage", "bKash create failed"))
            executed = self.client.execute_payment(created["paymentID"])
            if executed.get("transactionStatus") != "Completed":
                return PaymentResult(False, message=executed.get("statusMessage", "bKash payment not completed"))
            return PaymentResult(True, executed["trxID"], "Paid with bKash")
        except (ConnectionError, TimeoutError) as e:
            return PaymentResult(False, message=f"bKash unreachable: {e}")


class PaymentGatewayFactory:
    """Creates the right gateway for a payment method name."""

    _creators = {
        "cash": CashGateway,
        "bkash": lambda: BkashAdapter(BkashClient()),
    }

    @classmethod
    def create(cls, method):
        try:
            return cls._creators[method]()
        except KeyError:
            raise ValueError(f"Unknown payment method: {method!r}")

    @classmethod
    def register(cls, method, creator):
        """Add a new payment method without editing this class (Open/Closed)."""
        cls._creators[method] = creator

    @classmethod
    def methods(cls):
        return sorted(cls._creators)
