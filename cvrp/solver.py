"""From-scratch parallel Clarke-Wright and local search for CVRP."""
from math import inf
from random import Random
from time import monotonic
from .distance import build_distance_matrix
from .model import SolveResult
from .validation import validate_routes


def solve(instance, *, time_limit=30.0, seed=42):
    """Solve one instance independently. The deadline includes matrix/savings preprocessing."""
    started = monotonic()
    deadline = started + max(0.0, float(time_limit))
    rng = Random(seed)
    nodes, index, dist = build_distance_matrix(instance)
    depot_i = index[instance.depot]
    customers = list(instance.customers)
    # Parallel Clarke-Wright: begin with singleton routes and merge all feasible
    # endpoint pairs in descending savings order.
    routes = {i: [i] for i in customers}
    loads = {i: instance.demands[i] for i in customers}
    owner = {i: i for i in customers}
    savings = []
    for pos, i in enumerate(customers):
        di = dist[index[i]][depot_i]
        for j in customers[pos + 1:]:
            saving = di + dist[index[j]][depot_i] - dist[index[i]][index[j]]
            savings.append((saving, i, j))
    savings.sort(reverse=True)
    for _, i, j in savings:
        if monotonic() >= deadline:
            break
        ri, rj = owner[i], owner[j]
        if ri == rj or ri not in routes or rj not in routes or loads[ri] + loads[rj] > instance.capacity:
            continue
        a, b = routes[ri], routes[rj]
        if a[-1] == i and b[0] == j:
            merged = a + b
        elif a[-1] == i and b[-1] == j:
            merged = a + b[::-1]
        elif a[0] == i and b[0] == j:
            merged = a[::-1] + b
        elif a[0] == i and b[-1] == j:
            merged = b + a
        else:
            continue
        routes[ri] = merged
        loads[ri] += loads.pop(rj)
        del routes[rj]
        for n in merged:
            owner[n] = ri
    current = list(routes.values())

    def route_distance(r):
        chain = [instance.depot, *r, instance.depot]
        return sum(dist[index[x]][index[y]] for x, y in zip(chain, chain[1:]))

    initial = sum(route_distance(r) for r in current)
    best = [r[:] for r in current]
    best_distance = initial
    best_at = monotonic() - started
    history = [{"elapsed_seconds": best_at, "distance": float(best_distance)}]

    # Search each authorized neighborhood using exact edge deltas and first-improvement
    # scans. Randomized scan order is reproducible via the supplied seed.
    neighborhoods = ["2opt", "relocate", "swap"]
    rng.shuffle(neighborhoods)
    while monotonic() < deadline:
        improved = False
        for kind in neighborhoods:
            if monotonic() >= deadline:
                break
            # Shuffle route order and customer scan order deterministically.
            rorder = list(range(len(current)))
            rng.shuffle(rorder)
            move = None
            if kind == "2opt":
                for ri in rorder:
                    r = current[ri]
                    pairs = [(i, j) for i in range(len(r) - 1) for j in range(i + 1, len(r))]
                    rng.shuffle(pairs)
                    for i, j in pairs:
                        if monotonic() >= deadline: break
                        p = instance.depot if i == 0 else r[i-1]
                        a, b = r[i], r[j]
                        q = instance.depot if j == len(r)-1 else r[j+1]
                        delta = dist[index[p]][index[b]] + dist[index[a]][index[q]] - dist[index[p]][index[a]] - dist[index[b]][index[q]]
                        if delta < 0:
                            move = (ri, i, j, delta); break
                    if move or monotonic() >= deadline: break
                if move:
                    ri, i, j, _ = move
                    current[ri][i:j+1] = reversed(current[ri][i:j+1])
            elif kind == "relocate":
                pairs = [(a, b) for a in range(len(current)) for b in range(len(current)) if a != b]
                rng.shuffle(pairs)
                for ra, rb in pairs:
                    if monotonic() >= deadline: break
                    A, B = current[ra], current[rb]
                    apos = list(range(len(A))); rng.shuffle(apos)
                    for p in apos:
                        node = A[p]; demand = instance.demands[node]
                        if sum(instance.demands[n] for n in B) + demand > instance.capacity: continue
                        prev = instance.depot if p == 0 else A[p-1]
                        nxt = instance.depot if p == len(A)-1 else A[p+1]
                        removal = dist[index[prev]][index[nxt]] - dist[index[prev]][index[node]] - dist[index[node]][index[nxt]]
                        bpos = list(range(len(B)+1)); rng.shuffle(bpos)
                        for q in bpos:
                            bp = instance.depot if q == 0 else B[q-1]
                            bn = instance.depot if q == len(B) else B[q]
                            delta = removal + dist[index[bp]][index[node]] + dist[index[node]][index[bn]] - dist[index[bp]][index[bn]]
                            if delta < 0:
                                move = (ra, rb, p, q); break
                        if move or monotonic() >= deadline: break
                    if move or monotonic() >= deadline: break
                if move:
                    ra, rb, p, q = move
                    node = current[ra].pop(p)
                    if ra < rb and len(current[ra]) == 0: # maintain route indices safely below
                        current.pop(ra); rb -= 1
                    elif len(current[ra]) == 0:
                        current.pop(ra)
                    current[rb].insert(q, node)
            else:  # Inter-route customer swap, capacity checked incrementally.
                pairs = [(a, b) for a in range(len(current)) for b in range(a+1, len(current))]
                rng.shuffle(pairs)
                for ra, rb in pairs:
                    if monotonic() >= deadline: break
                    A, B = current[ra], current[rb]
                    apos, bpos = list(range(len(A))), list(range(len(B)))
                    rng.shuffle(apos); rng.shuffle(bpos)
                    loadA = sum(instance.demands[n] for n in A); loadB = sum(instance.demands[n] for n in B)
                    for p in apos:
                        a = A[p]
                        for q in bpos:
                            if monotonic() >= deadline: break
                            b = B[q]
                            if loadA - instance.demands[a] + instance.demands[b] > instance.capacity or loadB - instance.demands[b] + instance.demands[a] > instance.capacity: continue
                            def local_delta(R, pos, old, new):
                                prev = instance.depot if pos == 0 else R[pos-1]
                                nxt = instance.depot if pos == len(R)-1 else R[pos+1]
                                return dist[index[prev]][index[new]] + dist[index[new]][index[nxt]] - dist[index[prev]][index[old]] - dist[index[old]][index[nxt]]
                            delta = local_delta(A,p,a,b) + local_delta(B,q,b,a)
                            if delta < 0:
                                move = (ra, rb, p, q); break
                        if move or monotonic() >= deadline: break
                    if move or monotonic() >= deadline: break
                if move:
                    ra, rb, p, q = move
                    current[ra][p], current[rb][q] = current[rb][q], current[ra][p]
            if move:
                current = [r for r in current if r]
                improved = True
                now = monotonic()
                value = sum(route_distance(r) for r in current)
                if value < best_distance:
                    best = [r[:] for r in current]
                    best_distance = value
                    best_at = now - started
                    history.append({"elapsed_seconds": best_at, "distance": float(best_distance)})
        if not improved:
            break
    elapsed = monotonic() - started
    report = validate_routes(instance, best)
    improvement = ((initial - report["total_distance"]) / initial * 100.0) if initial else 0.0
    return SolveResult(best, initial, report["total_distance"], improvement, len(best),
                       report["route_distances"], report["route_loads"],
                       [load / instance.capacity for load in report["route_loads"]],
                       elapsed, best_at, report["feasible"], report, history)
