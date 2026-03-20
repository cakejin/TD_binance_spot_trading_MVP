class TradingSystemError(Exception):
    """Base exception for trading system errors."""


class DuplicateOrderError(TradingSystemError):
    """Raised when an order would duplicate a live order."""


class RiskCheckError(TradingSystemError):
    """Raised when a risk or exchange filter check fails."""
