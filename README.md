# 🌱 Green Logistics – Road vs Rail for Inbound Furniture & Textiles

Can a retailer cut transport emissions **and** cost at the same time? This model compares full-truck **road** transport with **intermodal rail** (rail plus truck for the first and last mile). It covers five inbound lanes from Indian sourcing hubs to a store in Bengaluru.

| Lane | Product |
|---|---|
| Panipat → Bengaluru | Home textiles |
| Jodhpur → Bengaluru | Wood furniture |
| Saharanpur → Bengaluru | Wood carving |
| Tiruppur → Bengaluru | Knitwear and towels |
| Karur → Bengaluru | Home linen |

## Decision rule

For each lane, choose rail **only if** it is cheaper than road, arrives within the lane's maximum transit time, and emits less CO2e. Otherwise, keep road.

## Results

- **Long lanes (Panipat, Jodhpur, Saharanpur) → rail.** It is cheaper and has much lower emissions, and the 9-day transit is still within the allowed time.
- **Short lanes (Tiruppur, Karur) → road.** Terminal handling and first/last-mile trucking make rail more expensive and slower over about 300 km.
- Overall: **~58% less CO2e** and **~30% lower freight cost** than sending everything by road.
- **Sensitivity:** if the rail emission factor ranges from 15 to 35 g CO2e/tkm, the saving still stays between **45% and 70%**.

![Lane comparison](results/lane_comparison.png)
<img src="results/total_impact.png" width="50%">

## Assumptions

All factors sit in one `ASSUMPTIONS` dictionary in [`green_logistics.py`](green_logistics.py). They are **illustrative values**, to be replaced with real carrier quotes or GLEC Framework emission factors:

- Road: 80 g CO2e/tkm, INR 3.0/tkm, 450 km/day
- Rail: 25 g CO2e/tkm, INR 1.6/tkm, 350 km/day + 2 terminal days + INR 450/t handling
- 60 km of truck drayage per rail shipment
- Distances are approximate

## Run it

```bash
pip install -r requirements.txt
python green_logistics.py
```

## Next steps

- Use real freight quotes and lane volumes.
- Add a carbon price (INR/t CO2e) to see when rail wins on short lanes.
- Model consolidation (fewer, fuller shipments) as a third lever.

**Tools:** Python · pandas · NumPy · Matplotlib
