# Smart Traffic Analysis System

A mathematics-first B.Tech project showing how vectors, matrices, traffic
conservation equations and manual Gaussian Elimination estimate flow through a
small connected road network.

All example inputs are illustrative teaching values, not live traffic data.
Vehicle flows and road-capacity indicators are calculated from the inputs.

## The traffic model

The network contains four intersections (A–D) and eight directed roads. The
editable routing share is the fraction of an intersection's total flow sent
onto one outgoing road. Any unassigned share leaves the modeled network.

Let:

- **b** be the known outside arrivals at A–D, in vehicles/hour.
- **x** be the unknown total flow at each intersection, in vehicles/hour.
- **P** contain routing shares; rows are destinations and columns are origins.

Conservation gives:

```text
x = P x + b
(I - P)x = b
A x = b, where A = I - P
```

The application implements Gaussian Elimination with partial pivoting in
`traffic_math.py`. It records the actual augmented matrix after every row
operation. The application uses NumPy to classify singular systems and verify
matrix calculations; NumPy does not replace the displayed manual elimination.

For each directed road:

```text
road flow = origin intersection flow × route share
capacity utilization = road flow ÷ road capacity × 100%
```

Capacity utilization is not physical density in vehicles per kilometre. The
illustrative status bands are Low (<50%), Moderate (50%–<75%), High (75%–<90%)
and Severe (≥90%).

## Four-member walkthrough

- **Start here** introduces the project and the order of the four sections.
- **Part 1 · Member 1 — Traffic Data & Vector Representation** combines the
  editable traffic simulator with a vector view of arrivals, intersection
  flows and road flows. The two views are kept in separate tabs.
- **Part 2 · Member 2 — Matrix Representation** shows the routing matrix and
  heatmap, demonstrates `A + P = I` and `P × x`, and presents a calculated
  roads-by-scenario matrix with its dimensions.
- **Part 3 · Member 3 — System of Linear Equations** constructs each
  conservation equation and shows the coefficient and augmented matrices. It
  distinguishes inconsistent and underdetermined systems.
- **Part 4 · Member 4 — Gaussian Elimination & Results** provides
  previous/next/reset controls, highlights the rows involved in each
  operation, and reports calculated road flows, capacity utilization and
  congestion.

The three scenario presets are illustrative:

| Scenario | External demand | Road capacity |
|---|---:|---:|
| Normal | baseline | baseline |
| Peak Hour | +35% | baseline |
| Heavy Traffic | +80% | −15% |

These are deterministic classroom scenarios. They are not forecasts or
measurements.

## Run in VS Code

1. Open this folder in VS Code.
2. Create and activate a virtual environment in PowerShell:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Start the dashboard:

   ```powershell
   streamlit run app.py
   ```

5. Run the tests:

   ```powershell
   python -m unittest discover -s tests -v
   ```

The project uses Python, NumPy, Pandas, Streamlit and Plotly.
