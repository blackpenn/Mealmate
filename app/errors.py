"""Exceptions shared by all modules."""


class ValidationError(ValueError):
    """Input from the user is not acceptable (bad amount, empty name, ...)."""


class NotFoundError(LookupError):
    """A record (e.g. a member) does not exist."""


class PaymentError(RuntimeError):
    """The payment gateway refused or failed the payment."""
