"""AnomaPay Privacy Lab — Educational Simulation & Three-Perspective Visibility Explorer."""

from .simulator import (
    AnomaPayLabSimulator,
    InvariantViolationError,
    NullifierAlreadySpentError,
    ValidationError,
)
from .visibility import (
    canonical_json,
    compute_sha256_hex,
    build_three_perspectives,
)

__version__ = "0.1.0"

__all__ = [
    "AnomaPayLabSimulator",
    "InvariantViolationError",
    "NullifierAlreadySpentError",
    "ValidationError",
    "canonical_json",
    "compute_sha256_hex",
    "build_three_perspectives",
    "__version__",
]
