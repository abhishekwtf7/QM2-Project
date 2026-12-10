"""Core CVRP input and result data structures."""
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class CVRPInstance:
    name: str
    dimension: int
    edge_weight_type: str
    capacity: int
    coordinates: dict[int, tuple[float, float]]
    demands: dict[int, int]
    depot: int
    customers: tuple[int, ...]


@dataclass
class ValidationReport:
    feasible: bool
    errors: list[str]
    total_distance: int
    route_distances: list[int]
    route_loads: list[int]


@dataclass
class SolveResult:
    routes: list[list[int]]
    initial_distance: int
    final_distance: int
    improvement_percent: float
    vehicles_used: int
    route_distances: list[int]
    route_loads: list[int]
    capacity_utilization: list[float]
    elapsed_seconds: float
    best_found_seconds: float
    feasible: bool
    validation: dict[str, Any]
    improvement_history: list[dict[str, float]] = field(default_factory=list)
