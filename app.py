"""RouteIQ — Intelligent Fleet Optimization."""
from __future__ import annotations
import io, json, math
from dataclasses import asdict, replace
from typing import Any
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from cvrp import parse_vrp, solve, validate_routes, VRPParseError

st.set_page_config(page_title="RouteIQ | Fleet Optimization", page_icon="↗", layout="wide")
st.markdown('''<style>
:root{--navy:#102a43;--teal:#168a8a;--ink:#243b53;--muted:#627d98}
.stApp{background:#f5f8fb;color:var(--ink)} [data-testid="stSidebar"]{background:#102a43}
[data-testid="stSidebar"] *{color:#f0f4f8!important}
[data-testid="stMetric"]{background:white;border:1px solid #d9e2ec;padding:18px;border-radius:12px;box-shadow:0 2px 8px #102a4310}
.block-container{padding-top:1.8rem;max-width:1500px}
div.stButton>button[kind="primary"]{background:#168a8a;border-color:#168a8a}
</style>''', unsafe_allow_html=True)

PAGES=["Overview","Route Optimization","Interactive Route Explorer","Fleet Analytics","Scenario Analysis","Algorithm Performance","Reports and Downloads","Methodology and Help"]
if "page" not in st.session_state: st.session_state.page=PAGES[0]
if "result" not in st.session_state: st.session_state.result=None
if "instance" not in st.session_state: st.session_state.instance=None
if "scenarios" not in st.session_state: st.session_state.scenarios=[]

st.sidebar.markdown("# RouteIQ\n### Intelligent Fleet Optimization")
st.sidebar.caption("Decision support for capacitated vehicle routing")
page=st.sidebar.radio("Workspace",PAGES,index=PAGES.index(st.session_state.page),key="nav")
st.session_state.page=page
st.sidebar.divider()
upload=st.sidebar.file_uploader("Load a CVRP instance (.vrp)",type=None,help="Compatible standard EUC_2D CVRP files; filename extension is not used by the parser.")
if upload is not None:
 try:
  inst=parse_vrp(upload.getvalue().decode("utf-8-sig"),from_text=True)
  st.session_state.instance=inst
  if st.session_state.get("loaded_name") != upload.name:
   st.session_state.result=None; st.session_state.loaded_name=upload.name
 except (UnicodeDecodeError,VRPParseError) as e:
  st.sidebar.error(f"Input error: {e}")
inst=st.session_state.instance
res=st.session_state.result
st.title(page)
st.caption("RouteIQ · Single-depot CVRP · EUC_2D integer distances")

if not inst:
 st.info("Upload a compatible .vrp file in the sidebar to begin. The application processes uploaded content in memory and keeps results in this browser session.")
 if page=="Overview":
  st.subheader("Plan efficient customer routes")
  st.write("RouteIQ helps logistics managers assign customer deliveries to capacity-limited vehicles while reducing total travel distance.")
  a,b,c=st.columns(3)
  a.markdown("**The decision**\n\nChoose vehicle routes from one depot so every customer is visited once and no vehicle exceeds capacity.")
  b.markdown("**The method**\n\nParallel Clarke–Wright savings builds routes; 2-opt, relocation and swap improve them within a bounded run.")
  c.markdown("**Getting started**\n\nUpload a standard `.vrp` file, review its details, then run the default benchmark from Route Optimization.")
 st.stop()

