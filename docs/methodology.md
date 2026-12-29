# GreenCircle Carbon Calculation & AI Methodology

## 1. Transparent CO₂e Calculation Rule

\[
\text{emissions\_kg} = \text{activity\_value} \times \text{emission\_factor}
\]

Every submitted activity stores a snapshot of:
- `emission_factor`
- `factor_source`
- `factor_version` (currently `GC-EF-2026.1`)
- `data_quality` (`MEASURED`, `ESTIMATED`, or `SIMULATED`)

Historical records are **never silently recalculated** when factor tables update.

## 2. Reference Emission Factors (`GC-EF-2026.1`)

- **Transport (kg CO₂e/km)**: Petrol Car `0.171`, Diesel Car `0.168`, Two-Wheeler `0.083`, Bus `0.089`, Metro/Rail `0.035`, EV Car `0.053`
- **Electricity (kg CO₂e/kWh)**: India Grid `0.716` (CEA v19 estimate), Rooftop Solar Lifecycle `0.045`
- **Water (kg CO₂e/litre)**: Municipal Supply `0.000344`, Heated Water Estimate `0.025`
- **Waste (kg CO₂e/kg)**: Mixed Landfill `0.587`, Composted `0.089`, Recycled `0.021`

## 3. Hybrid AI Recommendation Prioritization

\[
S = 0.4I + 0.3F + 0.2P + 0.1C
\]

Where `I` = Emission-reduction opportunity, `F` = Feasibility, `P` = Participation potential, `C` = Confidence in available data (each normalized 0–100). These are **proposed prototype weights**, not scientifically validated universal constants.

## 4. Two-Way Carpool Verification & Avoided CO₂e

Avoided CO₂e and eco points for a shared ride unlock **only after both the driver and at least one accepted passenger confirm** trip completion:

\[
\text{avoided\_co2\_kg} = \text{distance\_km} \times \text{vehicle\_factor} \times \text{confirmed\_passengers}
\]

## 5. Future Impact Estimate (Scenario Calculator)

The scenario estimator on the Impact Analytics page is a deterministic what-if calculator based on current logged emissions and user-adjusted adoption sliders. It does **not** claim trained ML prediction accuracy.
