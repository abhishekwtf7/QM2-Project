# RouteIQ — Intelligent Fleet Optimization

RouteIQ is a Streamlit decision-support app for the single-depot capacitated vehicle routing problem (CVRP). It uses the project’s from-scratch parallel Clarke–Wright savings construction, 2-opt, customer relocation and customer swap search. It reports heuristic solutions only and does not claim optimality.

## Local setup

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`). The app accepts standard `EUC_2D` CVRP `.vrp` uploads in memory and does not depend on bundled instance files. The local CLI remains available with `python -m cvrp.cli path/to/instance.vrp`.

## Method and limitations

Distances use `floor(sqrt(dx² + dy²) + 0.5)` per edge. Each run uses seed 42 and the benchmark’s original capacity, unrestricted homogeneous fleet and 30-second maximum. The independent validator recalculates route distances and checks customer coverage, IDs, depot legs and capacity. Search is heuristic. Optional scenario capacity changes run a fresh optimization. A fleet-size cap is reported as unresolved if the resulting heuristic solution uses too many vehicles; the app does not claim infeasibility. Cost, fuel and emissions are estimates under user-provided factors and coordinate units are not assumed to be kilometres.

The public deployment and GitHub publication steps are intentionally deferred.
