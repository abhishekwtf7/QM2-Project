"""Parser for standard single-depot CVRP .vrp files."""
from pathlib import Path
from .model import CVRPInstance


class VRPParseError(ValueError):
    """Raised when an input is malformed or outside the supported format."""


def parse_vrp(source: str | Path, *, from_text: bool = False) -> CVRPInstance:
    """Parse a CVRPLIB-style .vrp file or in-memory text, independent of filename."""
    if from_text:
        text = str(source)
        fallback_name = "uploaded_instance"
    else:
        path = Path(source)
        try:
            text = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            raise VRPParseError(f"Cannot read .vrp input: {exc}") from exc
        fallback_name = path.stem

    headers: dict[str, str] = {}
    sections: dict[str, list[str]] = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        upper = line.upper()
        if upper == "EOF":
            break
        if upper.endswith("_SECTION"):
            current = upper.removesuffix("_SECTION")
            sections.setdefault(current, [])
            continue
        if current is not None:
            sections[current].append(line)
            continue
        if ":" in line:
            key, value = line.split(":", 1)
        else:
            parts = line.split(None, 1)
            if len(parts) != 2:
                continue
            key, value = parts
        headers[key.strip().upper()] = value.strip()

    try:
        name = headers.get("NAME", fallback_name)
        dimension = int(headers["DIMENSION"])
        edge_type = headers["EDGE_WEIGHT_TYPE"].upper()
        capacity = int(headers["CAPACITY"])
    except (KeyError, ValueError) as exc:
        raise VRPParseError("Required headers NAME, DIMENSION, EDGE_WEIGHT_TYPE and CAPACITY must be valid.") from exc
    if headers.get("TYPE", "CVRP").upper() != "CVRP":
        raise VRPParseError("Only TYPE: CVRP is supported.")
    if edge_type != "EUC_2D":
        raise VRPParseError(f"Unsupported EDGE_WEIGHT_TYPE {edge_type!r}; only EUC_2D is supported.")
    if dimension < 2 or capacity <= 0:
        raise VRPParseError("DIMENSION must be at least 2 and CAPACITY must be positive.")

    def rows(section: str, count: int, parser):
        data = {}
        for row in sections.get(section, []):
            fields = row.split()
            if len(fields) != count:
                raise VRPParseError(f"Malformed {section}_SECTION row: {row!r}")
            try:
                node = int(fields[0])
                if node in data:
                    raise VRPParseError(f"Duplicate node ID {node} in {section}_SECTION.")
                data[node] = parser(fields[1:])
            except ValueError as exc:
                raise VRPParseError(f"Invalid {section}_SECTION row: {row!r}") from exc
        return data

    coords = rows("NODE_COORD", 3, lambda f: (float(f[0]), float(f[1])))
    demands = rows("DEMAND", 2, lambda f: int(f[0]))
    if len(coords) != dimension or len(demands) != dimension:
        raise VRPParseError(f"DIMENSION is {dimension}, but found {len(coords)} coordinates and {len(demands)} demands.")
    if set(coords) != set(demands):
        raise VRPParseError("Coordinate and demand node IDs do not match.")
    depot_rows = sections.get("DEPOT", [])
    depots = []
    for row in depot_rows:
        for value in row.split():
            if int(value) == -1:
                break
            depots.append(int(value))
    if len(depots) != 1 or depots[0] not in coords:
        raise VRPParseError("Exactly one valid depot ID is required in DEPOT_SECTION.")
    depot = depots[0]
    if demands[depot] != 0:
        raise VRPParseError("Depot demand must be zero.")
    if any(d < 0 for n, d in demands.items() if n != depot):
        raise VRPParseError("Customer demands must be nonnegative.")
    too_large = [n for n, d in demands.items() if n != depot and d > capacity]
    if too_large:
        raise VRPParseError(f"Customer demand exceeds vehicle capacity for node(s): {too_large[:8]}.")
    return CVRPInstance(name, dimension, edge_type, capacity, coords, demands, depot,
                        tuple(n for n in coords if n != depot))
