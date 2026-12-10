"""Independent feasibility and objective validation."""
from .distance import edge_distance


def validate_routes(instance, routes):
    errors = []
    valid_nodes = set(instance.coordinates)
    seen = []
    route_distances, route_loads = [], []
    total = 0
    for r_index, route in enumerate(routes, 1):
        if not route:
            errors.append(f"Route {r_index} is empty.")
            continue
        if route[0] == instance.depot or route[-1] == instance.depot:
            errors.append(f"Route {r_index} must list customers only; depot legs are implicit.")
        bad = [n for n in route if n not in valid_nodes]
        if bad:
            errors.append(f"Route {r_index} has unknown node ID(s): {bad}.")
            continue
        seen.extend(route)
        load = sum(instance.demands[n] for n in route)
        if load > instance.capacity:
            errors.append(f"Route {r_index} load {load} exceeds capacity {instance.capacity}.")
        chain = [instance.depot, *route, instance.depot]
        dist = sum(edge_distance(instance.coordinates[a], instance.coordinates[b]) for a, b in zip(chain, chain[1:]))
        route_loads.append(load)
        route_distances.append(dist)
        total += dist
    for n in instance.customers:
        count = seen.count(n)
        if count == 0:
            errors.append(f"Customer {n} is not visited.")
        elif count > 1:
            errors.append(f"Customer {n} is visited {count} times.")
    for n in seen:
        if n == instance.depot:
            continue
        if n not in instance.customers:
            errors.append(f"Node ID {n} is not a customer in this instance.")
    return {"feasible": not errors, "errors": errors, "total_distance": total,
            "route_distances": route_distances, "route_loads": route_loads}