customers=len(inst.customers); total_demand=sum(inst.demands[n] for n in inst.customers)
st.sidebar.success(f"{inst.name} · {customers} customers")
if page in ("Overview","Route Optimization"):
 with st.expander("Input instance",expanded=page=="Route Optimization"):
  q1,q2,q3,q4,q5=st.columns(5)
  q1.metric("Customers",f"{customers:,}");q2.metric("Depot ID",str(inst.depot));q3.metric("Capacity",f"{inst.capacity:,}");q4.metric("Total demand",f"{total_demand:,}");q5.metric("Demand lower bound",str(math.ceil(total_demand/inst.capacity)))
  st.caption(f"Edge distance: {inst.edge_weight_type}. Fleet: homogeneous and unrestricted in default benchmark.")
 if page=="Overview":
  if res:
   cols=st.columns(6)
   vals=[("Distance",f"{res.final_distance:,}"),("Vehicles",res.vehicles_used),("Customers",customers),("Avg utilization",f"{sum(res.capacity_utilization)/max(1,len(res.capacity_utilization)):.1%}"),("Run time",f"{res.elapsed_seconds:.2f}s"),("Improvement",f"{res.improvement_percent:.2f}%")]
   for col,(label,val) in zip(cols,vals): col.metric(label,val)
   st.success("Independent validation: feasible" if res.feasible else "Independent validation failed")
  else: st.info("No optimization run yet. Open Route Optimization to generate actual results.")
 if page=="Route Optimization":
  st.subheader("Default Benchmark Mode")
  st.write("Original capacity · homogeneous unrestricted fleet · total integer distance · no optional constraints · seed 42 · 30 second maximum.")
  if st.button("Run Optimization",type="primary",disabled=not inst):
   with st.spinner("Optimizing and independently validating routes…"):
    st.session_state.result=solve(inst,time_limit=30.0,seed=42);res=st.session_state.result
   st.success("Run complete")
  if res:
   a,b,c,d=st.columns(4);a.metric("Initial CW distance",f"{res.initial_distance:,}");b.metric("Final distance",f"{res.final_distance:,}");c.metric("Vehicles",res.vehicles_used);d.metric("Elapsed",f"{res.elapsed_seconds:.3f}s")
   st.write(f"Improvement **{res.improvement_percent:.2f}%** · Best solution at **{res.best_found_seconds:.3f}s** · Feasible: **{res.feasible}**")
   with st.expander("Independent feasibility audit",expanded=True):
    for label in ["Every customer exactly once","Valid node IDs","Depot departure and return","Vehicle capacities","Independent integer distance"]: st.write(f"✅ {label}" if res.feasible else f"❌ {label}")
    st.write(f"Verified total distance: {res.validation['total_distance']:,}")
    if res.validation['errors']: st.error("; ".join(res.validation['errors']))

elif page=="Interactive Route Explorer":
 if not res: st.info("Run optimization first.")
 else:
  vopts=["All routes"]+[f"Vehicle {i+1}" for i in range(res.vehicles_used)]
  vehicle=st.selectbox("Vehicle",vopts); labels=st.toggle("Show customer labels",False); show_lines=st.toggle("Show route lines",True)
  selected=list(range(res.vehicles_used)) if vehicle=="All routes" else [int(vehicle.split()[-1])-1]
  fig=go.Figure();
  for ri in selected:
   route=res.routes[ri]; chain=[inst.depot,*route,inst.depot]; xy=[inst.coordinates[n] for n in chain]
   if show_lines: fig.add_trace(go.Scatter(x=[p[0] for p in xy],y=[p[1] for p in xy],mode="lines+markers",name=f"Vehicle {ri+1}",line=dict(width=2),hoverinfo="skip"))
   for pos,n in enumerate(route,1):
    x,y=inst.coordinates[n]; fig.add_trace(go.Scatter(x=[x],y=[y],mode="markers+text" if labels else "markers",text=[str(n)] if labels else None,textposition="top center",name=f"V{ri+1} customers",showlegend=False,marker=dict(size=7),customdata=[[n,inst.demands[n],ri+1,pos]],hovertemplate="Customer %{customdata[0]}<br>Demand %{customdata[1]}<br>Vehicle %{customdata[2]} · visit %{customdata[3]}<extra></extra>"))
  dx,dy=inst.coordinates[inst.depot];fig.add_trace(go.Scatter(x=[dx],y=[dy],mode="markers+text",text=[f"Depot {inst.depot}"],textposition="bottom center",name="Depot",marker=dict(size=16,symbol="star",color="#102a43")))
  fig.update_layout(height=650,template="plotly_white",legend_title="Routes",margin=dict(l=10,r=10,t=20,b=10));fig.update_yaxes(scaleanchor="x",scaleratio=1)
  st.plotly_chart(fig,use_container_width=True)
  if vehicle!="All routes":
   ri=selected[0];st.write(f"**Sequence:** Depot {inst.depot} → {' → '.join(map(str,res.routes[ri]))} → Depot {inst.depot}")
   st.write(f"Distance {res.route_distances[ri]:,} · Load {res.route_loads[ri]:,}/{inst.capacity} · Customers {len(res.routes[ri])} · Utilization {res.capacity_utilization[ri]:.1%}")

