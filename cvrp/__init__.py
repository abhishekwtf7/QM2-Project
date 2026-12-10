"""Vehicle routing decision-support core."""
from .parser import parse_vrp, VRPParseError
from .solver import solve
from .validation import validate_routes

__all__ = ["parse_vrp", "VRPParseError", "solve", "validate_routes"]
