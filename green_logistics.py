"""
Green Logistics: Road vs Rail for Inbound Furniture & Textiles
--------------------------------------------------------------
A retailer in Bengaluru buys from Indian sourcing hubs (Panipat,
Jodhpur, Saharanpur, Tiruppur, Karur). For each lane this model
compares full-truck road transport with intermodal rail
(rail + truck for first/last mile) on three criteria:

    cost (INR)  |  CO2e emissions (kg)  |  transit time (days)

and recommends a mode per lane using a simple rule:
"choose the lowest-emission option that is not more expensive
and arrives within the lane's maximum allowed transit time".

All factors are clearly labelled ASSUMPTIONS in ASSUMPTIONS below,
so they can be swapped for real carrier quotes or GLEC factors.

Run:  python green_logistics.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)

# ------------------------------------------------------------------
# Assumptions (illustrative values – replace with real data)
# ------------------------------------------------------------------
ASSUMPTIONS = {
    "road_gco2_per_tkm": 80,      # loaded heavy truck, typical range 60-110
    "rail_gco2_per_tkm": 25,      # diesel/electric mix, typical range 15-35
    "road_inr_per_tkm": 3.0,
    "rail_inr_per_tkm": 1.6,
    "rail_handling_inr_per_t": 450,  # terminal loading + unloading
    "drayage_km": 60,               # first + last mile by truck for rail option
    "road_km_per_day": 450,
    "rail_km_per_day": 350,
    "rail_terminal_days": 2,
}
A = ASSUMPTIONS

# Lane data: approximate road km, rail km, tonnes per month, max transit days
lanes = pd.DataFrame([
    ("Panipat (home textiles)",  2250, 2400, 18, 10),
    ("Jodhpur (wood furniture)", 1950, 2150, 25, 12),
    ("Saharanpur (wood carving)",2300, 2450, 10, 12),
    ("Tiruppur (knitwear/towels)", 290,  320, 22, 2),
    ("Karur (home linen)",        300,  330, 15, 3),
], columns=["lane", "road_km", "rail_km", "tonnes_month", "max_days"])

# ------------------------------------------------------------------
# Model
# ------------------------------------------------------------------
t = lanes["tonnes_month"] * 12          # tonnes per year

lanes["road_cost_inr"] = t * lanes["road_km"] * A["road_inr_per_tkm"]
lanes["road_co2_t"] = t * lanes["road_km"] * A["road_gco2_per_tkm"] / 1e6
lanes["road_days"] = np.ceil(lanes["road_km"] / A["road_km_per_day"])

rail_tkm = t * lanes["rail_km"]
dray_tkm = t * A["drayage_km"]
lanes["rail_cost_inr"] = (rail_tkm * A["rail_inr_per_tkm"]
                          + dray_tkm * A["road_inr_per_tkm"]
                          + t * A["rail_handling_inr_per_t"])
lanes["rail_co2_t"] = (rail_tkm * A["rail_gco2_per_tkm"]
                       + dray_tkm * A["road_gco2_per_tkm"]) / 1e6
lanes["rail_days"] = np.ceil(lanes["rail_km"] / A["rail_km_per_day"]) + A["rail_terminal_days"]

def choose(r):
    rail_ok = (r.rail_days <= r.max_days) and (r.rail_cost_inr <= r.road_cost_inr)
    return "Rail (intermodal)" if rail_ok and r.rail_co2_t < r.road_co2_t else "Road"

lanes["recommended"] = lanes.apply(choose, axis=1)
lanes["chosen_cost_inr"] = np.where(lanes.recommended == "Road",
                                    lanes.road_cost_inr, lanes.rail_cost_inr)
lanes["chosen_co2_t"] = np.where(lanes.recommended == "Road",
                                 lanes.road_co2_t, lanes.rail_co2_t)

out = lanes.round({"road_cost_inr": 0, "rail_cost_inr": 0, "chosen_cost_inr": 0,
                   "road_co2_t": 1, "rail_co2_t": 1, "chosen_co2_t": 1})
out.to_csv(RESULTS / "lane_comparison.csv", index=False)

base_cost, new_cost = lanes.road_cost_inr.sum(), lanes.chosen_cost_inr.sum()
base_co2, new_co2 = lanes.road_co2_t.sum(), lanes.chosen_co2_t.sum()

# Sensitivity: how does the CO2 saving change if rail emission factor varies?
sens = []
for f in range(15, 40, 5):
    rail_co2 = (rail_tkm * f + dray_tkm * A["road_gco2_per_tkm"]) / 1e6
    chosen = np.where(lanes.recommended == "Road", lanes.road_co2_t, rail_co2)
    sens.append({"rail_gco2_per_tkm": f,
                 "co2_saving_pct": round((1 - chosen.sum() / base_co2) * 100, 1)})
pd.DataFrame(sens).to_csv(RESULTS / "sensitivity_rail_factor.csv", index=False)

# ------------------------------------------------------------------
# Charts
# ------------------------------------------------------------------
plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False,
                     "axes.spines.right": False, "font.size": 10})

fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
y = np.arange(len(lanes))
names = lanes["lane"]
axes[0].barh(y + 0.2, lanes.road_co2_t, 0.4, color="#c9c9c9", label="Road")
axes[0].barh(y - 0.2, lanes.rail_co2_t, 0.4, color="#2e8b57", label="Rail (intermodal)")
axes[0].set_yticks(y); axes[0].set_yticklabels(names)
axes[0].set_xlabel("Tonnes CO2e per year"); axes[0].set_title("Emissions per lane")
axes[0].legend(frameon=False)
axes[1].barh(y + 0.2, lanes.road_cost_inr / 1e5, 0.4, color="#c9c9c9", label="Road")
axes[1].barh(y - 0.2, lanes.rail_cost_inr / 1e5, 0.4, color="#1f5f8b", label="Rail (intermodal)")
axes[1].set_yticks(y); axes[1].set_yticklabels([])
axes[1].set_xlabel("Freight cost per year (INR lakh)"); axes[1].set_title("Cost per lane")
axes[1].legend(frameon=False)
fig.tight_layout(); fig.savefig(RESULTS / "lane_comparison.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(6, 4))
ax.bar(["All road\n(today)", "Recommended\nmode mix"], [base_co2, new_co2],
       color=["#c9c9c9", "#2e8b57"], width=0.55)
for i, v in enumerate([base_co2, new_co2]):
    ax.text(i, v + base_co2 * 0.01, f"{v:,.0f} t", ha="center", fontweight="bold")
ax.set_ylabel("Tonnes CO2e per year")
ax.set_title(f"Inbound CO2e: -{(1 - new_co2 / base_co2):.0%}, cost: -{(1 - new_cost / base_cost):.0%}")
fig.tight_layout(); fig.savefig(RESULTS / "total_impact.png"); plt.close(fig)

summary = (f"Total CO2e all-road: {base_co2:,.1f} t/yr -> recommended mix: {new_co2:,.1f} t/yr "
           f"({(1 - new_co2 / base_co2):.0%} lower)\n"
           f"Total cost all-road: INR {base_cost:,.0f} -> INR {new_cost:,.0f} "
           f"({(1 - new_cost / base_cost):.0%} lower)\n")
(RESULTS / "summary.txt").write_text(summary)
print(out[["lane", "road_days", "rail_days", "max_days", "recommended"]].to_string(index=False))
print(summary)
print(pd.DataFrame(sens).to_string(index=False))