elif page=="Fleet Analytics":
 if not res: st.info("Run optimization first.")
 else:
  df=pd.DataFrame([{"Vehicle":f"Vehicle {i+1}","Customers":len(route),"Distance":res.route_distances[i],"Load":res.route_loads[i],"Capacity":inst.capacity,"Remaining":inst.capacity-res.route_loads[i],"Utilization %":100*res.capacity_utilization[i],"Sequence":" → ".join(map(str,route))} for i,route in enumerate(res.routes)])
  minutil=st.slider("Flag underutilized below (%)",0,100,50); maxdist=st.slider("Flag long routes above distance",0,int(max(df.Distance)),int(df.Distance.quantile(.9)))
  df["Manager flag"]=["Low utilization" if u<minutil else "Long route" if d>maxdist else "—" for u,d in zip(df["Utilization %"],df.Distance)]
  st.dataframe(df,use_container_width=True,hide_index=True)
  c1,c2=st.columns(2);c1.plotly_chart(px.bar(df,x="Vehicle",y="Utilization %",color="Utilization %",title="Vehicle capacity utilization"),use_container_width=True);c2.plotly_chart(px.bar(df,x="Vehicle",y="Distance",title="Vehicle route distance"),use_container_width=True)
  c1,c2=st.columns(2);c1.plotly_chart(px.bar(df,x="Vehicle",y="Customers",title="Customers served"),use_container_width=True);c2.plotly_chart(px.scatter(df,x="Utilization %",y="Distance",size="Customers",hover_name="Vehicle",title="Distance vs utilization"),use_container_width=True)
elif page=="Scenario Analysis":
 if not res: st.info("Run a default benchmark first; scenarios are compared with that result.")
 else:
  st.caption("Capacity changes trigger a fresh solver run. Cost and environmental factors recalculate estimates only.")
  cap=st.number_input("Scenario vehicle capacity",min_value=1,value=inst.capacity,step=1); fleet=st.number_input("Optional maximum fleet size (0 = unrestricted)",min_value=0,value=0,step=1)
  cost=st.number_input("Estimated cost per distance unit",min_value=0.0,value=0.0); fixed=st.number_input("Fixed cost per vehicle",min_value=0.0,value=0.0)
  fuel=st.number_input("Fuel units per distance unit (optional)",min_value=0.0,value=0.0); emission=st.number_input("CO₂ units per fuel unit (optional)",min_value=0.0,value=0.0)
  if st.button("Run fresh scenario",type="primary"):
   scenario_inst=replace(inst,capacity=int(cap))
   with st.spinner("Running a fresh scenario optimization…"): sr=solve(scenario_inst,time_limit=30,seed=42)
   record={"name":f"Capacity {cap}","distance":sr.final_distance,"vehicles":sr.vehicles_used,"utilization":sum(sr.capacity_utilization)/max(1,sr.vehicles_used),"cost":sr.final_distance*cost+sr.vehicles_used*fixed,"fuel":sr.final_distance*fuel,"emissions":sr.final_distance*fuel*emission,"feasible":sr.feasible,"fleet_limit":int(fleet),"routes":sr.routes,"elapsed":sr.elapsed_seconds,"capacity":int(cap)}
   if fleet and sr.vehicles_used>fleet: record["feasible"]=False;record["status"]="Unresolved: heuristic exceeded fleet limit; infeasibility is not proven."
   else: record["status"]="Feasible" if sr.feasible else "Validation failed"
   st.session_state.scenarios.append(record)
  for i,s in enumerate(st.session_state.scenarios):
   st.subheader(s["name"]);st.write(s["status"]);st.json({k:s[k] for k in ("distance","vehicles","utilization","cost","fuel","emissions","elapsed","feasible")})
  if st.session_state.scenarios:
   rows=[{"Plan":"Benchmark","Distance":res.final_distance,"Vehicles":res.vehicles_used,"Avg utilization":sum(res.capacity_utilization)/max(1,res.vehicles_used),"Feasible":res.feasible}]+[{"Plan":s["name"],"Distance":s["distance"],"Vehicles":s["vehicles"],"Avg utilization":s["utilization"],"Feasible":s["feasible"]} for s in st.session_state.scenarios]
   st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
