"""Business rules for deposits. The gateway is chosen by the factory."""
from ..errors import NotFoundError, PaymentError, ValidationError
from ..members.repository import MemberRepository
from ..utils import parse_date, today_str
from .gateways import PaymentGatewayFactory
from .repository import Deposit, DepositRepository


class PaymentService:
    def __init__(self, deposit_repo=None, member_repo=None, factory=PaymentGatewayFactory):
        self.deposit_repo = deposit_repo or DepositRepository()
        self.member_repo = member_repo or MemberRepository()
        self.factory = factory

    def deposit(self, member_id, amount, method, day=None):
        day = parse_date(day or today_str())
        try:
            amount = round(float(amount), 2)
        except (TypeError, ValueError):
            raise ValidationError("Amount must be a number")
        if amount <= 0:
            raise ValidationError("Amount must be greater than 0")
        member = self.member_repo.get(member_id)
        if member is None:
            raise NotFoundError(f"Member {member_id} not found")
        try:
            gateway = self.factory.create(method)
        except ValueError as e:
            raise ValidationError(str(e))

        result = gateway.pay(amount, member.phone)
        if not result.success:
            raise PaymentError(result.message)  # nothing is saved

        return self.deposit_repo.add(Deposit(member_id=member_id, date=day, amount=amount,
                                             method=method, reference=result.reference))

    def list_month(self, year, month):
        return self.deposit_repo.list_month(year, month)