elif page=="Algorithm Performance":
 if not res: st.info("Run optimization first.")
 else:
  cols=st.columns(5)
  for col,(k,v) in zip(cols,[("Initial distance",res.initial_distance),("Final distance",res.final_distance),("Distance saved",res.initial_distance-res.final_distance),("Run time",f"{res.elapsed_seconds:.3f}s"),("Best found",f"{res.best_found_seconds:.3f}s")]):col.metric(k,v)
  hist=pd.DataFrame(res.improvement_history)
  if not hist.empty: st.plotly_chart(px.line(hist,x="elapsed_seconds",y="distance",markers=True,title="Recorded best objective over optimization time"),use_container_width=True)
  st.markdown("**Clarke–Wright savings:** merge routes where connecting customers saves depot travel and capacity allows. **2-opt:** reverse a segment within a route. **Relocation:** move a customer between routes. **Swap:** exchange customers across routes. These heuristics do not prove optimality.")
 st.caption("Available budget: 30 seconds. Benchmark capacity, fleet and objective settings are unchanged.")
elif page=="Reports and Downloads":
 if not res: st.info("Run optimization first.")
 else:
  summary=pd.DataFrame([{"Vehicle ID":i+1,"Customer count":len(r),"Distance":res.route_distances[i],"Load":res.route_loads[i],"Capacity":inst.capacity,"Utilization":res.capacity_utilization[i],"Sequence":" ".join(map(str,r))} for i,r in enumerate(res.routes)])
  customer=pd.DataFrame([{"Vehicle ID":i+1,"Visit position":p,"Customer ID":n,"Demand":inst.demands[n]} for i,r in enumerate(res.routes) for p,n in enumerate(r,1)])
  st.download_button("Vehicle-wise route summary CSV",summary.to_csv(index=False),"route_summary.csv","text/csv")
  st.download_button("Customer visit sequence CSV",customer.to_csv(index=False),"customer_sequence.csv","text/csv")
  payload={"instance":inst.name,"settings":{"capacity":inst.capacity,"time_limit":30,"seed":42},"result":asdict(res)}
  st.download_button("Complete results JSON",json.dumps(payload,indent=2),"routeiq_results.json","application/json")
  st.download_button("Printable managerial summary",f"RouteIQ — {inst.name}\nDistance {res.final_distance}; vehicles {res.vehicles_used}; improvement {res.improvement_percent:.2f}%; feasible {res.feasible}.","managerial_summary.txt","text/plain")
  if st.session_state.scenarios: st.download_button("Scenario comparison CSV",pd.DataFrame([{k:v for k,v in s.items() if k not in ('routes',)} for s in st.session_state.scenarios]).to_csv(index=False),"scenario_comparison.csv","text/csv")
elif page=="Methodology and Help":
 st.markdown("""### Input format
Upload a standard single-depot CVRP `.vrp` file with `TYPE: CVRP`, `DIMENSION`, `EDGE_WEIGHT_TYPE: EUC_2D`, `CAPACITY`, coordinate, demand and depot sections.

### Distance and feasibility
Each edge is rounded using `floor(sqrt(dx² + dy²) + 0.5)`; route totals include both depot legs. The independent validator checks customer coverage, node validity, route loads and recalculated distance.

### Operational boundaries
No split deliveries or time windows are modeled. Scenario capacity changes are reoptimized. A requested fleet cap is checked against the returned heuristic plan; exceeding it is reported as unresolved, not as mathematical infeasibility. Cost, fuel and emissions are estimates in user-supplied units, not inferred kilometres or measured environmental impact.
""")
